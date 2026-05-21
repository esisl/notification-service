import psycopg2

env = {}
with open(".env") as f:
    for line in f:
        if "=" in line and not line.startswith("#"):
            k, v = line.strip().split("=", 1)
            env[k] = v

db_url = env.get("DATABASE_URL", "")
print(f"🔌 Connecting to DB via psycopg2 (full URI)...")

try:
    # psycopg2 2.9+ нативно понимает connection URIs
    conn = psycopg2.connect(db_url)
    conn.autocommit = True
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS notifications (
        id SERIAL PRIMARY KEY, subscriber_id INTEGER NOT NULL,
        channel VARCHAR(10) NOT NULL CHECK (channel IN ('sms', 'email')),
        payload TEXT NOT NULL, priority INTEGER DEFAULT 0 NOT NULL,
        status VARCHAR(20) DEFAULT 'queued' NOT NULL CHECK (status IN ('queued', 'sent', 'delivered', 'discarded')),
        idempotency_key VARCHAR(64) UNIQUE, attempts INTEGER DEFAULT 0 NOT NULL,
        max_attempts INTEGER DEFAULT 3 NOT NULL, created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
        updated_at TIMESTAMPTZ
    )
    """)
    print("✅ Table 'notifications' created")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS status_history (
        id SERIAL PRIMARY KEY, notification_id INTEGER NOT NULL REFERENCES notifications(id) ON DELETE CASCADE,
        status VARCHAR(20) NOT NULL CHECK (status IN ('queued', 'sent', 'delivered', 'discarded')),
        timestamp TIMESTAMPTZ DEFAULT NOW() NOT NULL, error_message TEXT
    )
    """)
    print("✅ Table 'status_history' created")

    cur.execute("CREATE INDEX IF NOT EXISTS idx_notif_subscriber ON notifications(subscriber_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_notif_status ON notifications(subscriber_id, status)")
    print("✅ Indexes created")

    cur.close()
    conn.close()
    print("🎉 Database initialized successfully")

except Exception as e:
    print(f"❌ Error: {e}")
    raise
