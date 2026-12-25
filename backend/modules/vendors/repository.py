from abc import ABC, abstractmethod

from backend.core.database import get_connection, resolve_sqlite_target
from backend.modules.vendors.models import VendorAssessmentEvent, VendorProcessor
from backend.modules.vendors.security_posture import VendorSecurityPostureRecord
from backend.modules.vendors.tia import TIAAssessmentResult


class VendorRepository(ABC):
    @abstractmethod
    def init_schema(self) -> None:
        pass

    @abstractmethod
    def upsert(self, vendor: VendorProcessor) -> None:
        pass

    @abstractmethod
    def list_all(self) -> list[VendorProcessor]:
        pass

    @abstractmethod
    def get_by_id(self, vendor_id: str) -> VendorProcessor | None:
        pass

    @abstractmethod
    def delete(self, vendor_id: str) -> bool:
        pass

    @abstractmethod
    def add_event(self, event: VendorAssessmentEvent) -> None:
        pass

    @abstractmethod
    def list_events(self, vendor_id: str) -> list[VendorAssessmentEvent]:
        pass

    @abstractmethod
    def add_tia_assessment(self, tia: TIAAssessmentResult) -> None:
        pass

    @abstractmethod
    def list_tia_assessments(self, vendor_id: str) -> list[TIAAssessmentResult]:
        pass

    @abstractmethod
    def get_tia_by_id(self, tia_id: str) -> TIAAssessmentResult | None:
        pass

    @abstractmethod
    def update_tia_decision(self, tia: TIAAssessmentResult) -> None:
        pass

    @abstractmethod
    def list_latest_tia_by_vendor(self) -> dict[str, TIAAssessmentResult]:
        pass

    @abstractmethod
    def upsert_security_posture(self, posture: VendorSecurityPostureRecord) -> None:
        pass

    @abstractmethod
    def get_security_posture(self, vendor_id: str) -> VendorSecurityPostureRecord | None:
        pass

    @abstractmethod
    def list_security_postures(self) -> dict[str, VendorSecurityPostureRecord]:
        pass


class SQLiteVendorRepository(VendorRepository):
    def __init__(self, database_url: str | None = None) -> None:
        if database_url is not None:
            resolve_sqlite_target(database_url)
        self._database_url = database_url

    def init_schema(self) -> None:
        conn = get_connection(self._database_url)
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS vendor_processors (
                    id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS vendor_events (
                    event_id TEXT PRIMARY KEY,
                    vendor_id TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY(vendor_id) REFERENCES vendor_processors(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS vendor_tia_assessments (
                    tia_id TEXT PRIMARY KEY,
                    vendor_id TEXT NOT NULL,
                    evaluated_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY(vendor_id) REFERENCES vendor_processors(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS vendor_security_posture (
                    vendor_id TEXT PRIMARY KEY,
                    updated_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY(vendor_id) REFERENCES vendor_processors(id) ON DELETE CASCADE
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def upsert(self, vendor: VendorProcessor) -> None:
        payload = vendor.model_dump_json()
        conn = get_connection(self._database_url)
        try:
            conn.execute(
                """
                INSERT INTO vendor_processors (id, payload_json)
                VALUES (?, ?)
                ON CONFLICT(id) DO UPDATE SET payload_json = excluded.payload_json
                """,
                (vendor.id, payload),
            )
            conn.commit()
        finally:
            conn.close()

    def list_all(self) -> list[VendorProcessor]:
        conn = get_connection(self._database_url)
        try:
            rows = conn.execute(
                "SELECT payload_json FROM vendor_processors ORDER BY id ASC"
            ).fetchall()
        finally:
            conn.close()
        return [VendorProcessor.model_validate_json(row["payload_json"]) for row in rows]

    def get_by_id(self, vendor_id: str) -> VendorProcessor | None:
        conn = get_connection(self._database_url)
        try:
            row = conn.execute(
                "SELECT payload_json FROM vendor_processors WHERE id = ?",
                (vendor_id,),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        return VendorProcessor.model_validate_json(row["payload_json"])

    def delete(self, vendor_id: str) -> bool:
        conn = get_connection(self._database_url)
        try:
            cursor = conn.execute("DELETE FROM vendor_processors WHERE id = ?", (vendor_id,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def add_event(self, event: VendorAssessmentEvent) -> None:
        payload = event.model_dump_json()
        conn = get_connection(self._database_url)
        try:
            conn.execute(
                """
                INSERT INTO vendor_events (event_id, vendor_id, created_at_utc, payload_json)
                VALUES (?, ?, ?, ?)
                """,
                (event.event_id, event.vendor_id, event.created_at_utc.isoformat(), payload),
            )
            conn.commit()
        finally:
            conn.close()

    def list_events(self, vendor_id: str) -> list[VendorAssessmentEvent]:
        conn = get_connection(self._database_url)
        try:
            rows = conn.execute(
                """
                SELECT payload_json FROM vendor_events
                WHERE vendor_id = ?
                ORDER BY created_at_utc DESC
                """,
                (vendor_id,),
            ).fetchall()
        finally:
            conn.close()
        return [VendorAssessmentEvent.model_validate_json(row["payload_json"]) for row in rows]

    def add_tia_assessment(self, tia: TIAAssessmentResult) -> None:
        payload = tia.model_dump_json()
        conn = get_connection(self._database_url)
        try:
            conn.execute(
                """
                INSERT INTO vendor_tia_assessments (tia_id, vendor_id, evaluated_at_utc, payload_json)
                VALUES (?, ?, ?, ?)
                """,
                (tia.tia_id, tia.vendor_id, tia.evaluated_at_utc.isoformat(), payload),
            )
            conn.commit()
        finally:
            conn.close()

    def list_tia_assessments(self, vendor_id: str) -> list[TIAAssessmentResult]:
        conn = get_connection(self._database_url)
        try:
            rows = conn.execute(
                """
                SELECT payload_json FROM vendor_tia_assessments
                WHERE vendor_id = ?
                ORDER BY evaluated_at_utc DESC, tia_id DESC
                """,
                (vendor_id,),
            ).fetchall()
        finally:
            conn.close()
        return [TIAAssessmentResult.model_validate_json(row["payload_json"]) for row in rows]

    def get_tia_by_id(self, tia_id: str) -> TIAAssessmentResult | None:
        conn = get_connection(self._database_url)
        try:
            row = conn.execute(
                "SELECT payload_json FROM vendor_tia_assessments WHERE tia_id = ?",
                (tia_id,),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        return TIAAssessmentResult.model_validate_json(row["payload_json"])

    def update_tia_decision(self, tia: TIAAssessmentResult) -> None:
        payload = tia.model_dump_json()
        conn = get_connection(self._database_url)
        try:
            conn.execute(
                "UPDATE vendor_tia_assessments SET payload_json = ? WHERE tia_id = ?",
                (payload, tia.tia_id),
            )
            conn.commit()
        finally:
            conn.close()

    def list_latest_tia_by_vendor(self) -> dict[str, TIAAssessmentResult]:
        conn = get_connection(self._database_url)
        try:
            rows = conn.execute(
                """
                SELECT vendor_id, payload_json FROM vendor_tia_assessments
                ORDER BY evaluated_at_utc DESC, tia_id DESC
                """
            ).fetchall()
        finally:
            conn.close()
        latest: dict[str, TIAAssessmentResult] = {}
        for row in rows:
            vid = row["vendor_id"]
            if vid not in latest:
                latest[vid] = TIAAssessmentResult.model_validate_json(row["payload_json"])
        return latest

    def upsert_security_posture(self, posture: VendorSecurityPostureRecord) -> None:
        conn = get_connection(self._database_url)
        try:
            conn.execute(
                """
                INSERT INTO vendor_security_posture (vendor_id, updated_at_utc, payload_json)
                VALUES (?, ?, ?)
                ON CONFLICT(vendor_id) DO UPDATE SET
                    updated_at_utc = excluded.updated_at_utc,
                    payload_json = excluded.payload_json
                """,
                (posture.vendor_id, posture.updated_at_utc.isoformat(), posture.model_dump_json()),
            )
            conn.commit()
        finally:
            conn.close()

    def get_security_posture(self, vendor_id: str) -> VendorSecurityPostureRecord | None:
        conn = get_connection(self._database_url)
        try:
            row = conn.execute(
                "SELECT payload_json FROM vendor_security_posture WHERE vendor_id = ?",
                (vendor_id,),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        return VendorSecurityPostureRecord.model_validate_json(row["payload_json"])

    def list_security_postures(self) -> dict[str, VendorSecurityPostureRecord]:
        conn = get_connection(self._database_url)
        try:
            rows = conn.execute(
                "SELECT vendor_id, payload_json FROM vendor_security_posture"
            ).fetchall()
        finally:
            conn.close()
        return {
            row["vendor_id"]: VendorSecurityPostureRecord.model_validate_json(row["payload_json"])
            for row in rows
        }
