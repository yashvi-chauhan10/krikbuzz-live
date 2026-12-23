import os
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["JWT_SECRET"] = "test-secret-" * 4
from fastapi.testclient import TestClient
from app.db.session import Base, engine
from app.main import app

def test_auth_and_roles():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    c = TestClient(app)
    user = {"name": "A", "email": "a@example.com", "password": "secret123", "role": "admin"}
    r = c.post("/api/auth/signup", json=user)
    assert r.status_code == 201 and r.json()["user"]["role"] == "fan"
    assert c.post("/api/auth/signup", json=user).status_code == 409
    assert c.post("/api/auth/login", json={**user, "password": "wrong"}).status_code == 401
    head = {"Authorization": f"Bearer {r.json()['token']}"}
    assert c.get("/api/auth/me", headers=head).status_code == 200
    assert c.get("/api/auth/me").status_code == 401
    assert c.post("/api/matches/demo/simulate", headers=head).status_code == 403
