import asyncio, random
from app.db import get_db, execute_query
from app.mock_gateway import MockGateway
from app.publisher import publish_notification

gateway = MockGateway()

async def start_worker():
    from app.publisher import queue
    if not queue: raise RuntimeError("Queue not init")
    await queue.consume(process_message)

async def process_message(data):
    nid = data.get("id")
    print(f"🔄 Processing {nid}...")
    
    # Правильное использование генератора: вручную получаем соединение
    db_gen = get_db()
    conn = next(db_gen)  # Запускаем генератор до yield, получаем conn
    try:
        # Загружаем уведомление
        rows = execute_query(conn, "SELECT * FROM notifications WHERE id = %s", (nid,))
        if not rows:
            print(f"❌ Not found: {nid}")
            return
        notif = rows[0]
        
        # Обновляем статус на SENT
        execute_query(conn, "UPDATE notifications SET status = 'sent' WHERE id = %s", (nid,), fetch=False)
        
        try:
            await gateway.send(notif["channel"], notif["payload"])
            # Успех
            execute_query(conn, "UPDATE notifications SET status = 'delivered' WHERE id = %s", (nid,), fetch=False)
            print(f"✅ {nid} Delivered")
        except ConnectionError:
            # Retry
            execute_query(conn, "UPDATE notifications SET attempts = attempts + 1 WHERE id = %s", (nid,), fetch=False)
            rows = execute_query(conn, "SELECT attempts, max_attempts FROM notifications WHERE id = %s", (nid,))
            if rows and rows[0]["attempts"] >= rows[0]["max_attempts"]:
                execute_query(conn, "UPDATE notifications SET status = 'discarded' WHERE id = %s", (nid,), fetch=False)
                print(f"🚫 {nid} Discarded (max retries)")
            else:
                # Re-queue
                await publish_notification(data, priority=notif["priority"])
                raise  # Пробрасываем, чтобы очередь не сделала ack
        except ValueError:
            # Постоянная ошибка
            execute_query(conn, "UPDATE notifications SET status = 'discarded' WHERE id = %s", (nid,), fetch=False)
            print(f"🚫 {nid} Discarded (bad data)")
        
        # История
        status = execute_query(conn, "SELECT status FROM notifications WHERE id = %s", (nid,))[0]["status"]
        execute_query(conn, "INSERT INTO status_history (notification_id, status) VALUES (%s, %s)", (nid, status), fetch=False)
        
    except Exception as e:
        print(f"⚠️ Error in process_message: {e}")
        raise  # Для retry в очереди
    finally:
        # Завершаем генератор (выполняем код после yield: commit/close)
        try:
            next(db_gen)
        except StopIteration:
            pass  # Нормальное завершение генератора