from abc import ABC, abstractmethod

from backend.core.database import get_connection, resolve_sqlite_target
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
