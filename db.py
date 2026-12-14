import sqlite3

DB_FILE = "memo.db"

def get_conn():
    return sqlite3.connect(DB_FILE)

def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                topic TEXT NOT NULL,
                description TEXT,
                remind_at INTEGER NOT NULL,
                repeat TEXT,
                every INTEGER
            )
        """)

def add_reminder(user_id, channel_id, topic, description, remind_at, repeat, every):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO reminders (user_id, channel_id, topic, description, remind_at, repeat, every) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, channel_id, topic, description, remind_at, repeat, every),
        )
        return cur.lastrowid


def list_reminders(user_id):
    with get_conn() as conn:
        return conn.execute(
            "SELECT id, topic, description, remind_at, repeat, every FROM reminders "
            "WHERE user_id = ? ORDER BY remind_at",
            (user_id,),
        ).fetchall()

def delete_reminder(reminder_id, user_id):
    with get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM reminders WHERE id = ? AND user_id = ?",
            (reminder_id, user_id), 
        )
        return cur.rowcount > 0

def get_due_reminders(now_ts):
    with get_conn() as conn:
        return conn.execute(
            "SELECT id, user_id, channel_id, topic, description, remind_at, repeat, every FROM reminders "
            "WHERE remind_at <= ? ORDER BY remind_at",
            (now_ts,)
        ).fetchall()

def remove_reminder(reminder_id):
    with get_conn() as conn:
        conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))

def update_remind_at(reminder_id, new_ts):
    with get_conn() as conn:
        conn.execute(
            "UPDATE reminders SET remind_at = ? WHERE id = ?",
            (new_ts, reminder_id),
        )