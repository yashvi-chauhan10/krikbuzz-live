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

## Deploy
The API and database run on Render (`render.yaml`) and the website runs on Vercel.

1. **Render:** New > Blueprint, choose this repo and fill in the values it asks for. For `FRONTEND_ORIGIN`, enter a placeholder such as `https://example.com`. Copy the API address when it is live.
2. **Vercel:** Add New > Project, choose this repo and set Root Directory to `frontend`. Add two variables, then deploy:
   - `NEXT_PUBLIC_API_BASE_URL` = `https://<api address>/api`
   - `NEXT_PUBLIC_WS_BASE_URL` = `wss://<api address>/ws`
3. **Render:** set `FRONTEND_ORIGIN` to the Vercel address and save, so the API accepts the website.
4. **Check:** run `python loadtest.py https://<api address>` from `backend`.

`start.sh` runs the migrations, seeds the demo match and creates the admin on every start. All three are safe to repeat.
Free plans: the API sleeps after 15 minutes without traffic and takes about a minute to wake, and the database expires after 30 days.
For judging, change the API plan to `0.5c-512mb` ($7 a month): it never sleeps, and a rush of logins doesn't slow the live feed.

## Rules chosen
- Predictions: next unstarted over only. 10 points for the right bucket, 3 for a neighbouring one.
- The demo loops; predictions and stats belong to the current loop.
- Ball history: `since=0` (a new fan) returns the current and previous demo match. Any other `since` returns every ball after it, up to 24 demo matches back (about 4 hours). Older balls stay in the database.
- Chat: 5 messages per 10 seconds. A word list always applies; AI moderation is added when available. Admins can delete messages from the match page.

## Walkthrough
**Missed balls:** balls are committed before broadcast. A reconnecting client sends its last `seq`. The server joins it to the live queue first, then replays from the database, then sends the queue, skipping duplicates.

**Invented stats:** the AI only picks the question type; code computes the numbers. It can still pick the wrong type. Commentary with digits or obvious contradictions is rejected.

**100,000 fans:** the single process (connections, CPU, memory) and busy chat fan-out are likely to fail first. Next: several WebSocket servers linked by Redis, one separate simulator, database connection tuning, chat batching.

## Limits
Run one server process: the hub, simulator and rate limits are in memory. Wicket alerts work only while the page is open (not server push). With Redis, set RUN_SIMULATOR=false on all but one instance; rate limits and the prediction lock remain per instance.
To stay within Groq's free tier, the AI writes up to 12 commentary lines for each outcome (four, wicket, wide...), refreshed over time, and each ball reuses one with its own player names. Until an outcome has its first AI line, its balls show plain template commentary.

## Load test results
Local, 50 clients: PASS. 11 balls, 0 missing, in order, max gap between clients 4 ms, reconnect replay without gaps.

Live: not tested yet.
