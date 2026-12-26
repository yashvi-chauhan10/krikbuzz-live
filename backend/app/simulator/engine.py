import asyncio
import logging
import random
from sqlalchemy import func, select
from app.db.session import SessionLocal
from app.models.ball import Ball
from app.models.match import Match, Player, Team
from app.realtime.hub import hub
from app.services.ai_service import commentate
from app.services.predictions import settle
from app.services.scoring import Innings, messages

lock = asyncio.Lock()
jobs = set()  # keeps background tasks alive
NEW_FAN_LOOPS = 2  # since=0: this demo match and the one before it
MAX_LOOPS = 24  # reconnecting: about 4 hours, longer than a real T20

def load_teams(db, match_id: str):
    """Return [(team name, players in batting order)] for the two sides of a match."""
    match = db.get(Match, match_id)
    if not match:
        raise RuntimeError("No match found. Run: python -m app.seed")
    return [(db.get(Team, team_id).name,
             list(db.scalars(select(Player.name).where(Player.team_id == team_id).order_by(Player.batting_order))))
            for team_id in (match.team1_id, match.team2_id)]

def replay(match_id: str, since: int = 0):
    """Every ball after `since`, in order. The demo never ends, so how far back it goes is limited."""
    with SessionLocal() as db:
        first = db.scalar(select(Ball.cycle).where(Ball.match_id == match_id, Ball.seq > since).order_by(Ball.seq).limit(1))
        if first is None:
            return []
        newest = db.scalar(select(func.max(Ball.cycle)).where(Ball.match_id == match_id))
        first = max(first, newest + 1 - (MAX_LOOPS if since > 0 else NEW_FAN_LOOPS))
        rows = db.scalars(select(Ball).where(Ball.match_id == match_id, Ball.cycle >= first).order_by(Ball.seq)).all()
        return [m for m in messages(rows) if m["seq"] > since]

def bowl():
    """Create, save and return one delivery."""
    with SessionLocal() as db:
        last = db.scalar(select(Ball).where(Ball.match_id == "demo").order_by(Ball.seq.desc()).limit(1))
        rows = db.scalars(select(Ball).where(Ball.match_id == "demo", Ball.cycle == last.cycle).order_by(Ball.seq)).all() if last else []
        cycle, number = (last.cycle, last.innings) if last else (1, 1)
        first, state = Innings(), Innings()
        for b in rows:
            if b.innings == 1:
                first.apply(b)
            if b.innings == number:
                state.apply(b)
        if state.done(first.runs + 1 if number == 2 else None):
            cycle, number = (cycle, 2) if number == 1 else (cycle + 1, 1)
            state = Innings()

        teams = load_teams(db, "demo")
        batting, fielding = teams[number - 1][1], teams[2 - number][1]
        over = state.legal // 6 + 1
        chance = random.random()
        extra = "wd" if chance < 0.03 else "nb" if chance < 0.04 else None
        wicket = not extra and chance > 0.95
        runs = 0 if extra or wicket else random.choice([0, 0, 0, 1, 1, 1, 1, 2, 2, 3, 4, 4, 6])
        batter, bowler = batting[state.striker], fielding[10 - (over - 1) % 5]
        what = "is out" if wicket else {"wd": "sees a wide", "nb": "faces a no-ball"}.get(extra) or f"scores {runs}"
        ball = Ball(match_id="demo", seq=last.seq + 1 if last else 1, cycle=cycle, innings=number, over=over,
                    ball=state.legal % 6 + 1, batter=batter, bowler=bowler, runs=runs, extra_type=extra,
                    is_wicket=wicket, commentary=f"{bowler} to {batter}: {batter} {what}.")
        db.add(ball)
        state.apply(ball)
        over_ended = not extra and state.legal % 6 == 0
        if over_ended or state.done(first.runs + 1 if number == 2 else None):
            total = sum(b.runs + bool(b.extra_type) for b in [*rows, ball] if b.innings == number and b.over == over)
            settle(db, cycle, number, over, total)
        db.commit()  # save first, broadcast second
        seq = ball.seq
    return replay("demo", seq - 1)[0]

def open_over():
    """(cycle, innings, over) of the next over that has not started."""
    with SessionLocal() as db:
        last = db.scalar(select(Ball).where(Ball.match_id == "demo").order_by(Ball.seq.desc()).limit(1))
    if not last:
        return 1, 1, 1
    nxt = replay("demo", last.seq - 1)[0]["next"]
    new_cycle = last.innings == 2 and nxt["innings"] == 1
    return last.cycle + new_cycle, nxt["innings"], nxt["over"]

async def tick():
    async with lock:  # one ball at a time, published in order
        message = await asyncio.to_thread(bowl)
        hub.publish("demo", message)
        if hub.rooms.get("demo") or hub.outbox:  # don't spend AI quota when nobody is watching
            job = asyncio.create_task(commentate(message))  # not awaited: the feed never waits
            jobs.add(job)
            job.add_done_callback(jobs.discard)
        return message

async def run():
    while True:
        try:
            await tick()
        except Exception:
            logging.exception("Could not bowl a ball")
        await asyncio.sleep(2.5)
