import hashlib
import hmac
import secrets
import sqlite3
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

from fastapi import Request

from backend.core.config import settings
from backend.core.workspaces import WorkspaceManager

AUTH_DB_FILENAME = ".local_auth.db"
SESSION_COOKIE_NAME = "dataledger_session"
PBKDF2_ITERATIONS = 310_000
KEY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generate_local_key() -> str:
    """Genera una llave local legible tipo DL-XXXX-XXXX-XXXX-XXXX."""
    groups = ["".join(secrets.choice(KEY_ALPHABET) for _ in range(4)) for _ in range(4)]
    return "DL-" + "-".join(groups)


def hash_secret(secret: str, salt_hex: str | None = None, iterations: int = PBKDF2_ITERATIONS) -> tuple[str, str]:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt, iterations).hex()
    return digest, salt.hex()


def verify_secret(secret: str, expected_hash: str, salt_hex: str, iterations: int) -> bool:
    computed, _ = hash_secret(secret, salt_hex=salt_hex, iterations=iterations)
    return hmac.compare_digest(computed, expected_hash)


def extract_session_token(request: Request) -> str | None:
    auth_header = request.headers.get("authorization") or ""
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    header_token = (request.headers.get("x-dataledger-session") or "").strip()
    if header_token:
        return header_token
    cookie_token = (request.cookies.get(SESSION_COOKIE_NAME) or "").strip()
    return cookie_token or None


class LocalAuthManager:
    """Gestiona clave maestra (PBKDF2-HMAC-SHA256) y sesiones en memoria."""

    def __init__(self, base_dir: Path, default_timeout_minutes: int | None = None) -> None:
        self.base_dir = base_dir.resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.base_dir / AUTH_DB_FILENAME
        self._default_timeout_minutes = default_timeout_minutes or settings.auth_session_timeout_minutes
        self._sessions: dict[str, float] = {}
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS local_auth_config (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    password_hash TEXT NOT NULL,
                    salt_hex TEXT NOT NULL,
                    iterations INTEGER NOT NULL,
                    timeout_minutes INTEGER NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    updated_at_utc TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _get_config(self) -> sqlite3.Row | None:
        with self._connect() as conn:
            return conn.execute(
                "SELECT password_hash, salt_hex, iterations, timeout_minutes FROM local_auth_config WHERE id = 1"
            ).fetchone()

    def is_configured(self) -> bool:
        return self._get_config() is not None

    def get_timeout_minutes(self) -> int:
        row = self._get_config()
        return int(row["timeout_minutes"]) if row else self._default_timeout_minutes

    def setup(self, secret: str, timeout_minutes: int | None = None) -> str:
        if self.is_configured():
            raise ValueError("La contraseña maestra ya está configurada.")
        timeout = max(5, min(480, timeout_minutes or self._default_timeout_minutes))
        pw_hash, salt_hex = hash_secret(secret, iterations=PBKDF2_ITERATIONS)
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO local_auth_config (
                    id, password_hash, salt_hex, iterations, timeout_minutes,
                    created_at_utc, updated_at_utc
                ) VALUES (1, ?, ?, ?, ?, ?, ?)
                """,
                (pw_hash, salt_hex, PBKDF2_ITERATIONS, timeout, now, now),
            )
            conn.commit()
        return self.issue_session()

    def unlock(self, secret: str) -> str | None:
        row = self._get_config()
        if row is None:
            return None
        if not verify_secret(secret, row["password_hash"], row["salt_hex"], int(row["iterations"])):
            return None
        return self.issue_session()

    def issue_session(self) -> str:
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._sessions[token] = time.monotonic()
        return token

    def validate_session(self, token: str | None) -> bool:
        if not token:
            return False
        timeout_seconds = self.get_timeout_minutes() * 60.0
        now = time.monotonic()
        with self._lock:
            last_seen = self._sessions.get(token)
            if last_seen is None:
                return False
            if (now - last_seen) > timeout_seconds:
                self._sessions.pop(token, None)
                return False
            self._sessions[token] = now
            return True

    def revoke_session(self, token: str | None) -> None:
        if not token:
            return
        with self._lock:
            self._sessions.pop(token, None)

    def revoke_all(self) -> None:
        with self._lock:
            self._sessions.clear()


_MANAGERS_CACHE: dict[Path, LocalAuthManager] = {}
_CACHE_LOCK = threading.Lock()


def get_local_auth_manager(manager: WorkspaceManager | None = None) -> LocalAuthManager:
    base_dir = (manager.base_dir if manager is not None else Path(settings.workspaces_dir)).resolve()
    with _CACHE_LOCK:
        cached = _MANAGERS_CACHE.get(base_dir)
        if cached is None:
            cached = LocalAuthManager(base_dir=base_dir)
            _MANAGERS_CACHE[base_dir] = cached
        return cached


def clear_auth_manager_cache() -> None:
    with _CACHE_LOCK:
        _MANAGERS_CACHE.clear()
