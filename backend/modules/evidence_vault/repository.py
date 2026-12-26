import sqlite3

from backend.core.database import resolve_sqlite_target
from backend.modules.evidence_vault.models import EvidenceVaultItem


class SQLiteEvidenceVaultRepository:
    """Repositorio SQLite de metadatos y huellas SHA-256 de la Bóveda de Evidencias."""

    def __init__(self, database_url: str) -> None:
        self._db_target = resolve_sqlite_target(database_url)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_target)
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS evidence_vault_items (
                    evidence_id TEXT PRIMARY KEY,
                    entity_type TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    original_filename TEXT NOT NULL,
                    stored_filename TEXT NOT NULL,
                    content_type TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    sha256_hash TEXT NOT NULL,
                    uploaded_at_utc TEXT NOT NULL,
                    uploaded_by TEXT NOT NULL DEFAULT 'dpo',
                    notes TEXT NOT NULL DEFAULT ''
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_evidence_vault_entity
                ON evidence_vault_items(entity_type, entity_id)
                """
            )
            conn.commit()

    def _row_to_model(self, row: sqlite3.Row) -> EvidenceVaultItem:
        return EvidenceVaultItem(
            evidence_id=str(row["evidence_id"]),
            entity_type=row["entity_type"],
            entity_id=str(row["entity_id"]),
            original_filename=str(row["original_filename"]),
            stored_filename=str(row["stored_filename"]),
            content_type=str(row["content_type"]),
            size_bytes=int(row["size_bytes"]),
            sha256_hash=str(row["sha256_hash"]),
            uploaded_at_utc=str(row["uploaded_at_utc"]),
            uploaded_by=str(row["uploaded_by"] or "dpo"),
            notes=str(row["notes"] or ""),
        )

    def next_evidence_id(self) -> str:
        self.init_schema()
        with self._connect() as conn:
            rows = conn.execute("SELECT evidence_id FROM evidence_vault_items").fetchall()
        max_num = 0
        for r in rows:
            raw = str(r["evidence_id"])
            if raw.startswith("EVD-"):
                suffix = raw.split("-", 1)[1]
                if suffix.isdigit():
                    max_num = max(max_num, int(suffix))
        return f"EVD-{max_num + 1:03d}"

    def list_items(
        self,
        *,
        entity_type: str | None = None,
        entity_id: str | None = None,
    ) -> list[EvidenceVaultItem]:
        self.init_schema()
        clauses: list[str] = []
        params: list[str] = []
        if entity_type:
            clauses.append("entity_type = ?")
            params.append(entity_type)
        if entity_id:
            clauses.append("entity_id = ?")
            params.append(entity_id)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM evidence_vault_items {where} ORDER BY uploaded_at_utc DESC, evidence_id DESC",
                params,
            ).fetchall()
        return [self._row_to_model(r) for r in rows]

    def get(self, evidence_id: str) -> EvidenceVaultItem | None:
        self.init_schema()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM evidence_vault_items WHERE evidence_id = ?",
                (evidence_id,),
            ).fetchone()
        return self._row_to_model(row) if row else None

    def create(self, item: EvidenceVaultItem) -> EvidenceVaultItem:
        self.init_schema()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO evidence_vault_items (
                    evidence_id, entity_type, entity_id, original_filename,
                    stored_filename, content_type, size_bytes, sha256_hash,
                    uploaded_at_utc, uploaded_by, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.evidence_id,
                    item.entity_type,
                    item.entity_id,
                    item.original_filename,
                    item.stored_filename,
                    item.content_type,
                    item.size_bytes,
                    item.sha256_hash,
                    item.uploaded_at_utc,
                    item.uploaded_by,
                    item.notes,
                ),
            )
            conn.commit()
        return item

    def delete(self, evidence_id: str) -> bool:
        self.init_schema()
        with self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM evidence_vault_items WHERE evidence_id = ?",
                (evidence_id,),
            )
            conn.commit()
            return cursor.rowcount > 0
