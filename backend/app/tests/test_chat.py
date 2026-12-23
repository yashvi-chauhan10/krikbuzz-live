import os
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["JWT_SECRET"] = "test-secret-" * 4
os.environ["AI_KEY"] = ""  # tests never call the real AI
from fastapi.testclient import TestClient
from app.db.session import Base, engine
from app.main import app

def test_chat_moderation_and_rate_limit():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    c = TestClient(app)
    token = c.post("/api/auth/signup", json={"name": "A", "email": "a@example.com", "password": "secret123"}).json()["token"]
    head = {"Authorization": f"Bearer {token}"}
    say = lambda text: c.post("/api/matches/demo/chat", json={"text": text}, headers=head).status_code
    assert c.post("/api/matches/demo/chat", json={"text": "hi"}).status_code == 401
    assert say("Great shot!") == 201
    assert say("you chutiya") == 422
    assert [say("go team") for _ in range(4)] == [201, 201, 201, 429]
