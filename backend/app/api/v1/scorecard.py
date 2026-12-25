from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.api.v1.matches import check
from app.db.session import get_db
from app.models.ball import Ball
from app.models.prediction import Prediction
from app.models.user import User
from app.services.scorecard import scorecard

router = APIRouter(prefix="/api/matches/{match_id}", dependencies=[Depends(check)])

@router.get("/scorecard")
def card(match_id: str, db: Session = Depends(get_db)):
    cycle = db.scalar(select(func.max(Ball.cycle)).where(Ball.match_id == match_id))
    balls = db.scalars(select(Ball).where(Ball.match_id == match_id, Ball.cycle == cycle).order_by(Ball.seq)).all()
    return {"innings": scorecard(balls)}

@router.get("/my-result")
def my_result(match_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.scalar(select(Prediction).where(Prediction.user_id == user.id, Prediction.match_id == match_id,
                  Prediction.points.is_not(None)).order_by(Prediction.cycle.desc(), Prediction.innings.desc(),
                  Prediction.over.desc()).limit(1))
    if not p:
        return {"result": None}
    balls = db.scalars(select(Ball).where(Ball.match_id == match_id, Ball.cycle == p.cycle,
                       Ball.innings == p.innings, Ball.over == p.over)).all()
    return {"result": {"innings": p.innings, "over": p.over, "pick": p.bucket, "points": p.points,
                       "actual": sum(b.runs + bool(b.extra_type) for b in balls)}}
