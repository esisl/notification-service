import asyncio, heapq
from .queue_base import QueueBase

class PriorityMessage:
    def __init__(self, priority, seq, payload):
        self.priority, self.seq, self.payload = priority, seq, payload
    def __lt__(self, other): return (-self.priority, self.seq) < (-other.priority, other.seq)

class MemoryQueue(QueueBase):
    def __init__(self):
        self._queue, self._lock, self._seq, self._running = [], asyncio.Lock(), 0, False

    async def publish(self, payload, priority=0):
        async with self._lock:
            heapq.heappush(self._queue, PriorityMessage(priority, self._seq, payload))
            self._seq += 1
        print(f"📤 [MEM] Published (p={priority}): {payload.get('id')}")

    async def consume(self, handler):
        self._running = True
        print("👂 [MEM] Worker started")
        while self._running:
            msg = None
            async with self._lock:
                if self._queue: msg = heapq.heappop(self._queue)
            if msg:
                try: await handler(msg.payload)
                except Exception as e: print(f"⚠️ [MEM] Error: {e}")
            else: await asyncio.sleep(0.1)

    async def close(self):
        self._running = False
