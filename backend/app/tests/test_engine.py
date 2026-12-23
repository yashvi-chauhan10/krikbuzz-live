import os
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["JWT_SECRET"] = "test-secret-" * 4
from fastapi.testclient import TestClient
from app.db.session import Base, engine
from app.main import app
from app.models.ball import Ball
from app.services.scoring import Innings
from app.seed import seed
from app.simulator.engine import bowl

def test_wide_is_not_a_legal_ball():
    s = Innings()
    s.apply(Ball(runs=0, extra_type="wd", is_wicket=False))
    s.apply(Ball(runs=4, extra_type=None, is_wicket=False))
    assert (s.runs, s.score()["overs"]) == (5, "0.1")

def test_replay():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    seed()
    for _ in range(3):
        bowl()
    client = TestClient(app)  # no "with", so the automatic loop stays off
    assert [b["seq"] for b in client.get("/api/matches/demo/balls?since=1").json()["balls"]] == [2, 3]
    with client.websocket_connect("/ws?matchId=demo&since=1") as ws:
        assert [ws.receive_json()["seq"], ws.receive_json()["seq"]] == [2, 3]
