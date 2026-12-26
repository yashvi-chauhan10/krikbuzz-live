import asyncio
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.api.v1.matches import check
from app.db.session import SessionLocal, get_db
from app.models.prediction import Prediction
from app.models.user import User
from app.simulator.engine import lock, open_over

router = APIRouter(prefix="/api/matches/{match_id}", dependencies=[Depends(check)])

class Pick(BaseModel):
    innings: int
    over: int
    bucket: Literal["0-5", "6-10", "11+"]

def save(match_id: str, pick: Pick, user_id):
    cycle, innings, over = open_over()
    if (pick.innings, pick.over) != (innings, over):
        raise HTTPException(409, "That over is locked or not open yet")
    with SessionLocal() as db:
        db.add(Prediction(user_id=user_id, match_id=match_id, cycle=cycle, **pick.model_dump()))
        try:
            db.commit()
        except IntegrityError:
            raise HTTPException(409, "You already predicted this over")

@router.post("/predictions", status_code=201)
async def predict(match_id: str, pick: Pick, user: User = Depends(get_current_user)):
    async with lock:  # no ball can be bowled while we check and save
        await asyncio.to_thread(save, match_id, pick, user.id)  # database work must not block the live feed
    return pick

@router.get("/leaderboard")
def leaderboard(match_id: str, db: Session = Depends(get_db)):
    total = func.coalesce(func.sum(Prediction.points), 0)
    rows = db.execute(select(User.name, total).join(Prediction, Prediction.user_id == User.id)
                      .where(Prediction.match_id == match_id).group_by(User.id, User.name)
                      .order_by(total.desc(), User.name).limit(20))
    return {"leaderboard": [{"name": name, "points": value} for name, value in rows]}
