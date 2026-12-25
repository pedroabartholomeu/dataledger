import sqlite3
from datetime import UTC, datetime

from backend.core.database import resolve_sqlite_target
from backend.modules.training.models import (
    TrainingSessionCreate,
    TrainingSessionRecord,
    TrainingSessionUpdate,
)
from backend.modules.training.rules import compute_completion_rate, compute_next_renewal_iso


class SQLiteTrainingRepository:
    """Persistencia SQLite de sesiones de formacion (sin PII) por workspace."""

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
                CREATE TABLE IF NOT EXISTS training_sessions (
                    session_id TEXT PRIMARY KEY,
                    updated_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def _next_id(self, conn: sqlite3.Connection) -> str:
        rows = conn.execute("SELECT session_id FROM training_sessions").fetchall()
        max_num = 0
        for row in rows:
            sid = str(row["session_id"])
            if sid.startswith("TRN-") and sid[4:].isdigit():
                max_num = max(max_num, int(sid[4:]))
        return f"TRN-{max_num + 1:03d}"

    def create(
        self,
        payload: TrainingSessionCreate,
        *,
        session_id: str | None = None,
    ) -> TrainingSessionRecord:
        self.init_schema()
        conn = self._connect()
        try:
            sid = session_id or self._next_id(conn)
            next_renewal = payload.next_renewal_utc or compute_next_renewal_iso(
                payload.delivered_at_utc, payload.renewal_period_months
            )
            record = TrainingSessionRecord(
                session_id=sid,
                title=payload.title.strip(),
                target_group=payload.target_group.strip(),
                regulatory_scope=payload.regulatory_scope,
                delivered_at_utc=payload.delivered_at_utc,
                renewal_period_months=payload.renewal_period_months,
                next_renewal_utc=next_renewal,
                attendee_count=payload.attendee_count,
                target_headcount=payload.target_headcount,
                completion_rate_pct=compute_completion_rate(
                    payload.attendee_count, payload.target_headcount
                ),
                evidence_reference=payload.evidence_reference.strip(),
                notes=payload.notes.strip(),
                updated_at_utc=datetime.now(UTC),
            )
            conn.execute(
                """
                INSERT INTO training_sessions (session_id, updated_at_utc, payload_json)
                VALUES (?, ?, ?)
                """,
                (record.session_id, record.updated_at_utc.isoformat(), record.model_dump_json()),
            )
            conn.commit()
            return record
        finally:
            conn.close()

    def update(self, session_id: str, patch: TrainingSessionUpdate) -> TrainingSessionRecord | None:
        self.init_schema()
        existing = self.get_by_id(session_id)
        if existing is None:
            return None
        merged = existing.model_dump()
        for key, value in patch.model_dump(exclude_none=True).items():
            merged[key] = value.strip() if isinstance(value, str) else value
        merged["completion_rate_pct"] = compute_completion_rate(
            int(merged["attendee_count"]), int(merged["target_headcount"])
        )
        if patch.next_renewal_utc is None and (
            patch.delivered_at_utc is not None or patch.renewal_period_months is not None
        ):
            merged["next_renewal_utc"] = compute_next_renewal_iso(
                str(merged["delivered_at_utc"]), int(merged["renewal_period_months"])
            )
        merged["updated_at_utc"] = datetime.now(UTC)
        record = TrainingSessionRecord.model_validate(merged)
        conn = self._connect()
        try:
            conn.execute(
                "UPDATE training_sessions SET updated_at_utc = ?, payload_json = ? WHERE session_id = ?",
                (record.updated_at_utc.isoformat(), record.model_dump_json(), session_id),
            )
            conn.commit()
            return record
        finally:
            conn.close()

    def get_by_id(self, session_id: str) -> TrainingSessionRecord | None:
        self.init_schema()
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT payload_json FROM training_sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            return TrainingSessionRecord.model_validate_json(row["payload_json"]) if row else None
        finally:
            conn.close()

    def list_all(self) -> list[TrainingSessionRecord]:
        self.init_schema()
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT payload_json FROM training_sessions ORDER BY session_id ASC"
            ).fetchall()
            return [TrainingSessionRecord.model_validate_json(r["payload_json"]) for r in rows]
        finally:
            conn.close()
