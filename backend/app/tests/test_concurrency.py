"""Many fans acting at once must not use up the database connections."""
import asyncio
import httpx
import pytest
from sqlalchemy import func, select
from app.api.v1 import chat, predictions
from app.core.security import create_token
from app.db.session import Base, SessionLocal, engine
from app.main import app
from app.models.prediction import Prediction
from app.models.user import User
from app.seed import seed

FANS = 50  # more than the connection pool holds

@pytest.fixture
def heads(monkeypatch):
    monkeypatch.setattr(engine.pool, "_timeout", 2)  # fail quickly instead of hanging
    monkeypatch.setattr(predictions, "lock", asyncio.Lock())  # each test runs its own event loop
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    seed()
    with SessionLocal() as db:
        users = [User(name=f"Fan {i}", email=f"fan{i}@example.com", password_hash="x", role="fan") for i in range(FANS)]
        db.add_all(users)
        db.commit()
        return [{"Authorization": f"Bearer {create_token(u.id)}"} for u in users]

def post_all(path, body, heads):
    async def go():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test") as c:
            return await asyncio.gather(*(c.post(f"/api/matches/demo/{path}", json=body, headers=h) for h in heads))
    return [r.status_code for r in asyncio.run(go())]

def test_all_fans_predict_at_once(heads):
    pick = {"innings": 1, "over": 1, "bucket": "0-5"}
    assert post_all("predictions", pick, heads) == [201] * FANS
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Prediction)) == FANS

def test_double_tap_saves_one_prediction(heads):
    codes = post_all("predictions", {"innings": 1, "over": 1, "bucket": "0-5"}, heads[:1] * 5)
    assert sorted(codes) == [201, 409, 409, 409, 409]

def test_chat_holds_no_connection_while_the_ai_thinks(heads, monkeypatch):
    held = []
    async def slow_ai(text):
        await asyncio.sleep(0.5)
        held.append(engine.pool.checkedout())
        return True
    monkeypatch.setattr(chat, "is_abusive", slow_ai)
    assert post_all("chat", {"text": "go team"}, heads) == [422] * FANS
    assert held == [0] * FANS
