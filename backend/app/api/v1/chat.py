import asyncio
import time
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.api.deps import get_current_user, require_admin
from app.api.v1.matches import check
from app.db.session import SessionLocal
from app.models.chat import ChatMessage
from app.models.user import User
from app.realtime.hub import hub
from app.services.moderation import is_abusive

router = APIRouter(prefix="/api/matches/{match_id}", dependencies=[Depends(check)])
recent: dict = {}  # user id -> times of recent messages (single server only)

class Message(BaseModel):
    text: str = Field(min_length=1, max_length=300)

def save(match_id: str, user_id, text: str) -> int:
    with SessionLocal() as db:
        row = ChatMessage(user_id=user_id, match_id=match_id, message=text, moderation_status="allowed")
        db.add(row)
        db.commit()
        return row.id

@router.post("/chat", status_code=201)
async def send(match_id: str, body: Message, user: User = Depends(get_current_user)):
    now = time.monotonic()
    times = [t for t in recent.get(user.id, []) if now - t < 10]
    if len(times) >= 5:
        raise HTTPException(429, "Slow down: 5 messages per 10 seconds")
    recent[user.id] = [*times, now]
    text = body.text.strip()
    if not text:
        raise HTTPException(422, "Write a message first")
    if await is_abusive(text):
        raise HTTPException(422, "Message blocked as abusive")
    message = {"type": "chat_message", "id": await asyncio.to_thread(save, match_id, user.id, text), "name": user.name, "text": text}
    hub.publish(match_id, message)
    return message

def remove(match_id: str, message_id: int) -> bool:
    with SessionLocal() as db:
        row = db.get(ChatMessage, message_id)
        if not row or row.match_id != match_id:
            return False
        db.delete(row)
        db.commit()
        return True

@router.delete("/chat/{message_id}", dependencies=[Depends(require_admin)])
async def delete(match_id: str, message_id: int):
    if not await asyncio.to_thread(remove, match_id, message_id):
        raise HTTPException(404, "Message not found")
    hub.publish(match_id, {"type": "chat_deleted", "id": message_id})  # disappears for everyone
    return {"id": message_id}
