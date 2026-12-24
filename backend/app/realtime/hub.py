import asyncio
import json
import logging
from pydantic_settings import BaseSettings, SettingsConfigDict

class ScaleSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    redis_url: str = ""  # set on every instance to share messages
    run_simulator: bool = True  # true on exactly ONE instance

scale = ScaleSettings()

class Hub:
    def __init__(self):
        self.rooms: dict[str, set[asyncio.Queue]] = {}
        self.outbox: asyncio.Queue | None = None

    def join(self, match_id):
        queue = asyncio.Queue(maxsize=200)
        self.rooms.setdefault(match_id, set()).add(queue)
        return queue

    def leave(self, match_id, queue):
        self.rooms.get(match_id, set()).discard(queue)

    def publish(self, match_id, message):
        if self.outbox:
            self.outbox.put_nowait((match_id, message))  # one sender keeps the order
        else:
            self.deliver(match_id, message)

    def deliver(self, match_id, message):
        for queue in list(self.rooms.get(match_id, ())):
            if queue.full():  # too slow: disconnect, so it reconnects and replays
                self.leave(match_id, queue)
                queue.get_nowait()
                queue.put_nowait(None)
            else:
                queue.put_nowait(message)

    async def listen(self):
        if not scale.redis_url:
            return
        from redis.asyncio import from_url
        redis, self.outbox = from_url(scale.redis_url), asyncio.Queue()

        async def send():
            while True:
                item = await self.outbox.get()
                try:
                    await redis.publish("krikbuzz", json.dumps(item))
                except Exception:
                    logging.exception("Redis publish failed")

        async def receive():
            while True:
                try:
                    async with redis.pubsub() as sub:
                        await sub.subscribe("krikbuzz")
                        async for event in sub.listen():
                            if event["type"] == "message":
                                self.deliver(*json.loads(event["data"]))
                except Exception:
                    logging.exception("Redis subscription lost; retrying")
                    await asyncio.sleep(1)

        await asyncio.gather(send(), receive())

hub = Hub()
