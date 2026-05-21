import os, sys
import psycopg2
import redis

os.chdir(os.path.dirname(os.path.abspath(__file__)))

env = {}
with open(".env") as f:
    for line in f:
        if "=" in line and not line.startswith("#"):
            k, v = line.strip().split("=", 1)
            env[k] = v

db_url = env.get("DATABASE_URL", "")
redis_url = env.get("REDIS_URL", "")

print(f"🔍 DATABASE_URL: {db_url}")
print(f"🔍 REDIS_URL: {redis_url}")
print("-" * 40)

try:
    conn = psycopg2.connect(db_url)
    conn.close()
    print("✅ PostgreSQL: OK")
except Exception as e:
    print(f"❌ PostgreSQL: {e}")

try:
    r = redis.from_url(redis_url)
    r.ping()
    print("✅ Redis: OK")
except Exception as e:
    print(f"❌ Redis: {e}")
