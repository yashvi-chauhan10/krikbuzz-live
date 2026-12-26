"""The demo runs forever, so replay must not grow forever."""
import pytest
from fastapi.testclient import TestClient
from app.db.session import Base, SessionLocal, engine
from app.main import app
from app.models.ball import Ball
from app.simulator.engine import MAX_LOOPS

LOOPS, PER_LOOP = MAX_LOOPS + 6, 4
LAST = LOOPS * PER_LOOP

@pytest.fixture(autouse=True)
def long_history():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        db.add_all(Ball(match_id="demo", seq=i + 1, cycle=i // PER_LOOP + 1, innings=1, over=1, ball=i % PER_LOOP + 1,
                        batter="A", bowler="B", runs=1, is_wicket=False, commentary="x") for i in range(LAST))
        db.commit()

def seqs(since):
    return [b["seq"] for b in TestClient(app).get(f"/api/matches/demo/balls?since={since}").json()["balls"]]

def test_new_fan_gets_two_matches():
    assert seqs(0) == list(range(LAST - 2 * PER_LOOP + 1, LAST + 1))

def test_reconnecting_fan_misses_nothing():
    since = LAST - 10 * PER_LOOP - 2  # ten matches ago, part-way through one
    assert seqs(since) == list(range(since + 1, LAST + 1))
    with TestClient(app).websocket_connect(f"/ws?matchId=demo&since={since}") as ws:
        assert [ws.receive_json()["seq"] for _ in range(LAST - since)] == list(range(since + 1, LAST + 1))

def test_score_is_right_when_replay_starts_mid_match():
    ball = TestClient(app).get(f"/api/matches/demo/balls?since={LAST - 1}").json()["balls"][0]
    assert ball["score"]["runs"] == PER_LOOP

def test_very_old_since_is_limited():
    assert seqs(1) == list(range(LAST - MAX_LOOPS * PER_LOOP + 1, LAST + 1))

def test_up_to_date_fan_gets_nothing():
    assert seqs(LAST) == []
