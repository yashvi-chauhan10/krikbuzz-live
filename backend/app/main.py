import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import auth, matches, predictions, chat, ask, extras, scorecard
from app.core.config import settings
from app.realtime.hub import hub, scale
from app.simulator.engine import run

@asynccontextmanager
async def lifespan(app: FastAPI):
    tasks = [asyncio.create_task(hub.listen())]
    if scale.run_simulator:
        tasks.append(asyncio.create_task(run()))
    yield
    for task in tasks:
        task.cancel()

app = FastAPI(title="Krikbuzz Live", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin], allow_methods=["*"], allow_headers=["*"])
app.include_router(auth.router)
app.include_router(matches.router)
app.include_router(predictions.router)
app.include_router(chat.router)
app.include_router(ask.router)
app.include_router(extras.router)
app.include_router(scorecard.router)

@app.get("/api/health")
def health():
    return {"status": "ok"}
