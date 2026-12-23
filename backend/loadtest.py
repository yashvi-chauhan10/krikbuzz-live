"""Usage: python loadtest.py http://127.0.0.1:8000"""
import asyncio, json, sys, time
import httpx, websockets

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
WS = BASE.replace("http", "ws", 1) + "/ws?matchId=demo&since="

async def collect(ws, seen, seconds):
    end = time.monotonic() + seconds
    while (left := end - time.monotonic()) > 0:
        try:
            message = json.loads(await asyncio.wait_for(ws.recv(), left))
        except asyncio.TimeoutError:
            break
        if message["type"] == "ball":
            seen.append((message["seq"], time.monotonic()))

async def main():
    async with httpx.AsyncClient(timeout=90) as http:
        start = (await http.get(f"{BASE}/api/matches")).json()[0]["lastSeq"]
    sockets = await asyncio.gather(*(websockets.connect(f"{WS}{start}", open_timeout=30) for _ in range(50)))
    ready = time.monotonic()
    logs = [[] for _ in sockets]
    await asyncio.gather(*(collect(ws, log, 30) for ws, log in zip(sockets, logs)))
    arrivals = [dict(log) for log in logs]
    live = sorted({s for a in arrivals for s, t in a.items() if ready < t < ready + 28})
    missing = sum(s not in a for s in live for a in arrivals)
    spread = max((max(a[s] for a in arrivals if s in a) - min(a[s] for a in arrivals if s in a) for s in live), default=0)
    ordered = all([s for s, _ in log] == sorted({s for s, _ in log}) for log in logs)

    last = max(arrivals[0], default=start)
    await asyncio.gather(*(ws.close() for ws in sockets))
    await asyncio.sleep(8)  # "offline"
    again = []
    async with websockets.connect(f"{WS}{last}") as ws:
        await collect(ws, again, 5)
    got = [s for s, _ in again]
    replayed = len(got) >= 3 and got == list(range(last + 1, last + 1 + len(got)))

    print(f"Balls checked: {len(live)}, missing deliveries: {missing}, in order: {ordered}")
    print(f"Largest gap between first and last client: {spread * 1000:.0f} ms")
    print(f"Reconnect replay without gaps: {replayed}")
    ok = len(live) >= 8 and not missing and ordered and spread < 1 and replayed
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

asyncio.run(main())
