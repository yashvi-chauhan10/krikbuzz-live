import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"

def upgrade():
    def col(name, kind, *args, **kw):
        return sa.Column(name, kind, *args, nullable=False, **kw)
    op.create_table("chat_messages", col("id", sa.Integer, primary_key=True),
        col("user_id", sa.Uuid, sa.ForeignKey("users.id")), col("match_id", sa.String(20)),
        col("message", sa.String(300)), col("moderation_status", sa.String(10)),
        col("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_chat_messages_match_id", "chat_messages", ["match_id"])

def downgrade():
    op.drop_table("chat_messages")
