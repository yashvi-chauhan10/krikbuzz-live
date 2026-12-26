import asyncio
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy import func, select
from app.api.deps import require_admin
from app.models.ball import Ball
from app.realtime.hub import hub
from app.db.session import SessionLocal
from app.simulator.engine import load_teams, replay, tick

router = APIRouter()
catching_up = asyncio.Semaphore(2)  # few replays at once, so the simulator always has a free thread

async def missed(match_id: str, since: int):
    async with catching_up:
        return await asyncio.to_thread(replay, match_id, since)

def check(match_id: str):
    if match_id != "demo":
        raise HTTPException(404, "Match not found")

@router.get("/api/matches")
def matches():
    with SessionLocal() as db:
        return [{"id": "demo", "teams": [name for name, _ in load_teams(db, "demo")], "status": "live",
                 "lastSeq": db.scalar(select(func.coalesce(func.max(Ball.seq), 0)).where(Ball.match_id == "demo"))}]

@router.get("/api/matches/{match_id}/balls", dependencies=[Depends(check)])
def balls(match_id: str, since: int = 0):
    return {"balls": replay(match_id, since)}

@router.post("/api/matches/{match_id}/simulate", dependencies=[Depends(require_admin), Depends(check)])
async def simulate(match_id: str):
    return await tick()

@router.websocket("/ws")
async def live(ws: WebSocket, match_id: str = Query(alias="matchId"), since: int = 0):
    if match_id != "demo":
        await ws.close(code=1008)
        return
    await ws.accept()
    queue = hub.join(match_id)  # join first, then replay, so no ball is lost
    try:
        last = since
        for message in await missed(match_id, since):
            await ws.send_json(message)
            await asyncio.sleep(0)  # let live balls through during a long replay
            last = message["seq"]
        while (message := await queue.get()) is not None:
            if message["type"] != "ball":
                await ws.send_json(message)
            elif message["seq"] > last:
                if message["seq"] > last + 1:  # a shared-queue gap: fill it from the database
                    for old in await missed(match_id, last):
                        if old["seq"] < message["seq"]:
                            await ws.send_json(old)
                await ws.send_json(message)
                last = message["seq"]
        await ws.close(code=1013)
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        hub.leave(match_id, queue)
