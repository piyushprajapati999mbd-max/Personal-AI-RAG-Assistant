"""Local SQLite authentication manager using Email (Gmail) and Mobile Number."""

import hashlib
import hmac
import re
import secrets
import sqlite3
from pathlib import Path
from typing import Dict, Optional, Tuple

from config.settings import settings

DB_PATH: Path = settings.upload_dir.parent / "users.db"


class AuthManager:
    """Handles user registration and login using Email and 10-digit Mobile Number."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self.db_path))

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            # Auto-upgrade if old username-based table exists
            cols = [
                row[1]
                for row in conn.execute("PRAGMA table_info(users)").fetchall()
            ]
            if cols and ("email" not in cols or "phone" not in cols):
                conn.execute("DROP TABLE users")

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    phone TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    @staticmethod
    def _normalize_phone(phone: str) -> str:
        """Keep only digits and strip leading +91 / 0 if entered."""
        digits = re.sub(r"\D", "", phone.strip())
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]
        elif len(digits) == 11 and digits.startswith("0"):
            digits = digits[1:]
        return digits

    @staticmethod
    def _hash_password(password: str, salt_hex: Optional[str] = None) -> str:
        salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
        return f"{salt.hex()}:{dk.hex()}"

    @classmethod
    def _verify_password(cls, password: str, stored_hash: str) -> bool:
        try:
            salt_hex, _ = stored_hash.split(":", 1)
            candidate = cls._hash_password(password, salt_hex=salt_hex)
            return hmac.compare_digest(candidate, stored_hash)
        except ValueError:
            return False

    def register_user(
        self, full_name: str, email: str, phone: str, password: str
    ) -> Tuple[bool, str]:
        """Register a new user with Full Name, Email, Mobile Number, and Password."""
        full_name = full_name.strip()
        email = email.strip().lower()
        clean_phone = self._normalize_phone(phone)

        if len(full_name) < 2:
            return False, "Please enter your full name."
        if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w{2,}$", email):
            return False, "Please enter a valid Gmail / email address (e.g. name@gmail.com)."
        if not re.match(r"^[6-9]\d{9}$", clean_phone):
            return False, "Please enter a valid 10-digit mobile number."
        if len(password) < 6:
            return False, "Password must be at least 6 characters long."

        pw_hash = self._hash_password(password)
        try:
            with self._get_connection() as conn:
                conn.execute(
                    "INSERT INTO users (full_name, email, phone, password_hash) VALUES (?, ?, ?, ?)",
                    (full_name, email, clean_phone, pw_hash),
                )
                conn.commit()
            return True, "Account created successfully! Ab Login tab se sign in karein."
        except sqlite3.IntegrityError as exc:
            err = str(exc).lower()
            if "email" in err:
                return False, "This email is already registered. Please log in."
            if "phone" in err:
                return False, "This mobile number is already registered. Please log in."
            return False, "Account already exists. Please log in."

    def authenticate_user(
        self, identifier: str, password: str
    ) -> Optional[Dict[str, str]]:
        """Authenticate using either Email OR 10-digit Mobile Number."""
        raw = identifier.strip()
        if not raw:
            return None

        email_lookup = raw.lower()
        phone_lookup = self._normalize_phone(raw)

        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT full_name, email, phone, password_hash
                FROM users
                WHERE email = ? OR phone = ?
                """,
                (email_lookup, phone_lookup),
            ).fetchone()

        if not row:
            return None

        full_name, db_email, db_phone, stored_hash = row
        if self._verify_password(password, stored_hash):
            return {
                "full_name": full_name,
                "email": db_email,
                "phone": db_phone,
            }
        return None