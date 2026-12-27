import threading
import time
from app.core import security

def test_only_two_passwords_are_hashed_at_once(monkeypatch):
    running, most, count = [], [], threading.Lock()
    class SlowHasher:
        def verify(self, password, password_hash):
            with count:
                running.append(1)
                most.append(len(running))
            time.sleep(0.02)
            with count:
                running.pop()
            return True
    monkeypatch.setattr(security, "hasher", SlowHasher())
    threads = [threading.Thread(target=security.verify_password, args=("a", "b")) for _ in range(10)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(most) == 10 and max(most) == 2
