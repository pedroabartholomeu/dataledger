from abc import ABC, abstractmethod

from backend.core.database import get_connection, resolve_sqlite_target
from backend.modules.incidents.art34_exemption import Art34ExemptionResult
from backend.modules.incidents.models import IncidentDecisionRecord, SecurityIncidentTicket


class IncidentRepository(ABC):
    @abstractmethod
    def init_schema(self) -> None:
        pass

    @abstractmethod
    def upsert(self, ticket: SecurityIncidentTicket) -> None:
        pass

    @abstractmethod
    def list_all(self) -> list[SecurityIncidentTicket]:
        pass

    @abstractmethod
    def get_by_id(self, incident_id: str) -> SecurityIncidentTicket | None:
        pass

    @abstractmethod
    def delete(self, incident_id: str) -> bool:
        pass

    @abstractmethod
    def add_decision(self, decision: IncidentDecisionRecord) -> None:
        pass

    @abstractmethod
    def list_decisions(self, incident_id: str) -> list[IncidentDecisionRecord]:
        pass

    @abstractmethod
    def add_art34_exemption(self, result: Art34ExemptionResult) -> None:
        pass

    @abstractmethod
    def list_art34_exemptions(self, incident_id: str) -> list[Art34ExemptionResult]:
        pass

    @abstractmethod
    def get_art34_exemption_by_id(self, eval_id: str) -> Art34ExemptionResult | None:
        pass

    @abstractmethod
    def update_art34_decision(self, result: Art34ExemptionResult) -> None:
        pass


class SQLiteIncidentRepository(IncidentRepository):
    def __init__(self, database_url: str | None = None) -> None:
        if database_url is not None:
            resolve_sqlite_target(database_url)
        self._database_url = database_url

    def init_schema(self) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS incidents_tickets (
                    incident_id TEXT PRIMARY KEY,
                    detected_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS incidents_decisions (
                    decision_id TEXT PRIMARY KEY,
                    incident_id TEXT NOT NULL,
                    decided_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY(incident_id) REFERENCES incidents_tickets(incident_id) ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS incident_art34_exemptions (
                    eval_id TEXT PRIMARY KEY,
                    incident_id TEXT NOT NULL,
                    evaluated_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY(incident_id) REFERENCES incidents_tickets(incident_id) ON DELETE CASCADE
                )
                """
            )
            conn.commit()

    def upsert(self, ticket: SecurityIncidentTicket) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                INSERT INTO incidents_tickets (incident_id, detected_at_utc, payload_json)
                VALUES (?, ?, ?)
                ON CONFLICT(incident_id) DO UPDATE SET
                    detected_at_utc = excluded.detected_at_utc,
                    payload_json = excluded.payload_json
                """,
                (ticket.incident_id, ticket.detected_at_utc.isoformat(), ticket.model_dump_json()),
            )
            conn.commit()

    def list_all(self) -> list[SecurityIncidentTicket]:
        with get_connection(self._database_url) as conn:
            rows = conn.execute(
                "SELECT payload_json FROM incidents_tickets ORDER BY detected_at_utc DESC, rowid DESC"
            ).fetchall()
        return [SecurityIncidentTicket.model_validate_json(row["payload_json"]) for row in rows]

    def get_by_id(self, incident_id: str) -> SecurityIncidentTicket | None:
        with get_connection(self._database_url) as conn:
            row = conn.execute(
                "SELECT payload_json FROM incidents_tickets WHERE incident_id = ?",
                (incident_id,),
            ).fetchone()
        if not row:
            return None
        return SecurityIncidentTicket.model_validate_json(row["payload_json"])

    def delete(self, incident_id: str) -> bool:
        with get_connection(self._database_url) as conn:
            cursor = conn.execute(
                "DELETE FROM incidents_tickets WHERE incident_id = ?",
                (incident_id,),
            )
            conn.commit()
            return cursor.rowcount > 0

    def add_decision(self, decision: IncidentDecisionRecord) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                INSERT INTO incidents_decisions (decision_id, incident_id, decided_at_utc, payload_json)
                VALUES (?, ?, ?, ?)
                """,
                (
                    decision.decision_id,
                    decision.incident_id,
                    decision.decided_at_utc.isoformat(),
                    decision.model_dump_json(),
                ),
            )
            conn.commit()

    def list_decisions(self, incident_id: str) -> list[IncidentDecisionRecord]:
        with get_connection(self._database_url) as conn:
            rows = conn.execute(
                """
                SELECT payload_json
                FROM incidents_decisions
                WHERE incident_id = ?
                ORDER BY decided_at_utc ASC, rowid ASC
                """,
                (incident_id,),
            ).fetchall()
        return [IncidentDecisionRecord.model_validate_json(row["payload_json"]) for row in rows]

    def add_art34_exemption(self, result: Art34ExemptionResult) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                """
                INSERT INTO incident_art34_exemptions (
                    eval_id, incident_id, evaluated_at_utc, payload_json
                ) VALUES (?, ?, ?, ?)
                """,
                (
                    result.eval_id,
                    result.incident_id,
                    result.evaluated_at_utc.isoformat(),
                    result.model_dump_json(),
                ),
            )
            conn.commit()

    def list_art34_exemptions(self, incident_id: str) -> list[Art34ExemptionResult]:
        with get_connection(self._database_url) as conn:
            rows = conn.execute(
                """
                SELECT payload_json
                FROM incident_art34_exemptions
                WHERE incident_id = ?
                ORDER BY evaluated_at_utc DESC, rowid DESC
                """,
                (incident_id,),
            ).fetchall()
        return [Art34ExemptionResult.model_validate_json(row["payload_json"]) for row in rows]

    def get_art34_exemption_by_id(self, eval_id: str) -> Art34ExemptionResult | None:
        with get_connection(self._database_url) as conn:
            row = conn.execute(
                "SELECT payload_json FROM incident_art34_exemptions WHERE eval_id = ?",
                (eval_id,),
            ).fetchone()
        if not row:
            return None
        return Art34ExemptionResult.model_validate_json(row["payload_json"])

    def update_art34_decision(self, result: Art34ExemptionResult) -> None:
        with get_connection(self._database_url) as conn:
            conn.execute(
                "UPDATE incident_art34_exemptions SET payload_json = ? WHERE eval_id = ?",
                (result.model_dump_json(), result.eval_id),
            )
            conn.commit()
