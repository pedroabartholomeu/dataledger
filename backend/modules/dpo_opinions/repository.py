import json
import sqlite3
from datetime import UTC, date, datetime

from backend.core.database import resolve_sqlite_target
from backend.modules.dpo_opinions.models import (
    DPOOpinion,
    DPOOpinionCreate,
    DPOOpinionDecisionUpdate,
)


class SQLiteDPOOpinionRepository:
    """Repositorio SQLite de Dictámenes y Asesoramiento del DPO (Art. 39.1.a RGPD)."""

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
                CREATE TABLE IF NOT EXISTS dpo_opinions (
                    opinion_id TEXT PRIMARY KEY,
                    opinion_date TEXT NOT NULL,
                    requesting_department TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    linked_rat_ids_json TEXT NOT NULL DEFAULT '[]',
                    linked_vendor_ids_json TEXT NOT NULL DEFAULT '[]',
                    risk_level TEXT NOT NULL,
                    dpo_recommendation TEXT NOT NULL,
                    legal_reference TEXT NOT NULL,
                    management_decision TEXT NOT NULL DEFAULT 'pending',
                    management_decision_date TEXT,
                    management_rationale TEXT NOT NULL DEFAULT '',
                    created_at_utc TEXT NOT NULL,
                    updated_at_utc TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _row_to_model(self, row: sqlite3.Row) -> DPOOpinion:
        return DPOOpinion(
            opinion_id=str(row["opinion_id"]),
            opinion_date=date.fromisoformat(str(row["opinion_date"])),
            requesting_department=str(row["requesting_department"]),
            subject=str(row["subject"]),
            linked_rat_ids=json.loads(str(row["linked_rat_ids_json"] or "[]")),
            linked_vendor_ids=json.loads(str(row["linked_vendor_ids_json"] or "[]")),
            risk_level=row["risk_level"],
            dpo_recommendation=str(row["dpo_recommendation"]),
            legal_reference=str(row["legal_reference"]),
            management_decision=row["management_decision"],
            management_decision_date=(
                date.fromisoformat(str(row["management_decision_date"]))
                if row["management_decision_date"]
                else None
            ),
            management_rationale=str(row["management_rationale"] or ""),
            created_at_utc=str(row["created_at_utc"]),
            updated_at_utc=str(row["updated_at_utc"]),
        )

    def _next_opinion_id(self, conn: sqlite3.Connection) -> str:
        rows = conn.execute("SELECT opinion_id FROM dpo_opinions").fetchall()
        max_num = 0
        for r in rows:
            raw = str(r["opinion_id"])
            if raw.startswith("DIC-"):
                suffix = raw.split("-", 1)[1]
                if suffix.isdigit():
                    max_num = max(max_num, int(suffix))
        return f"DIC-{max_num + 1:03d}"

    def list_all(
        self,
        *,
        risk_level: str | None = None,
        decision: str | None = None,
    ) -> list[DPOOpinion]:
        self.init_schema()
        clauses: list[str] = []
        params: list[str] = []
        if risk_level:
            clauses.append("risk_level = ?")
            params.append(risk_level)
        if decision:
            clauses.append("management_decision = ?")
            params.append(decision)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM dpo_opinions {where} ORDER BY opinion_date DESC, opinion_id DESC",
                params,
            ).fetchall()
        return [self._row_to_model(r) for r in rows]

    def get(self, opinion_id: str) -> DPOOpinion | None:
        self.init_schema()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM dpo_opinions WHERE opinion_id = ?",
                (opinion_id,),
            ).fetchone()
        return self._row_to_model(row) if row else None

    def create(
        self,
        payload: DPOOpinionCreate,
        *,
        opinion_id: str | None = None,
    ) -> DPOOpinion:
        self.init_schema()
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            assigned_id = opinion_id or self._next_opinion_id(conn)
            conn.execute(
                """
                INSERT INTO dpo_opinions (
                    opinion_id, opinion_date, requesting_department, subject,
                    linked_rat_ids_json, linked_vendor_ids_json, risk_level,
                    dpo_recommendation, legal_reference, management_decision,
                    management_decision_date, management_rationale,
                    created_at_utc, updated_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', NULL, '', ?, ?)
                """,
                (
                    assigned_id,
                    payload.opinion_date.isoformat(),
                    payload.requesting_department.strip(),
                    payload.subject.strip(),
                    json.dumps(payload.linked_rat_ids, ensure_ascii=False),
                    json.dumps(payload.linked_vendor_ids, ensure_ascii=False),
                    payload.risk_level,
                    payload.dpo_recommendation.strip(),
                    payload.legal_reference.strip(),
                    now,
                    now,
                ),
            )
            conn.commit()
        created = self.get(assigned_id)
        if created is None:
            raise RuntimeError(f"No se pudo recuperar el dictamen {assigned_id}")
        return created

    def update_decision(
        self,
        opinion_id: str,
        update: DPOOpinionDecisionUpdate,
    ) -> DPOOpinion | None:
        self.init_schema()
        now = datetime.now(UTC).isoformat()
        decision_date = (
            update.management_decision_date.isoformat()
            if update.management_decision_date
            else (date.today().isoformat() if update.management_decision != "pending" else None)
        )
        with self._connect() as conn:
            cursor = conn.execute(
                """
                UPDATE dpo_opinions
                SET management_decision = ?,
                    management_decision_date = ?,
                    management_rationale = ?,
                    updated_at_utc = ?
                WHERE opinion_id = ?
                """,
                (
                    update.management_decision,
                    decision_date,
                    update.management_rationale.strip(),
                    now,
                    opinion_id,
                ),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return None
        return self.get(opinion_id)
