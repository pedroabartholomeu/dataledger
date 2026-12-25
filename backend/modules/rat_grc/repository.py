from abc import ABC, abstractmethod

from backend.core.database import get_connection, resolve_sqlite_target
from backend.modules.rat_grc.ai_act import AIActAssessmentResult
from backend.modules.rat_grc.dpia import DPIAScreeningResult
from backend.modules.rat_grc.models import DPOReviewRecord, TreatmentActivity


class RATRepository(ABC):
    @abstractmethod
    def init_schema(self) -> None:
        pass

    @abstractmethod
    def upsert(self, activity: TreatmentActivity) -> None:
        pass

    @abstractmethod
    def list_all(self) -> list[TreatmentActivity]:
        pass

    @abstractmethod
    def get_by_id(self, activity_id: str) -> TreatmentActivity | None:
        pass

    @abstractmethod
    def delete(self, activity_id: str) -> bool:
        pass

    @abstractmethod
    def add_review(self, review: DPOReviewRecord) -> None:
        pass

    @abstractmethod
    def list_reviews(self, activity_id: str) -> list[DPOReviewRecord]:
        pass

    @abstractmethod
    def add_dpia_screening(self, screening: DPIAScreeningResult) -> None:
        pass

    @abstractmethod
    def list_dpia_screenings(self, activity_id: str) -> list[DPIAScreeningResult]:
        pass

    @abstractmethod
    def get_dpia_screening_by_id(self, screening_id: str) -> DPIAScreeningResult | None:
        pass

    @abstractmethod
    def update_dpia_decision(self, screening: DPIAScreeningResult) -> None:
        pass

    @abstractmethod
    def list_latest_dpia_by_activity(self) -> dict[str, DPIAScreeningResult]:
        pass

    @abstractmethod
    def add_ai_act_assessment(self, assessment: AIActAssessmentResult) -> None:
        pass

    @abstractmethod
    def list_ai_act_assessments(self, activity_id: str) -> list[AIActAssessmentResult]:
        pass

    @abstractmethod
    def get_ai_act_assessment_by_id(self, assessment_id: str) -> AIActAssessmentResult | None:
        pass

    @abstractmethod
    def update_ai_act_decision(self, assessment: AIActAssessmentResult) -> None:
        pass

    @abstractmethod
    def list_latest_ai_act_by_activity(self) -> dict[str, AIActAssessmentResult]:
        pass


class SQLiteRATRepository(RATRepository):
    def __init__(self, database_url: str | None = None) -> None:
        if database_url is not None:
            resolve_sqlite_target(database_url)
        self._database_url = database_url

    def init_schema(self) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rat_activities (
                    id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rat_reviews (
                    review_id TEXT PRIMARY KEY,
                    activity_id TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY(activity_id) REFERENCES rat_activities(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rat_dpia_screenings (
                    screening_id TEXT PRIMARY KEY,
                    activity_id TEXT NOT NULL,
                    evaluated_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY(activity_id) REFERENCES rat_activities(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rat_ai_act_assessments (
                    assessment_id TEXT PRIMARY KEY,
                    activity_id TEXT NOT NULL,
                    evaluated_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY(activity_id) REFERENCES rat_activities(id) ON DELETE CASCADE
                )
                """
            )
            conn.commit()

    def upsert(self, activity: TreatmentActivity) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                INSERT INTO rat_activities (id, payload_json)
                VALUES (?, ?)
                ON CONFLICT(id) DO UPDATE SET payload_json = excluded.payload_json
                """,
                (activity.id, activity.model_dump_json()),
            )
            conn.commit()

    def list_all(self) -> list[TreatmentActivity]:
        with get_connection(self._database_url) as conn:
            rows = conn.execute("SELECT payload_json FROM rat_activities ORDER BY id").fetchall()
        return [TreatmentActivity.model_validate_json(row["payload_json"]) for row in rows]

    def get_by_id(self, activity_id: str) -> TreatmentActivity | None:
        with get_connection(self._database_url) as conn:
            row = conn.execute(
                "SELECT payload_json FROM rat_activities WHERE id = ?", (activity_id,)
            ).fetchone()
        if not row:
            return None
        return TreatmentActivity.model_validate_json(row["payload_json"])

    def delete(self, activity_id: str) -> bool:
        with get_connection(self._database_url) as conn:
            cursor = conn.execute("DELETE FROM rat_activities WHERE id = ?", (activity_id,))
            conn.commit()
            return cursor.rowcount > 0

    def add_review(self, review: DPOReviewRecord) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                INSERT INTO rat_reviews (review_id, activity_id, created_at_utc, payload_json)
                VALUES (?, ?, ?, ?)
                """,
                (
                    review.review_id,
                    review.activity_id,
                    review.reviewed_at_utc.isoformat(),
                    review.model_dump_json(),
                ),
            )
            conn.commit()

    def list_reviews(self, activity_id: str) -> list[DPOReviewRecord]:
        with get_connection(self._database_url) as conn:
            rows = conn.execute(
                """
                SELECT payload_json
                FROM rat_reviews
                WHERE activity_id = ?
                ORDER BY created_at_utc ASC, rowid ASC
                """,
                (activity_id,),
            ).fetchall()
        return [DPOReviewRecord.model_validate_json(row["payload_json"]) for row in rows]

    def add_dpia_screening(self, screening: DPIAScreeningResult) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                INSERT INTO rat_dpia_screenings (
                    screening_id, activity_id, evaluated_at_utc, payload_json
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    screening.screening_id,
                    screening.activity_id,
                    screening.evaluated_at_utc.isoformat(),
                    screening.model_dump_json(),
                ),
            )
            conn.commit()

    def list_dpia_screenings(self, activity_id: str) -> list[DPIAScreeningResult]:
        with get_connection(self._database_url) as conn:
            rows = conn.execute(
                """
                SELECT payload_json
                FROM rat_dpia_screenings
                WHERE activity_id = ?
                ORDER BY evaluated_at_utc DESC, rowid DESC
                """,
                (activity_id,),
            ).fetchall()
        return [DPIAScreeningResult.model_validate_json(row["payload_json"]) for row in rows]

    def get_dpia_screening_by_id(self, screening_id: str) -> DPIAScreeningResult | None:
        with get_connection(self._database_url) as conn:
            row = conn.execute(
                "SELECT payload_json FROM rat_dpia_screenings WHERE screening_id = ?",
                (screening_id,),
            ).fetchone()
        if not row:
            return None
        return DPIAScreeningResult.model_validate_json(row["payload_json"])

    def update_dpia_decision(self, screening: DPIAScreeningResult) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                UPDATE rat_dpia_screenings
                SET payload_json = ?
                WHERE screening_id = ?
                """,
                (screening.model_dump_json(), screening.screening_id),
            )
            conn.commit()

    def list_latest_dpia_by_activity(self) -> dict[str, DPIAScreeningResult]:
        with get_connection(self._database_url) as conn:
            rows = conn.execute(
                """
                SELECT activity_id, payload_json
                FROM rat_dpia_screenings
                ORDER BY evaluated_at_utc DESC, rowid DESC
                """
            ).fetchall()
        latest: dict[str, DPIAScreeningResult] = {}
        for row in rows:
            act_id = row["activity_id"]
            if act_id not in latest:
                latest[act_id] = DPIAScreeningResult.model_validate_json(row["payload_json"])
        return latest

    def add_ai_act_assessment(self, assessment: AIActAssessmentResult) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                INSERT INTO rat_ai_act_assessments (
                    assessment_id, activity_id, evaluated_at_utc, payload_json
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    assessment.assessment_id,
                    assessment.activity_id,
                    assessment.evaluated_at_utc.isoformat(),
                    assessment.model_dump_json(),
                ),
            )
            conn.commit()

    def list_ai_act_assessments(self, activity_id: str) -> list[AIActAssessmentResult]:
        with get_connection(self._database_url) as conn:
            rows = conn.execute(
                """
                SELECT payload_json
                FROM rat_ai_act_assessments
                WHERE activity_id = ?
                ORDER BY evaluated_at_utc DESC, rowid DESC
                """,
                (activity_id,),
            ).fetchall()
        return [AIActAssessmentResult.model_validate_json(row["payload_json"]) for row in rows]

    def get_ai_act_assessment_by_id(self, assessment_id: str) -> AIActAssessmentResult | None:
        with get_connection(self._database_url) as conn:
            row = conn.execute(
                "SELECT payload_json FROM rat_ai_act_assessments WHERE assessment_id = ?",
                (assessment_id,),
            ).fetchone()
        if not row:
            return None
        return AIActAssessmentResult.model_validate_json(row["payload_json"])

    def update_ai_act_decision(self, assessment: AIActAssessmentResult) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                UPDATE rat_ai_act_assessments
                SET payload_json = ?
                WHERE assessment_id = ?
                """,
                (assessment.model_dump_json(), assessment.assessment_id),
            )
            conn.commit()

    def list_latest_ai_act_by_activity(self) -> dict[str, AIActAssessmentResult]:
        with get_connection(self._database_url) as conn:
            rows = conn.execute(
                """
                SELECT activity_id, payload_json
                FROM rat_ai_act_assessments
                ORDER BY evaluated_at_utc DESC, rowid DESC
                """
            ).fetchall()
        latest: dict[str, AIActAssessmentResult] = {}
        for row in rows:
            act_id = row["activity_id"]
            if act_id not in latest:
                latest[act_id] = AIActAssessmentResult.model_validate_json(row["payload_json"])
        return latest
