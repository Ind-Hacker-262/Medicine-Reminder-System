import sqlite3
import os

DB_NAME = "reminders.db"
import sys

def get_db_path():
    if getattr(sys, 'frozen', False):
        datadir = os.path.dirname(sys.executable)
    else:
        datadir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(datadir, DB_NAME)

def init_db():
    conn = sqlite3.connect(get_db_path())
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            time TEXT NOT NULL,
            status TEXT DEFAULT 'Pending'
        )
    ''')
    # Migrate DB to add days column if it doesn't exist
    try:
        c.execute('ALTER TABLE reminders ADD COLUMN days TEXT DEFAULT "Everyday"')
    except sqlite3.OperationalError:
        pass
        
    c.execute('''
        CREATE TABLE IF NOT EXISTS app_state (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    ''')
    conn.commit()
    conn.close()

def get_all_reminders():
    conn = sqlite3.connect(get_db_path())
    c = conn.cursor()
    c.execute('SELECT id, name, time, status, days FROM reminders ORDER BY time')
    rows = c.fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1], "time": r[2], "status": r[3], "days": r[4]} for r in rows]

def add_reminder(name, time, days="Everyday"):
    conn = sqlite3.connect(get_db_path())
    c = conn.cursor()
    c.execute('INSERT INTO reminders (name, time, days) VALUES (?, ?, ?)', (name, time, days))
    conn.commit()
    conn.close()

def delete_reminder(reminder_id):
    conn = sqlite3.connect(get_db_path())
    c = conn.cursor()
    c.execute('DELETE FROM reminders WHERE id = ?', (reminder_id,))
    conn.commit()
    conn.close()

def update_reminder(reminder_id, name, time, days):
    conn = sqlite3.connect(get_db_path())
    c = conn.cursor()
    c.execute('UPDATE reminders SET name = ?, time = ?, days = ? WHERE id = ?', (name, time, days, reminder_id))
    conn.commit()
    conn.close()

def update_status(reminder_id, status):
    conn = sqlite3.connect(get_db_path())
    c = conn.cursor()
    c.execute('UPDATE reminders SET status = ? WHERE id = ?', (status, reminder_id))
    conn.commit()
    conn.close()

def get_dashboard_stats():
    conn = sqlite3.connect(get_db_path())
    c = conn.cursor()
    c.execute('SELECT COUNT(*) FROM reminders')
    total = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM reminders WHERE status = "Taken"')
    taken = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM reminders WHERE status = "Missed"')
    missed = c.fetchone()[0]
    
    conn.close()
    return {"total": total, "taken": taken, "missed": missed}

def reset_daily_statuses(current_date):
    # This resets all statuses back to Pending when a new day starts
    conn = sqlite3.connect(get_db_path())
    c = conn.cursor()
    c.execute("SELECT value FROM app_state WHERE key='last_reset_date'")
    row = c.fetchone()
    if not row or row[0] != current_date:
        c.execute("UPDATE reminders SET status = 'Pending'")
        c.execute("INSERT OR REPLACE INTO app_state (key, value) VALUES ('last_reset_date', ?)", (current_date,))
        conn.commit()
        conn.close()
        return True # Indicates a reset happened
    conn.close()
    return False
