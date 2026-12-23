import uuid
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from app.core.config import settings

hasher = PasswordHash.recommended()  # Argon2
DUMMY_HASH = hasher.hash("not-a-real-password")

def create_token(user_id: uuid.UUID) -> str:
    now = datetime.now(timezone.utc)
    claims = {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=settings.token_minutes)}
    return jwt.encode(claims, settings.jwt_secret, algorithm="HS256")

def read_token(token: str) -> uuid.UUID:
    claims = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"], options={"require": ["sub", "exp"]})
    return uuid.UUID(claims["sub"])
