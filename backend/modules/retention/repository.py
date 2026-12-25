import sqlite3
from datetime import UTC, datetime

from backend.core.database import resolve_sqlite_target
from backend.modules.retention.models import (
    RetentionCertificate,
    RetentionCertificateCreate,
    RetentionScheduleRecord,
)


class SQLiteRetentionRepository:
    """Persistencia SQLite del calendario de retencion y actas append-only por workspace."""

    def __init__(self, database_url: str) -> None:
        self._db_target = resolve_sqlite_target(database_url)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_target)
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS retention_schedules (
                    activity_id TEXT PRIMARY KEY,
                    updated_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS retention_certificates (
                    cert_id TEXT PRIMARY KEY,
                    activity_id TEXT NOT NULL,
                    executed_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_retention_certs_act
                ON retention_certificates(activity_id, executed_at_utc DESC)
                """
            )
            conn.commit()
        finally:
            conn.close()

    def upsert_schedule(self, record: RetentionScheduleRecord) -> None:
        self.init_schema()
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO retention_schedules (activity_id, updated_at_utc, payload_json)
                VALUES (?, ?, ?)
                ON CONFLICT(activity_id) DO UPDATE SET
                    updated_at_utc = excluded.updated_at_utc,
                    payload_json = excluded.payload_json
                """,
                (record.activity_id, record.updated_at_utc.isoformat(), record.model_dump_json()),
            )
            conn.commit()
        finally:
            conn.close()

    def get_schedule(self, activity_id: str) -> RetentionScheduleRecord | None:
        self.init_schema()
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT payload_json FROM retention_schedules WHERE activity_id = ?",
                (activity_id,),
            ).fetchone()
            return RetentionScheduleRecord.model_validate_json(row["payload_json"]) if row else None
        finally:
            conn.close()

    def list_schedules(self) -> dict[str, RetentionScheduleRecord]:
        self.init_schema()
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT activity_id, payload_json FROM retention_schedules"
            ).fetchall()
            return {
                str(r["activity_id"]): RetentionScheduleRecord.model_validate_json(
                    r["payload_json"]
                )
                for r in rows
            }
        finally:
            conn.close()

    def _next_cert_id(self, conn: sqlite3.Connection) -> str:
        rows = conn.execute("SELECT cert_id FROM retention_certificates").fetchall()
        max_num = 0
        for row in rows:
            cid = str(row["cert_id"])
            if cid.startswith("RET-CERT-") and cid[9:].isdigit():
                max_num = max(max_num, int(cid[9:]))
        return f"RET-CERT-{max_num + 1:03d}"

    def add_certificate(
        self,
        activity_id: str,
        payload: RetentionCertificateCreate,
        *,
        cert_id: str | None = None,
    ) -> RetentionCertificate:
        self.init_schema()
        conn = self._connect()
        try:
            cid = cert_id or self._next_cert_id(conn)
            cert = RetentionCertificate(
                cert_id=cid,
                activity_id=activity_id,
                executed_at_utc=datetime.now(UTC),
                **payload.model_dump(),
            )
            conn.execute(
                """
                INSERT INTO retention_certificates (
                    cert_id, activity_id, executed_at_utc, payload_json
                ) VALUES (?, ?, ?, ?)
                """,
                (cert.cert_id, activity_id, cert.executed_at_utc.isoformat(), cert.model_dump_json()),
            )
            conn.commit()
            return cert
        finally:
            conn.close()

    def list_certificates(self, activity_id: str) -> list[RetentionCertificate]:
        self.init_schema()
        conn = self._connect()
        try:
            rows = conn.execute(
                """
                SELECT payload_json FROM retention_certificates
                WHERE activity_id = ?
                ORDER BY executed_at_utc DESC, rowid DESC
                """,
                (activity_id,),
            ).fetchall()
            return [RetentionCertificate.model_validate_json(r["payload_json"]) for r in rows]
        finally:
            conn.close()

    def get_certificate_by_id(self, cert_id: str) -> RetentionCertificate | None:
        self.init_schema()
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT payload_json FROM retention_certificates WHERE cert_id = ?",
                (cert_id,),
            ).fetchone()
            return RetentionCertificate.model_validate_json(row["payload_json"]) if row else None
        finally:
            conn.close()
