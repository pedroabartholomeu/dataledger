from abc import ABC, abstractmethod

from backend.core.database import get_connection, resolve_sqlite_target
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
