import os
from functools import lru_cache
from dotenv import load_dotenv

# Загружаем .env из папки проекта ПРЯМО СЕЙЧАС
# Это гарантирует, что мы читаем локальный файл, а не глобальные переменные
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env'))

class Settings:
    """Простой класс настроек, читающий значения напрямую из os.environ."""
    @property
    def database_url(self) -> str:
        return os.getenv("DATABASE_URL", "postgresql://notif_user:notifpass123@127.0.0.1:5432/notification_svc")
    
    @property
    def redis_url(self) -> str:
        return os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
    
    @property
    def app_env(self) -> str:
        return os.getenv("APP_ENV", "production")
    
    @property
    def idempotency_ttl(self) -> int:
        return int(os.getenv("IDEMPOTENCY_TTL", "3600"))

@lru_cache()
def get_settings() -> Settings:
    return Settings()

def reset_settings():
    get_settings.cache_clear()