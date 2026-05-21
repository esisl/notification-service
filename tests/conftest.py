import os
import pytest
from dotenv import load_dotenv

# === Загружаем .env ДО любых импортов приложения ===
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(project_root, '.env'), override=True)

@pytest.fixture(scope="function", autouse=True)
def reset_settings():
    """Сбрасывает кеш настроек перед каждым тестом."""
    from app.config import reset_settings as reset_cfg
    reset_cfg()
    yield

@pytest.fixture(scope="function")
def setup_db(reset_settings):
    """Инициализирует БД."""
    from app.db import init_db, close_db
    init_db()
    yield
    close_db()

@pytest.fixture(scope="function")
def setup_queue(setup_db):
    """Инициализирует очередь."""
    from app.publisher import init_queue, close_queue
    from app.memory_queue import MemoryQueue
    import asyncio
    
    asyncio.run(init_queue(MemoryQueue()))
    yield
    asyncio.run(close_queue())

@pytest.fixture(scope="function")
def client(setup_queue):
    """Тестовый клиент для FastAPI."""
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:
        yield c
