from alembic import context
from app.db.session import Base, engine
from app.models import ball, chat, match, prediction, user  # noqa: F401

with engine.connect() as conn:
    context.configure(connection=conn, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
