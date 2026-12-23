import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"

def upgrade():
    def col(name, kind, **kw):
        return sa.Column(name, kind, nullable=kw.pop("nullable", False), **kw)
    op.create_table("balls",
        col("match_id", sa.String(20), primary_key=True),
        col("seq", sa.Integer, primary_key=True, autoincrement=False),
        col("cycle", sa.Integer), col("innings", sa.Integer), col("over", sa.Integer), col("ball", sa.Integer),
        col("batter", sa.String(40)), col("bowler", sa.String(40)), col("runs", sa.Integer),
        col("extra_type", sa.String(2), nullable=True), col("is_wicket", sa.Boolean),
        col("commentary", sa.String(200)),
        col("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_balls_cycle", "balls", ["cycle"])

def downgrade():
    op.drop_table("balls")
