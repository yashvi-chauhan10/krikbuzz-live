import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.core.security import read_token
from app.db.session import SessionLocal
from app.models.user import User

bearer = HTTPBearer(auto_error=False)

def get_current_user(cred: HTTPAuthorizationCredentials | None = Depends(bearer)) -> User:
    error = HTTPException(401, "Please log in again")
    if not cred:
        raise error
    try:
        user_id = read_token(cred.credentials)
        with SessionLocal() as db:  # give the connection back now, not when the request ends
            user = db.get(User, user_id)
    except (jwt.InvalidTokenError, ValueError):
        raise error
    if not user or not user.is_active:
        raise error
    return user

def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Admins only")
    return user
