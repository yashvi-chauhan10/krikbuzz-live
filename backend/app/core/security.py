import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from app.core.config import settings

# OWASP's minimum Argon2id settings: safe, and light enough for a small server.
hasher = PasswordHash((Argon2Hasher(time_cost=2, memory_cost=19456, parallelism=1),))
DUMMY_HASH = hasher.hash("not-a-real-password")
# Two threads do all hashing. Each thread that hashes keeps about 19 MB, so using every
# request thread would run a 512 MB server out of memory during a rush of logins.
hashing = ThreadPoolExecutor(2)

def hash_password(password: str) -> str:
    return hashing.submit(hasher.hash, password).result()

def verify_password(password: str, password_hash: str) -> bool:
    return hashing.submit(hasher.verify, password, password_hash).result()

def create_token(user_id: uuid.UUID) -> str:
    now = datetime.now(timezone.utc)
    claims = {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=settings.token_minutes)}
    return jwt.encode(claims, settings.jwt_secret, algorithm="HS256")

def read_token(token: str) -> uuid.UUID:
    claims = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"], options={"require": ["sub", "exp"]})
    return uuid.UUID(claims["sub"])
