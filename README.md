Не всё удалось довести до идеала из-за ограничений окружения. VDS-сервер

Используется MemoryQueue (in-memory). Но: абстракция QueueBase готова — замена на RabbitMQQueue требует только реализации класса с aio-pika.
Для продакшена нужен RabbitMQQueue:
class RabbitMQQueue(QueueBase):
    async def publish(self, payload, priority): ...
    async def consume(self, handler): ...
    async def close(self): ...

Затем в main.py заменяем await init_queue(MemoryQueue()) на await init_queue(RabbitMQQueue(url))

Идемпотентность через Redis (SETNX) + уникальный idempotency_key в БД, но нужны гарантии на уровне брокера

Dockerfile есть в проекте, но финальная рабочая версия запускается (venv + uvicorn), причина - проблемы с сетью/правами в Docker на хостинге

Проблем с образом RabbitMQ, потому, нативный запуск + один контейнер PostgreSQL.

## Запуск
# 1. Запуск БД
docker run -d --name notif-db -e POSTGRES_USER=notif_user -e POSTGRES_PASSWORD=notifpass123 -e POSTGRES_DB=notification_svc -p 127.0.0.1:5432:5432 postgres:15-alpine

# 2. Инициализация
python init_db.py

# 3. Запуск приложения
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8001

# 4. Тесты
pytest tests/test_api.py -v

P.S. 9/10 времени ушло на настройку окружения ;(
