from abc import ABC, abstractmethod
from typing import Any, Awaitable, Callable

class QueueBase(ABC):
    @abstractmethod
    async def publish(self, payload: dict, priority: int = 0) -> None: pass
    @abstractmethod
    async def consume(self, handler: Callable[[dict], Awaitable[None]]) -> None: pass
    @abstractmethod
    async def close(self) -> None: pass
