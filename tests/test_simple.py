from fastapi.testclient import TestClient
from app.main import app

def test_health_no_fixture():
    """Тест БЕЗ фикстур — проверяет, что приложение вообще запускается."""
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        print("✅ test_health_no_fixture PASSED")

def test_health_with_fixture(client):
    """Тест С фикстурой — проверяет, что БД и очередь инициализированы."""
    r = client.get("/health")
    assert r.status_code == 200
    print("✅ test_health_with_fixture PASSED")
