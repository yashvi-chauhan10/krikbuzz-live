from fastapi.testclient import TestClient
from app.db.session import Base, engine
from app.main import app
from app.seed import seed

def test_extras_when_empty():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    seed()
    c = TestClient(app)
    base = "/api/matches/demo/"
    assert c.get(base + "chat").json() == {"messages": []}
    assert c.get(base + "votes").json()["total"] == 0
    assert c.get(base + "summary").json() == {"summary": None}
