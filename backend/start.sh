#!/bin/sh
# Production start: update the database, then run ONE server process.
set -e
alembic upgrade head
python -m app.seed
python -m app.create_admin || echo "Admin not created (see the line above); continuing"
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --workers 1
