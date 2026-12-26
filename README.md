# Krikbuzz Live
Real-time cricket match centre: Next.js, FastAPI, PostgreSQL, Alembic, WebSockets, Groq.

## Run locally (Mac, with PostgreSQL running and a `krikbuzz` database)
Backend:

    cd backend
    python3.15 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env        # set DATABASE_URL, JWT_SECRET, ADMIN_PASSWORD, AI_KEY
    alembic upgrade head
    python -m app.seed
    python -m app.create_admin
    uvicorn app.main:app --reload

Frontend: `cd frontend && npm install && cp .env.example .env.local && npm run dev`

Tests: `python -m pytest`. Load test with the server running: `python loadtest.py http://127.0.0.1:8000`

## Rules chosen
- Predictions: next unstarted over only. 10 points for the right bucket, 3 for a neighbouring one.
- The demo loops; predictions and stats belong to the current loop.
- Ball history: `since=0` (a new fan) returns the current and previous demo match. Any other `since` returns every ball after it, up to 24 demo matches back (about 4 hours). Older balls stay in the database.
- Chat: 5 messages per 10 seconds. A word list always applies; AI moderation is added when available.

## Walkthrough
**Missed balls:** balls are committed before broadcast. A reconnecting client sends its last `seq`. The server joins it to the live queue first, then replays from the database, then sends the queue, skipping duplicates.

**Invented stats:** the AI only picks the question type; code computes the numbers. It can still pick the wrong type. Commentary with digits or obvious contradictions is rejected.

**100,000 fans:** the single process (connections, CPU, memory) and busy chat fan-out are likely to fail first. Next: several WebSocket servers linked by Redis, one separate simulator, database connection tuning, chat batching.

## Limits
Run one server process: the hub, simulator and rate limits are in memory. Wicket alerts work only while the page is open (not server push). With Redis, set RUN_SIMULATOR=false on all but one instance; rate limits and the prediction lock remain per instance.
On Groq's free tier, rate limits mean many balls show template commentary instead of AI commentary.

## Load test results
Local, 50 clients: PASS. 11 balls, 0 missing, in order, max gap between clients 4 ms, reconnect replay without gaps.

Live: not tested yet.
