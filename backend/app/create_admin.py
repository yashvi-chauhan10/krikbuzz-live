from sqlalchemy import select
from app.core.config import settings
from app.core.security import hasher
from app.db.session import SessionLocal
from app.models.user import User

email = settings.admin_email.lower()
if not email or len(settings.admin_password) < 8:
    raise SystemExit("Set ADMIN_EMAIL and ADMIN_PASSWORD (8+ characters) in .env")
with SessionLocal() as db:
    if db.scalar(select(User).where(User.email == email)):
        raise SystemExit("That email already exists; nothing changed")
    db.add(User(name="Admin", email=email, password_hash=hasher.hash(settings.admin_password), role="admin"))
    db.commit()
    print("Admin created")
