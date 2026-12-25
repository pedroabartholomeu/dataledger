import json
import sqlite3
from datetime import datetime

from backend.core.database import resolve_sqlite_target
from backend.modules.rat_grc.dpia_full import DPIAFullResult
from backend.modules.rat_grc.lia import LIAAssessmentResult
from backend.modules.rat_grc.toms import TOMSControlsRecord


class SQLiteRATRiskRepository:
    """Persistencia SQLite para EIPD completa, LIA y controles TOMs por workspace."""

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
                CREATE TABLE IF NOT EXISTS rat_dpia_full_assessments (
                    assessment_id TEXT PRIMARY KEY,
                    activity_id TEXT NOT NULL,
                    evaluated_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_rat_dpia_full_act
                ON rat_dpia_full_assessments(activity_id, evaluated_at_utc DESC)
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rat_lia_assessments (
                    lia_id TEXT PRIMARY KEY,
                    activity_id TEXT NOT NULL,
                    evaluated_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_rat_lia_act
                ON rat_lia_assessments(activity_id, evaluated_at_utc DESC)
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rat_toms_controls (
                    activity_id TEXT PRIMARY KEY,
                    updated_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    # --- EIPD Completa ---
    def add_dpia_full(self, result: DPIAFullResult) -> None:
        self.init_schema()
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO rat_dpia_full_assessments (
                    assessment_id, activity_id, evaluated_at_utc, payload_json
                ) VALUES (?, ?, ?, ?)
                """,
                (
                    result.assessment_id,
                    result.activity_id,
                    result.evaluated_at_utc.isoformat(),
                    result.model_dump_json(),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def list_dpia_full(self, activity_id: str) -> list[DPIAFullResult]:
        self.init_schema()
        conn = self._connect()
        try:
            rows = conn.execute(
                """
                SELECT payload_json FROM rat_dpia_full_assessments
                WHERE activity_id = ?
                ORDER BY evaluated_at_utc DESC, rowid DESC
                """,
                (activity_id,),
            ).fetchall()
            return [DPIAFullResult.model_validate_json(r["payload_json"]) for r in rows]
        finally:
            conn.close()

    def get_dpia_full_by_id(self, assessment_id: str) -> DPIAFullResult | None:
        self.init_schema()
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT payload_json FROM rat_dpia_full_assessments WHERE assessment_id = ?",
                (assessment_id,),
            ).fetchone()
            return DPIAFullResult.model_validate_json(row["payload_json"]) if row else None
        finally:
            conn.close()

    def update_dpia_full_decision(self, result: DPIAFullResult) -> None:
        self.init_schema()
        conn = self._connect()
        try:
            conn.execute(
                "UPDATE rat_dpia_full_assessments SET payload_json = ? WHERE assessment_id = ?",
                (result.model_dump_json(), result.assessment_id),
            )
            conn.commit()
        finally:
            conn.close()

    def list_latest_dpia_full_by_activity(self) -> dict[str, DPIAFullResult]:
        self.init_schema()
        conn = self._connect()
        try:
            rows = conn.execute(
                """
                SELECT activity_id, payload_json FROM rat_dpia_full_assessments
                ORDER BY evaluated_at_utc DESC, rowid DESC
                """
            ).fetchall()
            latest: dict[str, DPIAFullResult] = {}
            for row in rows:
                aid = str(row["activity_id"])
                if aid not in latest:
                    latest[aid] = DPIAFullResult.model_validate_json(row["payload_json"])
            return latest
        finally:
            conn.close()

    # --- LIA (Art. 6.1.f) ---
    def add_lia(self, result: LIAAssessmentResult) -> None:
        self.init_schema()
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO rat_lia_assessments (
                    lia_id, activity_id, evaluated_at_utc, payload_json
                ) VALUES (?, ?, ?, ?)
                """,
                (
                    result.lia_id,
                    result.activity_id,
                    result.evaluated_at_utc.isoformat(),
                    result.model_dump_json(),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def list_lia(self, activity_id: str) -> list[LIAAssessmentResult]:
        self.init_schema()
        conn = self._connect()
        try:
            rows = conn.execute(
                """
                SELECT payload_json FROM rat_lia_assessments
                WHERE activity_id = ?
                ORDER BY evaluated_at_utc DESC, rowid DESC
                """,
                (activity_id,),
            ).fetchall()
            return [LIAAssessmentResult.model_validate_json(r["payload_json"]) for r in rows]
        finally:
            conn.close()

    def get_lia_by_id(self, lia_id: str) -> LIAAssessmentResult | None:
        self.init_schema()
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT payload_json FROM rat_lia_assessments WHERE lia_id = ?",
                (lia_id,),
            ).fetchone()
            return LIAAssessmentResult.model_validate_json(row["payload_json"]) if row else None
        finally:
            conn.close()

    def update_lia_decision(self, result: LIAAssessmentResult) -> None:
        self.init_schema()
        conn = self._connect()
        try:
            conn.execute(
                "UPDATE rat_lia_assessments SET payload_json = ? WHERE lia_id = ?",
                (result.model_dump_json(), result.lia_id),
            )
            conn.commit()
        finally:
            conn.close()

    def list_latest_lia_by_activity(self) -> dict[str, LIAAssessmentResult]:
        self.init_schema()
        conn = self._connect()
        try:
            rows = conn.execute(
                """
                SELECT activity_id, payload_json FROM rat_lia_assessments
                ORDER BY evaluated_at_utc DESC, rowid DESC
                """
            ).fetchall()
            latest: dict[str, LIAAssessmentResult] = {}
            for row in rows:
                aid = str(row["activity_id"])
                if aid not in latest:
                    latest[aid] = LIAAssessmentResult.model_validate_json(row["payload_json"])
            return latest
        finally:
            conn.close()

    # --- TOMs (Art. 32 / ENS) ---
    def upsert_toms(self, record: TOMSControlsRecord) -> None:
        self.init_schema()
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO rat_toms_controls (activity_id, updated_at_utc, payload_json)
                VALUES (?, ?, ?)
                ON CONFLICT(activity_id) DO UPDATE SET
                    updated_at_utc = excluded.updated_at_utc,
                    payload_json = excluded.payload_json
                """,
                (
                    record.activity_id,
                    record.updated_at_utc.isoformat(),
                    json.dumps(record.model_dump(mode="json"), ensure_ascii=False),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def get_toms(self, activity_id: str) -> TOMSControlsRecord | None:
        self.init_schema()
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT payload_json FROM rat_toms_controls WHERE activity_id = ?",
                (activity_id,),
            ).fetchone()
            if not row:
                return None
            data = json.loads(row["payload_json"])
            if isinstance(data.get("updated_at_utc"), str):
                data["updated_at_utc"] = datetime.fromisoformat(data["updated_at_utc"])
            return TOMSControlsRecord.model_validate(data)
        finally:
            conn.close()

    def list_toms_by_activity(self) -> dict[str, TOMSControlsRecord]:
        self.init_schema()
        conn = self._connect()
        try:
            rows = conn.execute("SELECT activity_id, payload_json FROM rat_toms_controls").fetchall()
            out: dict[str, TOMSControlsRecord] = {}
            for row in rows:
                out[str(row["activity_id"])] = TOMSControlsRecord.model_validate_json(
                    row["payload_json"]
                )
            return out
        finally:
            conn.close()
