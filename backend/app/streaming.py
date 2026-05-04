import asyncio
from collections import defaultdict

from app.schemas import ProcessedFrame


class StreamHub:
    def __init__(self, queue_size: int) -> None:
        self.queue_size = queue_size
        self._subscribers: dict[str, set[asyncio.Queue[ProcessedFrame]]] = defaultdict(set)
        self._latest: dict[str, ProcessedFrame] = {}
        self._lock = asyncio.Lock()

    async def publish(self, stream_id: str, frame: ProcessedFrame) -> None:
        async with self._lock:
            self._latest[stream_id] = frame
            subscribers = list(self._subscribers[stream_id])

        for queue in subscribers:
            if queue.full():
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            await queue.put(frame)

    async def subscribe(self, stream_id: str) -> asyncio.Queue[ProcessedFrame]:
        queue: asyncio.Queue[ProcessedFrame] = asyncio.Queue(maxsize=self.queue_size)
        async with self._lock:
            self._subscribers[stream_id].add(queue)
            latest = self._latest.get(stream_id)
        if latest:
            await queue.put(latest)
        return queue

    async def unsubscribe(self, stream_id: str, queue: asyncio.Queue[ProcessedFrame]) -> None:
        async with self._lock:
            self._subscribers[stream_id].discard(queue)
            if not self._subscribers[stream_id]:
                self._subscribers.pop(stream_id, None)
