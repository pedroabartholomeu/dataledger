from abc import ABC, abstractmethod

from backend.core.database import get_connection, resolve_sqlite_target
from backend.modules.dsar_ops.models import DSAREventRecord, DSARRequest


class DSARRepository(ABC):
    @abstractmethod
    def init_schema(self) -> None:
        pass

    @abstractmethod
    def upsert(self, request: DSARRequest) -> None:
        pass

    @abstractmethod
    def list_all(self) -> list[DSARRequest]:
        pass

    @abstractmethod
    def get_by_id(self, request_id: str) -> DSARRequest | None:
        pass

    @abstractmethod
    def delete(self, request_id: str) -> bool:
        pass

    @abstractmethod
    def add_event(self, event: DSAREventRecord) -> None:
        pass

    @abstractmethod
    def list_events(self, request_id: str) -> list[DSAREventRecord]:
        pass


class SQLiteDSARRepository(DSARRepository):
    def __init__(self, database_url: str | None = None) -> None:
        if database_url is not None:
            resolve_sqlite_target(database_url)
        self._database_url = database_url

    def init_schema(self) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS dsar_requests (
                    request_id TEXT PRIMARY KEY,
                    received_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS dsar_events (
                    event_id TEXT PRIMARY KEY,
                    request_id TEXT NOT NULL,
                    event_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY(request_id) REFERENCES dsar_requests(request_id) ON DELETE CASCADE
                )
                """
            )
            conn.commit()

    def upsert(self, request: DSARRequest) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                INSERT INTO dsar_requests (request_id, received_at, payload_json)
                VALUES (?, ?, ?)
                ON CONFLICT(request_id) DO UPDATE SET
                    received_at = excluded.received_at,
                    payload_json = excluded.payload_json
                """,
                (request.request_id, request.received_at.isoformat(), request.model_dump_json()),
            )
            conn.commit()

    def list_all(self) -> list[DSARRequest]:
        with get_connection(self._database_url) as conn:
            rows = conn.execute(
                "SELECT payload_json FROM dsar_requests ORDER BY received_at DESC, rowid DESC"
            ).fetchall()
        return [DSARRequest.model_validate_json(row["payload_json"]) for row in rows]

    def get_by_id(self, request_id: str) -> DSARRequest | None:
        with get_connection(self._database_url) as conn:
            row = conn.execute(
                "SELECT payload_json FROM dsar_requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()
        if not row:
            return None
        return DSARRequest.model_validate_json(row["payload_json"])

    def delete(self, request_id: str) -> bool:
        with get_connection(self._database_url) as conn:
            cursor = conn.execute(
                "DELETE FROM dsar_requests WHERE request_id = ?",
                (request_id,),
            )
            conn.commit()
            return cursor.rowcount > 0

    def add_event(self, event: DSAREventRecord) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                INSERT INTO dsar_events (event_id, request_id, event_at_utc, payload_json)
                VALUES (?, ?, ?, ?)
                """,
                (
                    event.event_id,
                    event.request_id,
                    event.event_at_utc.isoformat(),
                    event.model_dump_json(),
                ),
            )
            conn.commit()

    def list_events(self, request_id: str) -> list[DSAREventRecord]:
        with get_connection(self._database_url) as conn:
            rows = conn.execute(
                """
                SELECT payload_json
                FROM dsar_events
                WHERE request_id = ?
                ORDER BY event_at_utc ASC, rowid ASC
                """,
                (request_id,),
            ).fetchall()
        return [DSAREventRecord.model_validate_json(row["payload_json"]) for row in rows]
