from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as Db
from app.api.deps import get_current_user
from app.core.security import DUMMY_HASH, create_token, hash_password, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import Login, Session, Signup, UserOut

router = APIRouter(prefix="/api/auth")

def session(user: User):
    return {"token": create_token(user.id), "user": user}

@router.post("/signup", response_model=Session, status_code=201)
def signup(body: Signup, db: Db = Depends(get_db)):
    user = User(name=body.name.strip(), email=body.email.lower(), password_hash=hash_password(body.password), role="fan")
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "That email is already registered")
    return session(user)

@router.post("/login", response_model=Session)
def login(body: Login, db: Db = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    db.close()  # don't hold a connection while waiting to check the password
    # Always verify a hash, so response time doesn't reveal which emails exist.
    ok = verify_password(body.password, user.password_hash if user else DUMMY_HASH)
    if not user or not ok or not user.is_active:
        raise HTTPException(401, "Wrong email or password")
    return session(user)

@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
