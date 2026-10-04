import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "x_agent.db")

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS x_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action_type TEXT, -- 'post', 'reply', 'like'
                target_user TEXT DEFAULT '',
                target_tweet_url TEXT DEFAULT '',
                content TEXT,
                status TEXT DEFAULT 'success',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS target_keywords (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT UNIQUE,
                is_active INTEGER DEFAULT 1
            )
        """)
        conn.commit()

def log_activity(action_type: str, content: str, target_user: str = "", target_url: str = ""):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO x_history (action_type, target_user, target_tweet_url, content)
            VALUES (?, ?, ?, ?)
        """, (action_type, target_user, target_url, content))
        conn.commit()

def get_all_logs(limit: int = 100):
    with get_connection() as conn:
        conn.row_factory = lambda c, r: dict(zip([col[0] for col in c.description], r))
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM x_history ORDER BY id DESC LIMIT ?", (limit,))
        return cursor.fetchall()

if __name__ == "__main__":
    init_db()
    print("[INIT] Database x_agent.db initialized.")
