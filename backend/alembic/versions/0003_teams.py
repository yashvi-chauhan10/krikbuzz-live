import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"

def col(name, kind, *args, **kw):
    return sa.Column(name, kind, *args, nullable=False, **kw)

def upgrade():
    op.create_table("teams", col("id", sa.Integer, primary_key=True),
        col("name", sa.String(50), unique=True), col("short_name", sa.String(5)))
    op.create_table("players", col("id", sa.Integer, primary_key=True),
        col("team_id", sa.Integer, sa.ForeignKey("teams.id")), col("name", sa.String(40)),
        col("batting_order", sa.Integer), sa.UniqueConstraint("team_id", "batting_order"))
    op.create_table("matches", col("id", sa.String(20), primary_key=True),
        col("team1_id", sa.Integer, sa.ForeignKey("teams.id")),
        col("team2_id", sa.Integer, sa.ForeignKey("teams.id")), col("status", sa.String(10)))

def downgrade():
    for table in ("matches", "players", "teams"):
        op.drop_table(table)
