import uuid
from sqlalchemy import ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base

class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (UniqueConstraint("user_id", "match_id", "cycle", "innings", "over"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"))
    match_id: Mapped[str] = mapped_column(String(20))
    cycle: Mapped[int]
    innings: Mapped[int]
    over: Mapped[int]
    bucket: Mapped[str] = mapped_column(String(5))
    points: Mapped[int | None]  # empty until the over ends
