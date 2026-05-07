import sqlite3
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

DB_PATH = "ip_manager.db"

IST = timezone(timedelta(hours=5, minutes=30))

def now_ist_str():
    return datetime.now(IST).strftime("%d %b %Y, %I:%M %p IST")

class Database:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self._create_tables()

    def _create_tables(self):
        c = self.conn.cursor()
        c.executescript("""
            CREATE TABLE IF NOT EXISTS whitelist (
                ip TEXT PRIMARY KEY,
                added_by INTEGER,
                added_at TEXT
            );

            CREATE TABLE IF NOT EXISTS bans (
                ip TEXT PRIMARY KEY,
                reason TEXT,
                expires_at TEXT,
                banned_at TEXT,
                banned_by INTEGER
            );

            CREATE TABLE IF NOT EXISTS keys (
                key TEXT PRIMARY KEY,
                days INTEGER,
                status TEXT DEFAULT 'active',
                created_at TEXT,
                created_by INTEGER,
                used_by TEXT
            );

            CREATE TABLE IF NOT EXISTS authorized_users (
                chat_id INTEGER PRIMARY KEY,
                added_at TEXT
            );
        """)
        self.conn.commit()

    # ── Whitelist ──────────────────────────────────────────────────────────────
    def add_whitelist(self, ip: str, added_by: int):
        c = self.conn.cursor()
        c.execute(
            "INSERT OR REPLACE INTO whitelist (ip, added_by, added_at) VALUES (?, ?, ?)",
            (ip, added_by, now_ist_str())
        )
        self.conn.commit()

    def remove_whitelist(self, ip: str):
        self.conn.execute("DELETE FROM whitelist WHERE ip = ?", (ip,))
        self.conn.commit()

    def is_whitelisted(self, ip: str) -> bool:
        c = self.conn.cursor()
        c.execute("SELECT 1 FROM whitelist WHERE ip = ?", (ip,))
        return c.fetchone() is not None

    def get_whitelist(self) -> List[Tuple]:
        c = self.conn.cursor()
        c.execute("SELECT ip, added_by, added_at FROM whitelist ORDER BY added_at DESC")
        return c.fetchall()

    # ── Bans ───────────────────────────────────────────────────────────────────
    def add_ban(self, ip: str, banned_by: int, hours: Optional[int], reason: str):
        expires_at = None
        if hours:
            exp = datetime.now(IST) + timedelta(hours=hours)
            expires_at = exp.strftime("%d %b %Y, %I:%M %p IST")
        c = self.conn.cursor()
        c.execute(
            "INSERT OR REPLACE INTO bans (ip, reason, expires_at, banned_at, banned_by) VALUES (?, ?, ?, ?, ?)",
            (ip, reason, expires_at, now_ist_str(), banned_by)
        )
        self.conn.commit()

    def remove_ban(self, ip: str):
        self.conn.execute("DELETE FROM bans WHERE ip = ?", (ip,))
        self.conn.commit()

    def is_banned(self, ip: str) -> bool:
        c = self.conn.cursor()
        c.execute("SELECT expires_at FROM bans WHERE ip = ?", (ip,))
        row = c.fetchone()
        return row is not None

    def get_bans(self) -> List[Tuple]:
        c = self.conn.cursor()
        c.execute("SELECT ip, reason, expires_at, banned_at FROM bans ORDER BY banned_at DESC")
        return c.fetchall()

    # ── Keys ───────────────────────────────────────────────────────────────────
    def add_key(self, key: str, days: Optional[int], created_by: int):
        c = self.conn.cursor()
        c.execute(
            "INSERT OR REPLACE INTO keys (key, days, status, created_at, created_by, used_by) VALUES (?, ?, 'active', ?, ?, NULL)",
            (key, days, now_ist_str(), created_by)
        )
        self.conn.commit()

    def key_exists(self, key: str) -> bool:
        c = self.conn.cursor()
        c.execute("SELECT 1 FROM keys WHERE key = ?", (key,))
        return c.fetchone() is not None

    def get_keys(self) -> List[Tuple]:
        c = self.conn.cursor()
        c.execute("SELECT key, days, status, created_at, used_by FROM keys ORDER BY created_at DESC")
        return c.fetchall()

    def get_key_info(self, key: str) -> Optional[Tuple]:
        c = self.conn.cursor()
        c.execute("SELECT key, days, status, created_at, used_by FROM keys WHERE key = ?", (key,))
        return c.fetchone()

    def delete_key(self, key: str):
        self.conn.execute("DELETE FROM keys WHERE key = ?", (key,))
        self.conn.commit()

    def use_key(self, key: str, used_by: str):
        self.conn.execute(
            "UPDATE keys SET status='used', used_by=? WHERE key=?",
            (used_by, key)
        )
        self.conn.commit()

    # ── Authorized Users ───────────────────────────────────────────────────────
    def add_authorized_user(self, chat_id: int):
        self.conn.execute(
            "INSERT OR IGNORE INTO authorized_users (chat_id, added_at) VALUES (?, ?)",
            (chat_id, now_ist_str())
        )
        self.conn.commit()

    def remove_authorized_user(self, chat_id: int):
        self.conn.execute("DELETE FROM authorized_users WHERE chat_id = ?", (chat_id,))
        self.conn.commit()

    def get_authorized_users(self) -> List[int]:
        c = self.conn.cursor()
        c.execute("SELECT chat_id FROM authorized_users")
        return [row[0] for row in c.fetchall()]
