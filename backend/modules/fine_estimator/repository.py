import json
import sqlite3

from backend.core.database import resolve_sqlite_target
from backend.modules.fine_estimator.models import FineEstimationResult


class SQLiteFineEstimatorRepository:
    """Repositorio SQLite aislado por workspace para estimaciones CEPD 04/2022."""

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
                CREATE TABLE IF NOT EXISTS fine_estimations (
                    estimation_id TEXT PRIMARY KEY,
                    scenario_name TEXT NOT NULL,
                    infringement_tier TEXT NOT NULL,
                    annual_turnover_eur REAL NOT NULL,
                    estimated_mid_eur REAL NOT NULL,
                    evaluated_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def next_estimation_id(self) -> str:
        with self._connect() as conn:
            rows = conn.execute("SELECT estimation_id FROM fine_estimations").fetchall()
        max_num = 0
        for row in rows:
            raw = str(row["estimation_id"])
            if raw.startswith("FINE-"):
                try:
                    max_num = max(max_num, int(raw.split("-", 1)[1]))
                except ValueError:
                    continue
        return f"FINE-{max_num + 1:03d}"

    def save(self, result: FineEstimationResult) -> None:
        if not result.estimation_id:
            raise ValueError("estimation_id es obligatorio para persistir")
        payload = json.dumps(result.model_dump(mode="json"), ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO fine_estimations (
                    estimation_id, scenario_name, infringement_tier,
                    annual_turnover_eur, estimated_mid_eur, evaluated_at_utc, payload_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(estimation_id) DO UPDATE SET
                    scenario_name = excluded.scenario_name,
                    infringement_tier = excluded.infringement_tier,
                    annual_turnover_eur = excluded.annual_turnover_eur,
                    estimated_mid_eur = excluded.estimated_mid_eur,
                    evaluated_at_utc = excluded.evaluated_at_utc,
                    payload_json = excluded.payload_json
                """,
                (
                    result.estimation_id,
                    result.input_snapshot.scenario_name,
                    result.input_snapshot.infringement_tier,
                    result.input_snapshot.annual_turnover_eur,
                    result.estimated_mid_eur,
                    result.evaluated_at_utc,
                    payload,
                ),
            )
            conn.commit()

    def get(self, estimation_id: str) -> FineEstimationResult | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM fine_estimations WHERE estimation_id = ?",
                (estimation_id,),
            ).fetchone()
        if row is None:
            return None
        return FineEstimationResult.model_validate_json(row["payload_json"])

    def list_all(self) -> list[FineEstimationResult]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT payload_json FROM fine_estimations ORDER BY estimation_id DESC"
            ).fetchall()
        return [FineEstimationResult.model_validate_json(row["payload_json"]) for row in rows]
