import os
import sys

# Ensure backend root is in PYTHONPATH
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sqlite3
# pyrefly: ignore [missing-import]
import bcrypt
from datetime import datetime
from utils.settings import config, DEFAULT_SETTINGS
from utils.logger import get_logger

logger = get_logger("database")

class DirectBcryptContext:
    """
    Custom wrapper to bypass passlib and call bcrypt directly.
    Exposes the same hash() and verify() interface.
    """
    def hash(self, secret: str) -> str:
        pwd_bytes = secret.encode('utf-8')
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(pwd_bytes, salt)
        return hashed.decode('utf-8')

    def verify(self, secret: str, hash_val: str) -> bool:
        try:
            return bcrypt.checkpw(secret.encode('utf-8'), hash_val.encode('utf-8'))
        except Exception:
            return False

pwd_context = DirectBcryptContext()

# Extract DB path from DATABASE_URL (e.g. sqlite:///./database/fall_detection.db)
db_url = config.DATABASE_URL
if db_url.startswith("sqlite:///"):
    DB_PATH = db_url.replace("sqlite:///", "")
else:
    DB_PATH = "./database/fall_detection.db"

# Ensure database directory exists
db_dir = os.path.dirname(DB_PATH)
if db_dir and not os.path.exists(db_dir):
    os.makedirs(db_dir)

def get_db_connection():
    """
    Establish a connection to the SQLite database.
    Note check_same_thread=False is needed for multi-threaded access.
    """
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """
    Initialize SQLite database schema and seed default records.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Create Users Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            full_name TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    
    # 2. Create Incidents Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT DEFAULT '',
            timestamp TEXT NOT NULL,
            screenshot_path TEXT,
            video_path TEXT,
            confidence REAL NOT NULL,
            location TEXT NOT NULL,
            alert_sent INTEGER DEFAULT 0,
            resolved INTEGER DEFAULT 0,
            remarks TEXT,
            false_alarm INTEGER DEFAULT 0
        )
    """)
    
    # Check and migrate incidents table to support username column
    cursor.execute("PRAGMA table_info(incidents)")
    inc_columns = [col[1] for col in cursor.fetchall()]
    if inc_columns and "username" not in inc_columns:
        logger.info("Migrating 'incidents' table to support per-user incidents...")
        cursor.execute("ALTER TABLE incidents ADD COLUMN username TEXT DEFAULT ''")
        conn.commit()
    
    # 3. Create Settings Table
    cursor.execute("PRAGMA table_info(settings)")
    columns = [col[1] for col in cursor.fetchall()]
    if columns and "username" not in columns:
        logger.info("Migrating 'settings' table to support per-user settings...")
        cursor.execute("ALTER TABLE settings RENAME TO settings_old")
        cursor.execute("""
            CREATE TABLE settings (
                key TEXT NOT NULL,
                username TEXT DEFAULT '',
                value TEXT NOT NULL,
                PRIMARY KEY (key, username)
            )
        """)
        cursor.execute("INSERT INTO settings (key, username, value) SELECT key, '', value FROM settings_old")
        cursor.execute("DROP TABLE settings_old")
        conn.commit()
    else:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT NOT NULL,
                username TEXT DEFAULT '',
                value TEXT NOT NULL,
                PRIMARY KEY (key, username)
            )
        """)
    
    conn.commit()
    logger.info("Database tables initialized successfully.")
    
    # Seed seed data
    # 4. Seed Default Users
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        admin_hash = pwd_context.hash("admin123")
        caretaker_hash = pwd_context.hash("caretaker123")
        guest_hash = pwd_context.hash("guest123")
        
        now = datetime.now().isoformat()
        cursor.execute(
            "INSERT INTO users (username, password_hash, role, full_name, created_at) VALUES (?, ?, ?, ?, ?)",
            ("admin", admin_hash, "admin", "System Administrator", now)
        )
        cursor.execute(
            "INSERT INTO users (username, password_hash, role, full_name, created_at) VALUES (?, ?, ?, ?, ?)",
            ("caretaker", caretaker_hash, "caretaker", "Primary Caretaker", now)
        )
        cursor.execute(
            "INSERT INTO users (username, password_hash, role, full_name, created_at) VALUES (?, ?, ?, ?, ?)",
            ("guest", guest_hash, "guest", "Guest Observer", now)
        )
        # Seed default settings for each seeded user immediately
        for u in ["admin", "caretaker", "guest"]:
            for key, val in DEFAULT_SETTINGS.items():
                cursor.execute("INSERT OR IGNORE INTO settings (key, username, value) VALUES (?, ?, ?)", (key, u, val))
        conn.commit()
        logger.info("Seed users and their default settings added: admin/admin123, caretaker/caretaker123, guest/guest123")
        
    # 5. Seed Default Settings
    for key, val in DEFAULT_SETTINGS.items():
        cursor.execute("INSERT OR IGNORE INTO settings (key, username, value) VALUES (?, ?, ?)", (key, '', val))
    conn.commit()
    logger.info("Default settings seeded.")
    
    conn.close()

# Initialize DB on load
init_db()

# DB Helper Functions
def get_user_by_username(username: str):
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return user

def create_user(username: str, password_raw: str, role: str, full_name: str):
    conn = get_db_connection()
    pw_hash = pwd_context.hash(password_raw)
    now = datetime.now().isoformat()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, password_hash, role, full_name, created_at) VALUES (?, ?, ?, ?, ?)",
            (username, pw_hash, role, full_name, now)
        )
        # Seed user-specific settings immediately!
        for key, val in DEFAULT_SETTINGS.items():
            cursor.execute(
                "INSERT OR IGNORE INTO settings (key, username, value) VALUES (?, ?, ?)",
                (key, username, val)
            )
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        return user_id
    except sqlite3.IntegrityError:
        conn.close()
        return None

def get_settings(username: str = ""):
    conn = get_db_connection()
    # Fetch global settings first
    rows_global = conn.execute("SELECT key, value FROM settings WHERE username = ''").fetchall()
    settings = {row["key"]: row["value"] for row in rows_global}
    
    # If username is provided, override with user-specific settings
    if username:
        rows_user = conn.execute("SELECT key, value FROM settings WHERE username = ?", (username,)).fetchall()
        for row in rows_user:
            settings[row["key"]] = row["value"]
            
    conn.close()
    return settings

def get_setting_value(key: str, username: str = "", default=None):
    conn = get_db_connection()
    row = None
    if username:
        row = conn.execute("SELECT value FROM settings WHERE key = ? AND username = ?", (key, username)).fetchone()
    if not row:
        row = conn.execute("SELECT value FROM settings WHERE key = ? AND username = ''", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default

def update_settings(settings_dict: dict, username: str = ""):
    conn = get_db_connection()
    cursor = conn.cursor()
    for key, value in settings_dict.items():
        cursor.execute(
            "INSERT OR REPLACE INTO settings (key, username, value) VALUES (?, ?, ?)",
            (key, username or "", str(value))
        )
    conn.commit()
    conn.close()
    logger.info(f"Database settings updated for user '{username or 'global'}': {list(settings_dict.keys())}")

def add_incident(timestamp: str, screenshot_path: str, video_path: str, confidence: float, location: str, alert_sent: bool, username: str = ""):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO incidents (username, timestamp, screenshot_path, video_path, confidence, location, alert_sent, resolved, false_alarm)
        VALUES (?, ?, ?, ?, ?, ?, ?, 0, 0)
        """,
        (username or "", timestamp, screenshot_path, video_path, confidence, location, 1 if alert_sent else 0)
    )
    conn.commit()
    incident_id = cursor.lastrowid
    conn.close()
    logger.info(f"New incident recorded. ID: {incident_id} for user: {username or 'global'}")
    return incident_id

def clear_incidents_db(username: str = ""):
    conn = get_db_connection()
    cursor = conn.cursor()
    if username:
        cursor.execute("DELETE FROM incidents WHERE username = ?", (username,))
    else:
        cursor.execute("DELETE FROM incidents")
        cursor.execute("DELETE FROM sqlite_sequence WHERE name='incidents'")
    conn.commit()
    conn.close()
    logger.info(f"Incident history cleared from database for user '{username or 'all'}'.")

def get_incidents(username: str = ""):
    conn = get_db_connection()
    if username:
        rows = conn.execute("SELECT * FROM incidents WHERE username = ? ORDER BY timestamp DESC", (username,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM incidents ORDER BY timestamp DESC").fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_incident(incident_id: int):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,)).fetchone()
    conn.close()
    return dict(row) if row else None

def update_incident(incident_id: int, resolved: bool, false_alarm: bool, remarks: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE incidents
        SET resolved = ?, false_alarm = ?, remarks = ?
        WHERE id = ?
        """,
        (1 if resolved else 0, 1 if false_alarm else 0, remarks, incident_id)
    )
    conn.commit()
    rows_affected = cursor.rowcount
    conn.close()
    logger.info(f"Incident {incident_id} updated. Rows affected: {rows_affected}")
    return rows_affected > 0
