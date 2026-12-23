import time
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.api.v1.matches import check
from app.db.session import get_db
from app.models.chat import ChatMessage
from app.models.user import User
from app.realtime.hub import hub
from app.services.moderation import is_abusive

router = APIRouter(prefix="/api/matches/{match_id}", dependencies=[Depends(check)])
recent: dict = {}  # user id -> times of recent messages (single server only)

class Message(BaseModel):
    text: str = Field(min_length=1, max_length=300)

@router.post("/chat", status_code=201)
async def send(match_id: str, body: Message, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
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
    row = ChatMessage(user_id=user.id, match_id=match_id, message=text, moderation_status="allowed")
    db.add(row)
    db.commit()
    message = {"type": "chat_message", "id": row.id, "name": user.name, "text": text}
    hub.publish(match_id, message)
    return message
