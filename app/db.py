import psycopg2
from psycopg2.extras import RealDictCursor
from urllib.parse import urlparse, urlunparse
from .config import get_settings, reset_settings

_engine = None

def init_db():
    global _engine
    reset_settings()
    settings = get_settings()
    
    # === DEBUG: Печатаем, что реально используется ===
    raw = settings.database_url
    print(f"🔍 [DB] Raw URL from config: {raw}")
    
    # Санитизируем: убираем query-параметры
    parsed = urlparse(raw)
    clean_url = urlunparse(parsed._replace(query=''))
    print(f"🔍 [DB] Clean URL for psycopg2: {clean_url}")
    # ==============================================
    
    _engine = clean_url

def close_db():
    global _engine
    _engine = None

def get_db():
    if not _engine:
        raise RuntimeError("DB not initialized")
    conn = psycopg2.connect(_engine, cursor_factory=RealDictCursor)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def execute_query(conn, query: str, params: tuple = None, fetch: bool = True):
    with conn.cursor() as cur:
        cur.execute(query, params or ())
        if fetch:
            return cur.fetchall()
        return cur.rowcount