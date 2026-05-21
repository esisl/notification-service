queue = None
async def init_queue(q):
    global queue; queue = q; print(f"✅ Queue init: {type(q).__name__}")
async def close_queue():
    if queue: await queue.close()
async def publish_notification(data, priority=0):
    if not queue: raise RuntimeError("Queue not init")
    await queue.publish(data, priority)
