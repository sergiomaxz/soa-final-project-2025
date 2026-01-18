import sqlite3

DB_FILE = "rides.db"

def get_conn():
    return sqlite3.connect(DB_FILE, check_same_thread=False)

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS rides (
            id TEXT PRIMARY KEY,
            user_id INTEGER,
            km REAL,
            status TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS outbox (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT,
            payload TEXT,
            published INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

def create_ride(ride_id: str, user_id: int, km: float):
    conn = get_conn()
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO rides VALUES (?, ?, ?, ?)", (ride_id, user_id, km, "IN_PROGRESS"))
    conn.commit()
    conn.close()

def finish_ride_transaction(ride_id: str, payload_json: str) -> bool:
    conn = get_conn()
    c = conn.cursor()
    try:
        c.execute("UPDATE rides SET status = ? WHERE id = ?", ("PENDING_ANALYSIS", ride_id))
        c.execute("INSERT INTO outbox (event_type, payload) VALUES (?, ?)", ("ride.finished", payload_json))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        return False
    finally:
        conn.close()

def compensate_ride(ride_id: str, reason: str):
    conn = get_conn()
    c = conn.cursor()
    c.execute("UPDATE rides SET status = ? WHERE id = ?", (f"FAILED: {reason}", ride_id))
    conn.commit()
    conn.close()
