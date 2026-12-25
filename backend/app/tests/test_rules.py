import pytest
from fastapi.testclient import TestClient
from app.core.security import hasher
from app.db.session import Base, SessionLocal, engine
from app.main import app
from app.models.user import User
from app.seed import seed
from app.simulator import engine as sim

@pytest.fixture(autouse=True)
def fresh_database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    seed()

def force(monkeypatch, chance, runs=1):
    monkeypatch.setattr(sim.random, "random", lambda: chance)
    monkeypatch.setattr(sim.random, "choice", lambda _: runs)

@pytest.mark.parametrize("chance", [0.01, 0.035])  # wide, no-ball
def test_extras_add_a_run_but_not_a_ball(monkeypatch, chance):
    force(monkeypatch, chance)
    score = sim.bowl()["score"]
    assert (score["runs"], score["overs"]) == (1, "0.0")

def test_over_ends_after_six_legal_balls(monkeypatch):
    force(monkeypatch, 0.5)
    six = [sim.bowl() for _ in range(6)]
    assert six[-1]["score"]["overs"] == "1.0" and six[-1]["next"]["over"] == 2
    assert sim.bowl()["over"] == 2

def test_innings_changes_after_ten_wickets(monkeypatch):
    force(monkeypatch, 0.99)
    first = [sim.bowl() for _ in range(10)]
    assert first[-1]["score"]["wickets"] == 10 and first[-1]["next"] == {"innings": 2, "over": 1}
    chase = sim.bowl()
    assert chase["innings"] == 2 and chase["score"]["target"] == 1

def test_scorecard_adds_up(monkeypatch):
    force(monkeypatch, 0.5, runs=4)
    for _ in range(3):
        sim.bowl()
    card = TestClient(app).get("/api/matches/demo/scorecard").json()["innings"][0]
    assert card["total"] == 12 == sum(b["runs"] for b in card["batting"]) + card["extras"]
    assert card["bowling"][0]["overs"] == "0.3"

def test_admin_can_simulate():
    with SessionLocal() as db:
        db.add(User(name="Admin", email="admin@example.com", password_hash=hasher.hash("secret123"), role="admin"))
        db.commit()
    c = TestClient(app)
    token = c.post("/api/auth/login", json={"email": "admin@example.com", "password": "secret123"}).json()["token"]
    r = c.post("/api/matches/demo/simulate", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200 and r.json()["seq"] == 1
