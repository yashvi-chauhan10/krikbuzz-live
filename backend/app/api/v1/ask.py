import asyncio
import time
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.api.deps import get_current_user
from app.api.v1.matches import check
from app.models.user import User
from app.services.ask import compute, pick_intent

router = APIRouter(prefix="/api/matches/{match_id}", dependencies=[Depends(check)])
recent: dict = {}

class Question(BaseModel):
    question: str = Field(min_length=1, max_length=300)

@router.post("/ask")
async def ask(body: Question, user: User = Depends(get_current_user)):
    now = time.monotonic()
    times = [t for t in recent.get(user.id, []) if now - t < 10]
    if len(times) >= 5:
        raise HTTPException(429, "Too many questions. Wait a few seconds")
    recent[user.id] = [*times, now]
    intent = await pick_intent(body.question)
    return {"answer": await asyncio.to_thread(compute, intent, body.question)}
