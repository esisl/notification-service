import asyncio, random
class MockGateway:
    async def send(self, ch, payload):
        await asyncio.sleep(random.uniform(0.1, 0.5))
        if random.random() < 0.15: raise ConnectionError("Timeout")
        return True
