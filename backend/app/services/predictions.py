from sqlalchemy import select
from app.models.prediction import Prediction

BUCKETS = ["0-5", "6-10", "11+"]

def points(pick: str, runs: int) -> int:
    actual = 0 if runs <= 5 else 1 if runs <= 10 else 2
    return {0: 10, 1: 3}.get(abs(BUCKETS.index(pick) - actual), 0)

def settle(db, cycle: int, innings: int, over: int, runs: int):
    query = select(Prediction).where(Prediction.match_id == "demo", Prediction.cycle == cycle,
                                     Prediction.innings == innings, Prediction.over == over)
    for p in db.scalars(query):
        p.points = points(p.bucket, runs)
