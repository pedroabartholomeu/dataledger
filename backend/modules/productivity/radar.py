from datetime import UTC, date, datetime, timedelta
from typing import Literal

from pydantic import BaseModel

from backend.core.dates import add_calendar_months
from backend.modules.capa.models import CAPAAction
from backend.modules.dsar_ops.models import DSARRequest
from backend.modules.dsar_ops.rules import CLOSED_STATUSES, evaluate_dsar_request
from backend.modules.incidents.models import SecurityIncidentTicket
from backend.modules.incidents.risk import compute_enisa_risk
from backend.modules.incidents.rules import evaluate_regulatory_deadlines
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.retention.models import RetentionScheduleRecord
from backend.modules.training.models import TrainingSessionRecord
from backend.modules.vendors.models import VendorProcessor

RadarSource = Literal["dsar", "incidents", "retention", "training", "vendors", "capa"]


class DeadlineRadarItem(BaseModel):
    item_id: str
    source: RadarSource
    entity_id: str
    title: str
    due_date: date
    days_remaining: int
    severity: Literal["overdue", "urgent", "upcoming"]
    target_route: str
    legal_ref: str = ""


def _severity(days_remaining: int) -> Literal["overdue", "urgent", "upcoming"]:
    if days_remaining < 0:
        return "overdue"
    if days_remaining <= 7:
        return "urgent"
    return "upcoming"


def _parse_iso_date(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        return None


def collect_deadline_radar(
    *,
    dsar_requests: list[DSARRequest],
    rat_activities: list[TreatmentActivity],
    incident_tickets: list[SecurityIncidentTicket],
    retention_by_activity: dict[str, RetentionScheduleRecord],
    training_sessions: list[TrainingSessionRecord],
    vendors: list[VendorProcessor],
    capa_actions: list[CAPAAction],
    horizon_days: int = 30,
    reference_date: date | None = None,
) -> list[DeadlineRadarItem]:
    """Agrega cronológicamente todos los plazos vencidos o próximos (<= horizon_days)."""
    today = reference_date or date.today()
    items: list[DeadlineRadarItem] = []

    # 1. DSAR / ARSOPOL abiertas
    for req in dsar_requests:
        if req.status in CLOSED_STATUSES:
            continue
        ev, _ = evaluate_dsar_request(req, rat_activities, reference_date=today)
        due = ev.effective_due_date
        delta = (due - today).days
        if delta <= horizon_days:
            items.append(
                DeadlineRadarItem(
                    item_id=f"dsar-{req.request_id}",
                    source="dsar",
                    entity_id=req.request_id,
                    title=f"DSAR {req.right_type.value.upper()} ({req.requester_ref})",
                    due_date=due,
                    days_remaining=delta,
                    severity=_severity(delta),
                    target_route="dsar",
                    legal_ref="Art. 12.3 RGPD",
                )
            )

    # 2. Incidentes SOC <-> DPO (relojes 24h NIS2 / 72h AEPD)
    for inc in incident_tickets:
        clocks = evaluate_regulatory_deadlines(inc, compute_enisa_risk(inc))
        for clk in clocks:
            if not clk.applies or clk.due_at_utc is None or clk.status in {"submitted", "exempted", "not_applicable"}:
                continue
            due = clk.due_at_utc.date()
            delta = (due - today).days
            if delta <= horizon_days:
                items.append(
                    DeadlineRadarItem(
                        item_id=f"inc-{inc.incident_id}-{clk.clock_id}",
                        source="incidents",
                        entity_id=inc.incident_id,
                        title=f"{inc.incident_id} — {clk.obligation_name}",
                        due_date=due,
                        days_remaining=delta,
                        severity=_severity(delta),
                        target_route="incidents",
                        legal_ref="Arts. 33-34 RGPD / NIS2 Art. 23",
                    )
                )

    # 3. Retención y Bloqueo Art. 32 LOPDGDD
    for act_id, sch in retention_by_activity.items():
        if sch.lifecycle_state == "active":
            due = _parse_iso_date(sch.next_block_review_utc)
            if due is not None:
                delta = (due - today).days
                if delta <= horizon_days:
                    items.append(
                        DeadlineRadarItem(
                            item_id=f"ret-blk-{act_id}",
                            source="retention",
                            entity_id=act_id,
                            title=f"Revisión de bloqueo {act_id}",
                            due_date=due,
                            days_remaining=delta,
                            severity=_severity(delta),
                            target_route="retention",
                            legal_ref="Art. 32 LOPDGDD",
                        )
                    )
        elif sch.lifecycle_state == "blocked_art32":
            due = _parse_iso_date(sch.scheduled_deletion_utc)
            if due is not None:
                delta = (due - today).days
                if delta <= horizon_days:
                    items.append(
                        DeadlineRadarItem(
                            item_id=f"ret-del-{act_id}",
                            source="retention",
                            entity_id=act_id,
                            title=f"Supresión definitiva {act_id}",
                            due_date=due,
                            days_remaining=delta,
                            severity=_severity(delta),
                            target_route="retention",
                            legal_ref="Art. 32 LOPDGDD",
                        )
                    )

    # 4. Renovaciones Formación Art. 39.1.b
    for sess in training_sessions:
        due = _parse_iso_date(sess.next_renewal_utc)
        if due is not None:
            delta = (due - today).days
            if delta <= horizon_days:
                items.append(
                    DeadlineRadarItem(
                        item_id=f"trn-{sess.session_id}",
                        source="training",
                        entity_id=sess.session_id,
                        title=f"Renovar formación: {sess.title}",
                        due_date=due,
                        days_remaining=delta,
                        severity=_severity(delta),
                        target_route="training",
                        legal_ref="Art. 39.1.b RGPD",
                    )
                )

    # 5. Revisiones periódicas Proveedores Art. 28
    for vnd in vendors:
        due = add_calendar_months(vnd.last_assessed_at, vnd.dpa_review_cycle_months)
        delta = (due - today).days
        if delta <= horizon_days:
            items.append(
                DeadlineRadarItem(
                    item_id=f"vnd-{vnd.id}",
                    source="vendors",
                    entity_id=vnd.id,
                    title=f"Revisión periódica DPA: {vnd.name}",
                    due_date=due,
                    days_remaining=delta,
                    severity=_severity(delta),
                    target_route="vendors",
                    legal_ref="Art. 28 RGPD",
                )
            )

    # 6. Planes CAPA abiertos / en curso
    for action in capa_actions:
        if action.status == "verified_closed":
            continue
        due = _parse_iso_date(action.due_date_utc)
        if due is not None:
            delta = (due - today).days
            if delta <= horizon_days:
                items.append(
                    DeadlineRadarItem(
                        item_id=f"capa-{action.capa_id}",
                        source="capa",
                        entity_id=action.capa_id,
                        title=f"CAPA {action.capa_id}: {action.title}",
                        due_date=due,
                        days_remaining=delta,
                        severity=_severity(delta),
                        target_route="capa",
                        legal_ref="Art. 5.2 RGPD",
                    )
                )

    items.sort(key=lambda i: (i.days_remaining, i.item_id))
    return items


def _ics_escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r", "")
        .replace("\n", "\\n")
    )


def export_radar_to_ics(items: list[DeadlineRadarItem], workspace_name: str) -> str:
    """Genera un archivo iCalendar RFC 5545 (.ics) sin PII real."""
    dtstamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//DataLedger//Radar de Vencimientos//ES",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_ics_escape(f'DataLedger - {workspace_name}')}",
    ]
    for item in items:
        start_str = item.due_date.strftime("%Y%m%d")
        end_str = (item.due_date + timedelta(days=1)).strftime("%Y%m%d")
        desc = f"Entidad: {item.entity_id} | Marco: {item.legal_ref} | Modulo: {item.target_route}"
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{item.item_id}@dataledger.local",
            f"DTSTAMP:{dtstamp}",
            f"DTSTART;VALUE=DATE:{start_str}",
            f"DTEND;VALUE=DATE:{end_str}",
            f"SUMMARY:{_ics_escape(item.title)}",
            f"DESCRIPTION:{_ics_escape(desc)}",
            f"CATEGORIES:{item.source.upper()}",
            "END:VEVENT",
        ])
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
