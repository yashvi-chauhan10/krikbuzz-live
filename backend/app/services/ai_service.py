import asyncio
import json
import logging
import re
import time
from collections import deque
import httpx
from sqlalchemy import select, update
from app.db.session import SessionLocal
from app.models.ball import Ball
from app.realtime.hub import hub
from app.services.moderation import ai, options

paused_until = 0.0  # background calls wait after a rate-limit reply; fans' questions don't

async def complete(system: str, user: str, background: bool = False) -> str | None:
    """Ask the AI. Returns None on any failure, so callers can fall back."""
    global paused_until
    if not ai.ai_key or (background and time.monotonic() < paused_until):
        return None
    try:
        async with httpx.AsyncClient(timeout=4) as client:
            r = await client.post(ai.ai_url, headers={"Authorization": f"Bearer {ai.ai_key}"}, json={
                **options(), "temperature": 0.3,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
            if r.status_code == 429:
                paused_until = time.monotonic() + 60
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()
    except (httpx.HTTPError, KeyError, IndexError, ValueError, AttributeError) as error:
        logging.warning("AI call failed: %s", error)
        return None

# Words that are only true for some outcomes. Any other use is rejected.
CLAIMS = [(r"single", "1"), (r"two|double|couple|brace", "2"), (r"three|triple", "3"), (r"four", "4"), (r"six|maximum", "6"),
          (r"boundary|ropes?|fence", "4 6"), (r"wide", "wd"), (r"no[ -]ball", "nb"),
          (r"out|wicket|bowled|caught|stumped|lbw|departs|dismissed|gone", "wicket")]

def outcome(ball: dict) -> str:
    return "wicket" if ball["isWicket"] else ball.get("extraType") or str(ball["runs"])

def safe_line(text: str, ball: dict) -> bool:
    """Reject commentary that has numbers or contradicts the delivery."""
    low = text.lower()
    if not text or len(text) > 200 or "\n" in text or re.search(r"[\d{}]|hundred|fifty|century", low):
        return False
    return all(outcome(ball) in allowed.split() for words, allowed in CLAIMS if re.search(rf"\b({words})\b", low))

# Lines the AI has written, by outcome, with the names left blank. Reusing them keeps commentary
# instant on every ball and leaves the AI quota for moderation and questions.
LINES = 12  # lines to collect for each outcome
bank: dict[str, deque] = {}
loaded = False
last_call = float("-inf")

def remember(text: str, ball: dict):
    for name in ("batter", "bowler"):
        text = re.sub(rf"\b{re.escape(ball[name])}\b", f"{{{name}}}", text)
    lines = bank.setdefault(outcome(ball), deque(maxlen=LINES))
    if text not in lines:
        lines.append(text)

def reuse(ball: dict) -> str | None:
    lines = bank.get(outcome(ball))
    if not lines:
        return None
    lines.rotate(-1)  # take turns, so lines don't repeat back to back
    return lines[-1].format(batter=ball["batter"], bowler=ball["bowler"])

def load_bank():
    """After a restart, collect the AI lines already saved in the database."""
    with SessionLocal() as db:
        rows = db.scalars(select(Ball).where(Ball.match_id == "demo").order_by(Ball.seq.desc()).limit(2000)).all()
    for b in reversed(rows):
        ball = {"batter": b.batter, "bowler": b.bowler, "runs": b.runs, "extraType": b.extra_type, "isWicket": b.is_wicket}
        if not b.commentary.startswith(f"{b.bowler} to {b.batter}: ") and safe_line(b.commentary, ball):
            remember(b.commentary, ball)

def save(seq: int, text: str):
    with SessionLocal() as db:
        db.execute(update(Ball).where(Ball.match_id == "demo", Ball.seq == seq).values(commentary=text))
        db.commit()

async def commentate(ball: dict, watched: bool = True):
    global loaded, last_call
    if not loaded:
        loaded = True
        await asyncio.to_thread(load_bank)
    text, now = None, time.monotonic()
    full = len(bank.get(outcome(ball), ())) >= LINES
    # Collect lines slowly, then only refresh them. Spend no AI quota when nobody is watching.
    if watched and now - last_call >= (300 if full else 10):
        last_call = now
        facts = {key: ball[key] for key in ("batter", "bowler", "runs", "extraType", "isWicket")}
        text = await complete("Write one short, lively cricket commentary line using only this JSON. "
                              "No digits, statistics, history, shot types or fielders.", json.dumps(facts), background=True)
        if text and safe_line(text, ball):
            remember(text, ball)
        else:
            text = None
    text = text or reuse(ball)
    if text:
        await asyncio.to_thread(save, ball["seq"], text)
        hub.publish("demo", {"type": "commentary", "seq": ball["seq"], "text": text})
