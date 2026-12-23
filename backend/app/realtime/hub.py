import asyncio

class Hub:
    def __init__(self):
        self.rooms: dict[str, set[asyncio.Queue]] = {}

    def join(self, match_id):
        queue = asyncio.Queue(maxsize=200)
        self.rooms.setdefault(match_id, set()).add(queue)
        return queue

    def leave(self, match_id, queue):
        self.rooms.get(match_id, set()).discard(queue)

    def publish(self, match_id, message):
        for queue in list(self.rooms.get(match_id, ())):
            if queue.full():  # too slow: disconnect, so it reconnects and replays
                self.leave(match_id, queue)
                queue.get_nowait()
                queue.put_nowait(None)
            else:
                queue.put_nowait(message)

hub = Hub()
