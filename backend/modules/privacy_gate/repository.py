import json
import sqlite3

from backend.core.database import resolve_sqlite_target
from backend.modules.privacy_gate.models import PrivacyGateAssessment


class SQLitePrivacyGateRepository:
    """Repositorio SQLite aislado por workspace para evaluaciones Privacy Gate Art. 25."""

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
                CREATE TABLE IF NOT EXISTS privacy_gate_assessments (
                    gate_id TEXT PRIMARY KEY,
                    project_name TEXT NOT NULL,
                    business_area TEXT NOT NULL,
                    gate_verdict TEXT NOT NULL,
                    dpo_decision TEXT NOT NULL,
                    evaluated_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def next_gate_id(self) -> str:
        with self._connect() as conn:
            rows = conn.execute("SELECT gate_id FROM privacy_gate_assessments").fetchall()
        max_num = 0
        for row in rows:
            raw = str(row["gate_id"])
            if raw.startswith("PG-"):
                try:
                    max_num = max(max_num, int(raw.split("-", 1)[1]))
                except ValueError:
                    continue
        return f"PG-{max_num + 1:03d}"

    def save(self, assessment: PrivacyGateAssessment) -> None:
        payload = json.dumps(assessment.model_dump(mode="json"), ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO privacy_gate_assessments (
                    gate_id, project_name, business_area, gate_verdict,
                    dpo_decision, evaluated_at_utc, payload_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(gate_id) DO UPDATE SET
                    project_name = excluded.project_name,
                    business_area = excluded.business_area,
                    gate_verdict = excluded.gate_verdict,
                    dpo_decision = excluded.dpo_decision,
                    evaluated_at_utc = excluded.evaluated_at_utc,
                    payload_json = excluded.payload_json
                """,
                (
                    assessment.gate_id,
                    assessment.input_snapshot.project_name,
                    assessment.input_snapshot.business_area,
                    assessment.gate_verdict,
                    assessment.dpo_decision,
                    assessment.evaluated_at_utc,
                    payload,
                ),
            )
            conn.commit()

    def get(self, gate_id: str) -> PrivacyGateAssessment | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM privacy_gate_assessments WHERE gate_id = ?",
                (gate_id,),
            ).fetchone()
        if row is None:
            return None
        return PrivacyGateAssessment.model_validate_json(row["payload_json"])

    def list_all(self) -> list[PrivacyGateAssessment]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT payload_json FROM privacy_gate_assessments ORDER BY gate_id DESC"
            ).fetchall()
        return [PrivacyGateAssessment.model_validate_json(row["payload_json"]) for row in rows]
