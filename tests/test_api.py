"""
Интеграционные тесты для Notification Service.
Запуск: pytest tests/test_api.py -v -s
"""
from fastapi.testclient import TestClient
from app.main import app

def test_health(client):
    """Тест эндпоинта health."""
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}

def test_bulk_create(client):
    """Тест создания уведомлений."""
    payload = {"notifications": [{
        "subscriber_id": 999, "channel": "sms",
        "payload": "Test message", "priority": 1
    }]}
    r = client.post("/api/v1/notifications/bulk", json=payload)
    
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert data[0]["status"] == "queued"
    assert data[0]["message"] == "Accepted"
    assert "id" in data[0]
    print(f"✅ Created notification id={data[0]['id']}")

def test_idempotency(client):
    """Тест идемпотентности по ключу."""
    payload = {"notifications": [{
        "subscriber_id": 777, "channel": "email",
        "payload": "Idempotent test", "priority": 0
    }]}
    headers = {"X-Idempotency-Key": "test-idem-key-123"}
    
    # Первый запрос
    r1 = client.post("/api/v1/notifications/bulk", json=payload, headers=headers)
    assert r1.status_code == 200
    id1 = r1.json()[0]["id"]
    
    # Повторный запрос с тем же ключом
    r2 = client.post("/api/v1/notifications/bulk", json=payload, headers=headers)
    assert r2.status_code == 200
    data2 = r2.json()
    
    # Должен вернуть кэш
    assert data2[0]["message"] == "Duplicate (cached)"
    assert data2[0]["id"] == id1
    print(f"✅ Idempotency works: duplicate request returned cached id={id1}")

def test_history(client):
    """Тест получения истории уведомлений."""
    # Сначала создадим уведомление
    create_payload = {
        "notifications": [{
            "subscriber_id": 888, "channel": "sms",
            "payload": "History test", "priority": 0
        }]
    }
    r_create = client.post("/api/v1/notifications/bulk", json=create_payload)
    assert r_create.status_code == 200
    
    # Получаем историю
    r = client.get("/api/v1/subscribers/888/history")
    assert r.status_code == 200
    data = r.json()
    
    assert data["subscriber_id"] == 888
    assert "items" in data
    assert len(data["items"]) >= 1
    assert data["items"][0]["channel"] == "sms"
    print(f"✅ History works: found {len(data['items'])} item(s)")
