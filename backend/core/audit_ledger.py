import hashlib
import json
import sqlite3
from datetime import UTC, datetime
from typing import Annotated, Any, Literal
from uuid import uuid4

from fastapi import Depends
from pydantic import BaseModel, Field

from backend.core.database import resolve_sqlite_target
from backend.core.workspaces import WorkspaceManager, get_workspace_manager

LEDGER_RULES_VERSION = "1.0.0"
GENESIS_HASH = "GENESIS"

LedgerModule = Literal[
    "rat",
    "dpia",
    "lia",
    "toms",
    "ai_act",
    "vendors",
    "tia",
    "nis2",
    "incidents",
    "dsar",
    "capa",
    "retention",
    "docgen",
    "training",
    "privacy_gate",
    "fine_estimator",
    "productivity",
    "dpo_opinions",
    "evidence_vault",
    "annual_report",
    "workspace",
    "dossier",
]


class LedgerEvent(BaseModel):
    seq_id: int
    event_id: str
    occurred_at_utc: str
    actor: str
    module: LedgerModule
    action: str
    entity_id: str
    payload_summary_json: str
    prev_hash: str
    event_hash: str


class LedgerVerificationResult(BaseModel):
    status: Literal["valid", "tampered", "empty"]
    total_events: int
    first_broken_seq_id: int | None = None
    broken_reason: str | None = None
    head_hash: str = GENESIS_HASH
    rules_version: str = LEDGER_RULES_VERSION
    verified_at_utc: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    requires_human_review: bool = True


def canonical_payload_json(payload: dict[str, Any] | None) -> str:
    """Serializa el resumen del evento en JSON canónico sin PII real."""
    return json.dumps(payload or {}, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def compute_event_hash(
    *,
    seq_id: int,
    occurred_at_utc: str,
    module: str,
    action: str,
    entity_id: str,
    payload_summary_json: str,
    prev_hash: str,
) -> str:
    """Calcula el digest SHA-256 determinista sobre el registro y el hash anterior."""
    material = "|".join(
        [
            str(seq_id),
            occurred_at_utc,
            module,
            action,
            entity_id,
            payload_summary_json,
            prev_hash,
        ]
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


class SQLiteAuditLedgerRepository:
    """Repositorio append-only de cadena criptográfica SHA-256 por workspace."""

    def __init__(self, database_url: str) -> None:
        self._db_target = resolve_sqlite_target(database_url)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_target, isolation_level=None)
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_ledger_events (
                    seq_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    occurred_at_utc TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    module TEXT NOT NULL,
                    action TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    payload_summary_json TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_audit_ledger_module
                ON audit_ledger_events(module, seq_id DESC)
                """
            )
        finally:
            conn.close()

    def append_event(
        self,
        *,
        module: LedgerModule,
        action: str,
        entity_id: str,
        actor: str = "dpo",
        payload_summary: dict[str, Any] | None = None,
        occurred_at_utc: str | None = None,
    ) -> LedgerEvent:
        """Inserta un evento encadenado de forma atómica con BEGIN IMMEDIATE."""
        self.init_schema()
        ts = occurred_at_utc or datetime.now(UTC).isoformat()
        event_id = str(uuid4())
        canonical_json = canonical_payload_json(payload_summary)
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            prev_row = conn.execute(
                "SELECT seq_id, event_hash FROM audit_ledger_events ORDER BY seq_id DESC LIMIT 1"
            ).fetchone()
            prev_hash = str(prev_row["event_hash"]) if prev_row else GENESIS_HASH

            cursor = conn.execute(
                """
                INSERT INTO audit_ledger_events (
                    event_id, occurred_at_utc, actor, module, action,
                    entity_id, payload_summary_json, prev_hash, event_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (event_id, ts, actor, module, action, entity_id, canonical_json, prev_hash, ""),
            )
            seq_id = int(cursor.lastrowid)
            event_hash = compute_event_hash(
                seq_id=seq_id,
                occurred_at_utc=ts,
                module=module,
                action=action,
                entity_id=entity_id,
                payload_summary_json=canonical_json,
                prev_hash=prev_hash,
            )
            conn.execute(
                "UPDATE audit_ledger_events SET event_hash = ? WHERE seq_id = ?",
                (event_hash, seq_id),
            )
            conn.execute("COMMIT")
            return LedgerEvent(
                seq_id=seq_id,
                event_id=event_id,
                occurred_at_utc=ts,
                actor=actor,
                module=module,
                action=action,
                entity_id=entity_id,
                payload_summary_json=canonical_json,
                prev_hash=prev_hash,
                event_hash=event_hash,
            )
        except Exception:
            conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    def _row_to_event(self, row: sqlite3.Row) -> LedgerEvent:
        return LedgerEvent(
            seq_id=int(row["seq_id"]),
            event_id=str(row["event_id"]),
            occurred_at_utc=str(row["occurred_at_utc"]),
            actor=str(row["actor"]),
            module=row["module"],
            action=str(row["action"]),
            entity_id=str(row["entity_id"]),
            payload_summary_json=str(row["payload_summary_json"]),
            prev_hash=str(row["prev_hash"]),
            event_hash=str(row["event_hash"]),
        )

    def list_all_ordered(self) -> list[LedgerEvent]:
        self.init_schema()
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM audit_ledger_events ORDER BY seq_id ASC"
            ).fetchall()
            return [self._row_to_event(row) for row in rows]
        finally:
            conn.close()

    def list_events(
        self,
        *,
        module: str | None = None,
        query: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[LedgerEvent], int]:
        self.init_schema()
        conditions: list[str] = []
        params: list[Any] = []
        if module:
            conditions.append("module = ?")
            params.append(module)
        if query:
            like = f"%{query.strip()}%"
            conditions.append(
                "(action LIKE ? OR entity_id LIKE ? OR actor LIKE ? OR payload_summary_json LIKE ?)"
            )
            params.extend([like, like, like, like])
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        conn = self._connect()
        try:
            total_row = conn.execute(
                f"SELECT COUNT(*) AS total FROM audit_ledger_events {where}",
                params,
            ).fetchone()
            total = int(total_row["total"]) if total_row else 0
            rows = conn.execute(
                f"""
                SELECT * FROM audit_ledger_events
                {where}
                ORDER BY seq_id DESC
                LIMIT ? OFFSET ?
                """,
                [*params, limit, offset],
            ).fetchall()
            return [self._row_to_event(row) for row in rows], total
        finally:
            conn.close()

    def verify_chain(self) -> LedgerVerificationResult:
        """Verifica secuencialmente toda la cadena SHA-256 del workspace."""
        events = self.list_all_ordered()
        if not events:
            return LedgerVerificationResult(
                status="empty",
                total_events=0,
                head_hash=GENESIS_HASH,
            )

        expected_prev = GENESIS_HASH
        for ev in events:
            if ev.prev_hash != expected_prev:
                return LedgerVerificationResult(
                    status="tampered",
                    total_events=len(events),
                    first_broken_seq_id=ev.seq_id,
                    broken_reason="prev_hash_mismatch",
                    head_hash=events[-1].event_hash,
                )
            recomputed = compute_event_hash(
                seq_id=ev.seq_id,
                occurred_at_utc=ev.occurred_at_utc,
                module=ev.module,
                action=ev.action,
                entity_id=ev.entity_id,
                payload_summary_json=ev.payload_summary_json,
                prev_hash=ev.prev_hash,
            )
            if ev.event_hash != recomputed:
                return LedgerVerificationResult(
                    status="tampered",
                    total_events=len(events),
                    first_broken_seq_id=ev.seq_id,
                    broken_reason="event_hash_mismatch",
                    head_hash=events[-1].event_hash,
                )
            expected_prev = ev.event_hash

        return LedgerVerificationResult(
            status="valid",
            total_events=len(events),
            head_hash=events[-1].event_hash,
        )


def get_audit_ledger_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> SQLiteAuditLedgerRepository:
    repo = SQLiteAuditLedgerRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


def record_ledger_event(
    ledger_repo: SQLiteAuditLedgerRepository,
    *,
    module: LedgerModule,
    action: str,
    entity_id: str,
    actor: str = "dpo",
    payload_summary: dict[str, Any] | None = None,
) -> LedgerEvent:
    """Helper reutilizable para sellar un evento de gobernanza sin PII."""
    return ledger_repo.append_event(
        module=module,
        action=action,
        entity_id=entity_id,
        actor=actor,
        payload_summary=payload_summary,
    )
