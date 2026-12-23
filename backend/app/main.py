import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import auth, matches, predictions, chat, ask
from app.core.config import settings
from app.simulator.engine import run

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(run())
    yield
    task.cancel()

app = FastAPI(title="Krikbuzz Live", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin], allow_methods=["*"], allow_headers=["*"])
app.include_router(auth.router)
app.include_router(matches.router)
app.include_router(predictions.router)
app.include_router(chat.router)
app.include_router(ask.router)

@app.get("/api/health")
def health():
    return {"status": "ok"}
