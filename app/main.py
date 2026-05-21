from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from pydantic import BaseModel, Field
from typing import List, Optional
import asyncio, hashlib, redis, json

from app.config import get_settings
from app.db import init_db, close_db, get_db, execute_query
from app.publisher import init_queue, close_queue, publish_notification
from app.memory_queue import MemoryQueue
from app.worker import start_worker

# Pydantic-модели
class NotificationRequest(BaseModel):
    subscriber_id: int
    channel: str
    payload: str
    priority: int = Field(default=0, ge=0, le=1)
    idempotency_key: Optional[str] = None

class BulkRequest(BaseModel):
    notifications: List[NotificationRequest]

class NotificationResponse(BaseModel):
    id: int
    status: str
    message: str

# Глобальные
redis_client: redis.Redis | None = None

@asynccontextmanager
async def lifespan(app):
    global redis_client
    print("🚀 Starting...")
    init_db()
    settings = get_settings()
    redis_client = redis.from_url(settings.redis_url, decode_responses=True)
    await init_queue(MemoryQueue())
    asyncio.create_task(start_worker())
    print("✅ Ready")
    yield
    print("🛑 Stopping...")
    if redis_client: redis_client.close()
    await close_queue()
    close_db()

app = FastAPI(title="Notification Service", lifespan=lifespan)

def check_idempotency(key: str) -> bool:
    if not redis_client or not key:
        return False
    return not redis_client.set(key, "1", nx=True, ex=get_settings().idempotency_ttl)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/")
def root():
    return {"msg": "Notification Service is running", "docs": "/docs"}

@app.post("/api/v1/notifications/bulk", response_model=List[NotificationResponse])
async def bulk_notifications(
    request: BulkRequest,
    db = Depends(get_db),
    x_idempotency_key: Optional[str] = Header(None)
):
    results = []
    for req in request.notifications:
        idem_key = x_idempotency_key or f"notif:{req.subscriber_id}:{req.channel}:{hashlib.sha256(req.payload.encode()).hexdigest()[:16]}"
        
        if check_idempotency(idem_key):
            rows = execute_query(db, "SELECT id, status FROM notifications WHERE idempotency_key = %s", (idem_key,))
            if rows:
                results.append(NotificationResponse(id=rows[0]["id"], status=rows[0]["status"], message="Duplicate (cached)"))
                continue
        
        query = """
        INSERT INTO notifications (subscriber_id, channel, payload, priority, idempotency_key, status)
        VALUES (%s, %s, %s, %s, %s, 'queued')
        RETURNING id
        """
        rows = execute_query(db, query, (req.subscriber_id, req.channel, req.payload, req.priority, idem_key))
        notif_id = rows[0]["id"]
        
        await publish_notification({"id": notif_id, "channel": req.channel, "payload": req.payload}, priority=req.priority)
        results.append(NotificationResponse(id=notif_id, status="queued", message="Accepted"))
    
    return results

@app.get("/api/v1/subscribers/{subscriber_id}/history")
def get_history(subscriber_id: int, db = Depends(get_db), limit: int = 50, offset: int = 0):
    query = """
    SELECT id, channel, status, priority, created_at, attempts
    FROM notifications
    WHERE subscriber_id = %s
    ORDER BY created_at DESC
    LIMIT %s OFFSET %s
    """
    rows = execute_query(db, query, (subscriber_id, limit, offset))
    
    items = []
    for r in rows:
        item = dict(r)
        if item.get("created_at"):
            item["created_at"] = item["created_at"].isoformat()
        items.append(item)
    
    return {"subscriber_id": subscriber_id, "total": len(items), "items": items}