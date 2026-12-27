# Architecture

```mermaid
flowchart LR
  Fan[Web app: Next.js on Vercel] -->|REST| API[FastAPI on Render]
  Fan <-->|WebSocket| Hub[WebSocket hub]
  Sim[Ball simulator] -->|1. save| DB[(PostgreSQL)]
  Sim -->|2. broadcast| Hub
  API --> DB
  API -->|chat| Hub
  API -->|moderation, questions| AI[Groq]
  Sim -.->|commentary, in background| AI
  Hub <-.->|optional| Redis[(Redis pub/sub)]
```

The API, hub and simulator run in one server process.

## Key flows
- **Live ball:** the simulator bowls about every 2.5 seconds, saves the ball with the next `seq`, then broadcasts it.
- **Reconnect:** the client sends its last `seq`. The server joins it to the live queue, replays missed balls from the database, then sends live balls, skipping duplicates. Replay goes back up to 24 demo matches.
- **Predictions:** a lock shared with the simulator stops picks once an over starts. A database constraint allows one pick per fan per over. Points are 10, 3 or 0.
- **Chat:** 5 messages per 10 seconds, then a word list and AI moderation. If the AI is unavailable, only the word list applies.
- **Ask the match:** the AI only picks the question type. Code calculates the answer from stored balls, and unsupported questions are refused.
- **Commentary:** the AI writes lines for each outcome, which are checked against the ball and reused with the right names. It never delays the feed.

## Data
`users`, `teams`, `players`, `matches`, `balls` (key: match and `seq`), `predictions`, `chat_messages`. Alembic manages the schema.

## Security
Argon2 password hashing, expiring JWT tokens, and fan and admin roles checked on the server.

## Limits and scaling
One process is the first limit. Redis can link several servers, with the simulator on only one. Rate limits and the prediction lock are still per server, so they would need to move to Redis or the database.
