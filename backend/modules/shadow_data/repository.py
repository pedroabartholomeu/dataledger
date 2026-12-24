from abc import ABC, abstractmethod

from backend.core.database import get_connection, resolve_sqlite_target
from backend.modules.shadow_data.models import ShadowDataScanRecord


class ShadowDataRepository(ABC):
    @abstractmethod
    def init_schema(self) -> None:
        pass

    @abstractmethod
    def save(self, record: ShadowDataScanRecord) -> None:
        pass

    @abstractmethod
    def list_all(self) -> list[ShadowDataScanRecord]:
        pass

    @abstractmethod
    def get_by_id(self, scan_id: str) -> ShadowDataScanRecord | None:
        pass

    @abstractmethod
    def update_disposition(
        self,
        scan_id: str,
        dpo_disposition: str,
        reviewed_by: str,
        review_note: str,
    ) -> ShadowDataScanRecord | None:
        pass


class SQLiteShadowDataRepository(ShadowDataRepository):
    def __init__(self, database_url: str | None = None) -> None:
        if database_url is not None:
            resolve_sqlite_target(database_url)
        self._database_url = database_url

    def init_schema(self) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS shadow_data_scans (
                    scan_id TEXT PRIMARY KEY,
                    scanned_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save(self, record: ShadowDataScanRecord) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                INSERT INTO shadow_data_scans (scan_id, scanned_at_utc, payload_json)
                VALUES (?, ?, ?)
                ON CONFLICT(scan_id) DO UPDATE SET payload_json = excluded.payload_json
                """,
                (record.scan_id, record.scanned_at_utc.isoformat(), record.model_dump_json()),
            )
            conn.commit()

    def list_all(self) -> list[ShadowDataScanRecord]:
        with get_connection(self._database_url) as conn:
            rows = conn.execute(
                "SELECT payload_json FROM shadow_data_scans ORDER BY scanned_at_utc DESC, rowid DESC"
            ).fetchall()
        return [ShadowDataScanRecord.model_validate_json(row["payload_json"]) for row in rows]

    def get_by_id(self, scan_id: str) -> ShadowDataScanRecord | None:
        with get_connection(self._database_url) as conn:
            row = conn.execute(
                "SELECT payload_json FROM shadow_data_scans WHERE scan_id = ?",
                (scan_id,),
            ).fetchone()
        if not row:
            return None
        return ShadowDataScanRecord.model_validate_json(row["payload_json"])

    def update_disposition(
        self,
        scan_id: str,
        dpo_disposition: str,
        reviewed_by: str,
        review_note: str,
    ) -> ShadowDataScanRecord | None:
        existing = self.get_by_id(scan_id)
        if existing is None:
            return None
        updated = existing.model_copy(
            update={
                "dpo_disposition": dpo_disposition,
                "reviewed_by": reviewed_by,
                "review_note": review_note,
            }
        )
        self.save(updated)
        return updated
