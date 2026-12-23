import os
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["JWT_SECRET"] = "test-secret-" * 4
from fastapi.testclient import TestClient
from app.db.session import Base, engine
from app.main import app
from app.seed import seed
from app.services.predictions import points
from app.simulator.engine import bowl

def test_points():
    assert [points("0-5", runs) for runs in (5, 6, 11)] == [10, 3, 0]

def test_predict_lock_and_score():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    seed()
    c = TestClient(app)
    token = c.post("/api/auth/signup", json={"name": "A", "email": "a@example.com", "password": "secret123"}).json()["token"]
    head = {"Authorization": f"Bearer {token}"}
    url = "/api/matches/demo/predictions"
    pick = {"innings": 1, "over": 1, "bucket": "6-10"}
    assert c.post(url, json=pick, headers=head).status_code == 201
    assert c.post(url, json=pick, headers=head).status_code == 409
    bowl()
    assert c.post(url, json=pick, headers=head).status_code == 409  # locked
    while bowl()["next"]["over"] == 1:
        pass
    board = c.get("/api/matches/demo/leaderboard").json()["leaderboard"]
    assert board[0]["points"] in (0, 3, 10)
