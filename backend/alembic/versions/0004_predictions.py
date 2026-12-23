import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"

def upgrade():
    def col(name, kind, *args, **kw):
        return sa.Column(name, kind, *args, nullable=kw.pop("nullable", False), **kw)
    op.create_table("predictions", col("id", sa.Integer, primary_key=True),
        col("user_id", sa.Uuid, sa.ForeignKey("users.id")), col("match_id", sa.String(20)),
        col("cycle", sa.Integer), col("innings", sa.Integer), col("over", sa.Integer),
        col("bucket", sa.String(5)), col("points", sa.Integer, nullable=True),
        sa.UniqueConstraint("user_id", "match_id", "cycle", "innings", "over"))

def downgrade():
    op.drop_table("predictions")
