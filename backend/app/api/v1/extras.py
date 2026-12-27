import json
import re
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from app.api.v1.matches import check
from app.db.session import SessionLocal
from app.models.ball import Ball
from app.models.chat import ChatMessage
from app.models.prediction import Prediction
from app.models.user import User
from app.services.ai_service import complete
from app.services.predictions import BUCKETS
from app.services.scoring import messages
from app.simulator.engine import open_over

router = APIRouter(prefix="/api/matches/{match_id}", dependencies=[Depends(check)])
headlines: dict = {}  # one AI headline per finished innings

@router.get("/chat")
def history(match_id: str):
    with SessionLocal() as db:
        rows = db.execute(select(ChatMessage.id, User.name, ChatMessage.message).join(User, User.id == ChatMessage.user_id)
                          .where(ChatMessage.match_id == match_id).order_by(ChatMessage.id.desc()).limit(50)).all()
    return {"messages": [{"type": "chat_message", "id": i, "name": n, "text": t} for i, n, t in reversed(rows)]}

@router.get("/votes")
def votes(match_id: str):
    cycle, innings, over = open_over()
    with SessionLocal() as db:
        counts = dict(db.execute(select(Prediction.bucket, func.count()).where(Prediction.match_id == match_id,
            Prediction.cycle == cycle, Prediction.innings == innings, Prediction.over == over).group_by(Prediction.bucket)).all())
        recent = db.scalars(select(Ball).where(Ball.match_id == match_id).order_by(Ball.seq.desc()).limit(36)).all()
    legal = sum(not b.extra_type for b in recent)
    pace = sum(b.runs + bool(b.extra_type) for b in recent) * 6 / legal if legal else None
    total = sum(counts.values())
    return {"total": total, "percent": {b: round(100 * counts.get(b, 0) / total) if total else 0 for b in BUCKETS},
            "model": None if pace is None else {"bucket": BUCKETS[0 if pace < 5.5 else 1 if pace < 10.5 else 2], "pace": round(pace, 1)}}

@router.get("/summary")
async def summary(match_id: str):
    with SessionLocal() as db:
        newest = db.scalar(select(func.max(Ball.cycle)).where(Ball.match_id == match_id))
        balls = db.scalars(select(Ball).where(Ball.match_id == match_id, Ball.cycle >= (newest or 1) - 1).order_by(Ball.seq)).all()
    ends = [(b, m) for b, m in zip(balls, messages(balls)) if m["next"]["innings"] != b.innings]
    if not ends:
        return {"summary": None}
    last, final = ends[-1]
    runs, wickets, overs = {}, {}, {}
    for b in balls:
        if (b.cycle, b.innings) == (last.cycle, last.innings):
            runs[b.batter] = runs.get(b.batter, 0) + b.runs
            wickets[b.bowler] = wickets.get(b.bowler, 0) + b.is_wicket
            overs[b.over] = overs.get(b.over, 0) + b.runs + bool(b.extra_type)
    batter, bowler, big = max(runs, key=runs.get), max(wickets, key=wickets.get), max(overs, key=overs.get)
    highlights = [f"{batter} top scored with {runs[batter]} runs.", f"{bowler} took {wickets[bowler]} wickets, the most.",
                  f"Over {big} was the biggest, with {overs[big]} runs."]
    title = f"Innings {last.innings}: {final['score']['runs']}/{final['score']['wickets']} in {final['score']['overs']} overs"
    key = (last.cycle, last.innings)
    if key not in headlines:
        text = await complete("Write one short cricket headline from these facts only. Add no new numbers.", json.dumps([title, *highlights]), background=True)
        numbers = lambda s: set(re.findall(r"\d+(?:\.\d+)?", s))
        if text and len(text) < 160 and numbers(text) <= numbers(title + " ".join(highlights)):
            headlines[key] = text
    return {"summary": {"title": title, "headline": headlines.get(key), "highlights": highlights}}
