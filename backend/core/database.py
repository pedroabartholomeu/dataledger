import sqlite3
from pathlib import Path

from backend.core.config import settings


def resolve_sqlite_target(database_url: str | None = None) -> str:
    """Valida que la URL sea estrictamente SQLite local y devuelve la ruta o ':memory:'."""
    raw = (database_url or settings.database_url).strip()
    if not raw.startswith("sqlite:///"):
        raise ValueError("Solo se admite persistencia SQLite local (prefijo sqlite:///)")
    target = raw.removeprefix("sqlite:///")
    if target == ":memory:":
        return ":memory:"
    if not target:
        raise ValueError("Ruta SQLite vacía")
    return str(Path(target))


def get_sqlite_path(database_url: str | None = None) -> Path:
    return Path(resolve_sqlite_target(database_url))


def get_connection(database_url: str | None = None) -> sqlite3.Connection:
    target = resolve_sqlite_target(database_url)
    if target != ":memory:":
        Path(target).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
