from fastapi.testclient import TestClient
from app.core.security import create_token
from app.db.session import Base, SessionLocal, engine
from app.main import app
from app.models.user import User

def test_only_admins_can_delete_and_everyone_sees_it():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        fan, admin = (User(name=r, email=f"{r}@example.com", password_hash="x", role=r) for r in ("fan", "admin"))
        db.add_all([fan, admin])
        db.commit()
        fan, admin = ({"Authorization": f"Bearer {create_token(u.id)}"} for u in (fan, admin))
    c, url = TestClient(app), "/api/matches/demo/chat"
    with c, c.websocket_connect("/ws?matchId=demo&since=0") as ws:
        def next_chat():
            while (m := ws.receive_json())["type"] not in ("chat_message", "chat_deleted"):
                pass
            return m
        sent = c.post(url, json={"text": "hello"}, headers=fan).json()["id"]
        assert next_chat()["id"] == sent
        assert c.delete(f"{url}/{sent}").status_code == 401
        assert c.delete(f"{url}/{sent}", headers=fan).status_code == 403
        assert c.delete(f"{url}/{sent}", headers=admin).status_code == 200
        assert next_chat() == {"type": "chat_deleted", "id": sent}
        assert c.delete(f"{url}/{sent}", headers=admin).status_code == 404
    assert c.get(url).json() == {"messages": []}
