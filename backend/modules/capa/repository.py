import sqlite3
from datetime import UTC, datetime
from typing import Any

from backend.core.database import resolve_sqlite_target
from backend.modules.capa.models import CAPAAction, CAPAActionCreate, CAPAActionUpdate


class SQLiteCAPARepository:
    """Persistencia SQLite de acciones correctivas y preventivas (CAPA) por workspace."""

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
                CREATE TABLE IF NOT EXISTS capa_actions (
                    capa_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    source_module TEXT NOT NULL,
                    source_entity_id TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    status TEXT NOT NULL,
                    owner_role TEXT NOT NULL,
                    due_date_utc TEXT,
                    evidence_note TEXT NOT NULL DEFAULT '',
                    created_at_utc TEXT NOT NULL,
                    updated_at_utc TEXT NOT NULL,
                    closed_at_utc TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_capa_source
                ON capa_actions(source_module, source_entity_id, status)
                """
            )
            conn.commit()
        finally:
            conn.close()

    def _row_to_action(self, row: sqlite3.Row) -> CAPAAction:
        return CAPAAction(
            capa_id=str(row["capa_id"]),
            title=str(row["title"]),
            description=str(row["description"] or ""),
            source_module=row["source_module"],
            source_entity_id=str(row["source_entity_id"]),
            severity=row["severity"],
            status=row["status"],
            owner_role=str(row["owner_role"]),
            due_date_utc=row["due_date_utc"],
            evidence_note=str(row["evidence_note"] or ""),
            created_at_utc=str(row["created_at_utc"]),
            updated_at_utc=str(row["updated_at_utc"]),
            closed_at_utc=row["closed_at_utc"],
        )

    def _next_id(self, conn: sqlite3.Connection) -> str:
        rows = conn.execute("SELECT capa_id FROM capa_actions").fetchall()
        max_num = 0
        for row in rows:
            cid = str(row["capa_id"])
            if cid.startswith("CAPA-"):
                suffix = cid[5:]
                if suffix.isdigit():
                    max_num = max(max_num, int(suffix))
        return f"CAPA-{max_num + 1:03d}"

    def list_actions(
        self,
        *,
        status: str | None = None,
        severity: str | None = None,
        source_module: str | None = None,
        query: str | None = None,
    ) -> list[CAPAAction]:
        self.init_schema()
        conditions: list[str] = []
        params: list[Any] = []
        if status:
            conditions.append("status = ?")
            params.append(status)
        if severity:
            conditions.append("severity = ?")
            params.append(severity)
        if source_module:
            conditions.append("source_module = ?")
            params.append(source_module)
        if query:
            like = f"%{query.strip()}%"
            conditions.append(
                "(capa_id LIKE ? OR title LIKE ? OR source_entity_id LIKE ? OR owner_role LIKE ?)"
            )
            params.extend([like, like, like, like])
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        conn = self._connect()
        try:
            rows = conn.execute(
                f"""
                SELECT * FROM capa_actions
                {where}
                ORDER BY
                    CASE status
                        WHEN 'open' THEN 0
                        WHEN 'in_progress' THEN 1
                        ELSE 2
                    END,
                    CASE severity
                        WHEN 'critical' THEN 0
                        WHEN 'high' THEN 1
                        WHEN 'medium' THEN 2
                        ELSE 3
                    END,
                    capa_id ASC
                """,
                params,
            ).fetchall()
            return [self._row_to_action(row) for row in rows]
        finally:
            conn.close()

    def get_by_id(self, capa_id: str) -> CAPAAction | None:
        self.init_schema()
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM capa_actions WHERE capa_id = ?",
                (capa_id,),
            ).fetchone()
            return self._row_to_action(row) if row else None
        finally:
            conn.close()

    def create(self, payload: CAPAActionCreate, *, capa_id: str | None = None) -> CAPAAction:
        self.init_schema()
        now = datetime.now(UTC).isoformat()
        conn = self._connect()
        try:
            cid = capa_id or self._next_id(conn)
            conn.execute(
                """
                INSERT INTO capa_actions (
                    capa_id, title, description, source_module, source_entity_id,
                    severity, status, owner_role, due_date_utc, evidence_note,
                    created_at_utc, updated_at_utc, closed_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, 'open', ?, ?, ?, ?, ?, NULL)
                """,
                (
                    cid,
                    payload.title.strip(),
                    payload.description.strip(),
                    payload.source_module,
                    payload.source_entity_id.strip(),
                    payload.severity,
                    payload.owner_role.strip(),
                    payload.due_date_utc,
                    payload.evidence_note.strip(),
                    now,
                    now,
                ),
            )
            conn.commit()
            created = conn.execute(
                "SELECT * FROM capa_actions WHERE capa_id = ?",
                (cid,),
            ).fetchone()
            return self._row_to_action(created)
        finally:
            conn.close()

    def update(self, capa_id: str, patch: CAPAActionUpdate) -> CAPAAction | None:
        self.init_schema()
        existing = self.get_by_id(capa_id)
        if existing is None:
            return None

        now = datetime.now(UTC).isoformat()
        new_status = patch.status or existing.status
        closed_at = existing.closed_at_utc
        if new_status == "verified_closed" and existing.status != "verified_closed":
            closed_at = now
        elif new_status != "verified_closed":
            closed_at = None

        conn = self._connect()
        try:
            conn.execute(
                """
                UPDATE capa_actions SET
                    title = ?,
                    description = ?,
                    severity = ?,
                    status = ?,
                    owner_role = ?,
                    due_date_utc = ?,
                    evidence_note = ?,
                    updated_at_utc = ?,
                    closed_at_utc = ?
                WHERE capa_id = ?
                """,
                (
                    patch.title.strip() if patch.title is not None else existing.title,
                    (
                        patch.description.strip()
                        if patch.description is not None
                        else existing.description
                    ),
                    patch.severity if patch.severity is not None else existing.severity,
                    new_status,
                    (
                        patch.owner_role.strip()
                        if patch.owner_role is not None
                        else existing.owner_role
                    ),
                    patch.due_date_utc if patch.due_date_utc is not None else existing.due_date_utc,
                    (
                        patch.evidence_note.strip()
                        if patch.evidence_note is not None
                        else existing.evidence_note
                    ),
                    now,
                    closed_at,
                    capa_id,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM capa_actions WHERE capa_id = ?",
                (capa_id,),
            ).fetchone()
            return self._row_to_action(row) if row else None
        finally:
            conn.close()
