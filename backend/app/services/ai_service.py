import asyncio
import json
import logging
import re
import time
import httpx
from sqlalchemy import update
from app.db.session import SessionLocal
from app.models.ball import Ball
from app.realtime.hub import hub
from app.services.moderation import ai

paused_until = 0.0  # set after a rate-limit reply

async def complete(system: str, user: str) -> str | None:
    """Ask the AI. Returns None on any failure, so callers can fall back."""
    global paused_until
    if not ai.ai_key or time.monotonic() < paused_until:
        return None
    try:
        async with httpx.AsyncClient(timeout=4) as client:
            r = await client.post(ai.ai_url, headers={"Authorization": f"Bearer {ai.ai_key}"}, json={
                "model": ai.ai_model, "temperature": 0.3,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
            if r.status_code == 429:
                paused_until = time.monotonic() + 60
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()
    except (httpx.HTTPError, KeyError, IndexError, ValueError, AttributeError) as error:
        logging.warning("AI call failed: %s", error)
        return None

def safe_line(text: str, ball: dict) -> bool:
    """Reject commentary that has numbers or contradicts the delivery."""
    low, runs = text.lower(), ball["runs"]
    if len(text) > 200 or "\n" in text or re.search(r"\d|hundred|fifty|century", low):
        return False
    if not ball["isWicket"] and re.search(r"\b(out|wicket|bowled|caught)\b", low):
        return False
    if runs != 6 and re.search(r"\bsix\b", low):
        return False
    return runs in (4, 6) or not re.search(r"\b(four|boundary)\b", low)

def save(seq: int, text: str):
    with SessionLocal() as db:
        db.execute(update(Ball).where(Ball.match_id == "demo", Ball.seq == seq).values(commentary=text))
        db.commit()

async def commentate(ball: dict):
    facts = {key: ball[key] for key in ("batter", "bowler", "runs", "extraType", "isWicket")}
    text = await complete("Write one short, lively cricket commentary line using only this JSON. "
                          "No digits, statistics, history, shot types or fielders.", json.dumps(facts))
    if text and safe_line(text, ball):
        await asyncio.to_thread(save, ball["seq"], text)
        hub.publish("demo", {"type": "commentary", "seq": ball["seq"], "text": text})
