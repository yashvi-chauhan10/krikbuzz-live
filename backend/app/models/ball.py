from datetime import datetime
from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base

class Ball(Base):
    __tablename__ = "balls"
    match_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    seq: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    cycle: Mapped[int] = mapped_column(index=True)  # which replay of the demo match
    innings: Mapped[int]
    over: Mapped[int]
    ball: Mapped[int]
    batter: Mapped[str] = mapped_column(String(40))
    bowler: Mapped[str] = mapped_column(String(40))
    runs: Mapped[int]  # off the bat
    extra_type: Mapped[str | None] = mapped_column(String(2))  # wd or nb
    is_wicket: Mapped[bool]
    commentary: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
