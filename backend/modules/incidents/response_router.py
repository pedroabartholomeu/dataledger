from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.exporters import build_audit_json_payload
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.incidents.art34_exemption import (
    ART34_EXEMPTION_RULES_VERSION,
    Art34DecisionRequest,
    Art34ExemptionInput,
    evaluate_art34_exemption,
)
from backend.modules.incidents.notification_mapper import (
    NOTIFICATION_MAPPER_VERSION,
    build_notification_blocks,
    build_notification_blocks_pdf,
    render_notification_blocks_markdown,
)
from backend.modules.incidents.repository import IncidentRepository
from backend.modules.incidents.risk import compute_enisa_risk
from backend.modules.incidents.router import get_incident_repository
from backend.modules.incidents.rules import evaluate_regulatory_deadlines

router = APIRouter(prefix="/api/v1/incidents", tags=["Exencion Art. 34 y Notificacion AEPD/INCIBE"])


@router.post("/tickets/{incident_id}/art34-exemption", status_code=201)
def create_art34_exemption(
    incident_id: str,
    body: Art34ExemptionInput,
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    ticket = inc_repo.get_by_id(incident_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket de incidente no encontrado")
    result = evaluate_art34_exemption(ticket, body)
    inc_repo.add_art34_exemption(result)
    record_ledger_event(
        ledger_repo,
        module="incidents",
        action="incident.art34_exemption_evaluated",
        entity_id=incident_id,
        actor="dpo",
        payload_summary={
            "eval_id": result.eval_id,
            "outcome": result.outcome,
            "availability_impact_warning": result.availability_impact_warning,
        },
    )
    return {"status": "recorded", "exemption": result.model_dump(mode="json")}


@router.get("/tickets/{incident_id}/art34-exemption")
def list_art34_exemptions(
    incident_id: str,
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
):
    if inc_repo.get_by_id(incident_id) is None:
        raise HTTPException(status_code=404, detail="Ticket de incidente no encontrado")
    items = inc_repo.list_art34_exemptions(incident_id)
    return build_audit_json_payload(
        "incidents_art34",
        ART34_EXEMPTION_RULES_VERSION,
        [item.model_dump(mode="json") for item in items],
    )


@router.post("/tickets/{incident_id}/art34-exemption/{eval_id}/decision")
def decide_art34_exemption(
    incident_id: str,
    eval_id: str,
    body: Art34DecisionRequest,
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if inc_repo.get_by_id(incident_id) is None:
        raise HTTPException(status_code=404, detail="Ticket de incidente no encontrado")
    existing = inc_repo.get_art34_exemption_by_id(eval_id)
    if existing is None or existing.incident_id != incident_id:
        raise HTTPException(status_code=404, detail="Evaluación Art. 34 no encontrada")
    updated = existing.model_copy(
        update={
            "dpo_decision": body.dpo_decision,
            "dpo_rationale": body.dpo_rationale.strip() or None,
            "decided_by": body.decided_by.strip(),
            "decided_at_utc": datetime.now(UTC),
        }
    )
    inc_repo.update_art34_decision(updated)
    record_ledger_event(
        ledger_repo,
        module="incidents",
        action="incident.art34_decision_recorded",
        entity_id=incident_id,
        actor=body.decided_by.strip(),
        payload_summary={"eval_id": eval_id, "dpo_decision": body.dpo_decision},
    )
    return {"status": "updated", "exemption": updated.model_dump(mode="json")}


@router.get("/tickets/{incident_id}/notification-blocks")
def get_notification_blocks(
    incident_id: str,
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["json", "md", "pdf"], Query(alias="format")] = "json",
    preview: bool = False,
):
    ticket = inc_repo.get_by_id(incident_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket de incidente no encontrado")
    risk = compute_enisa_risk(ticket)
    deadlines = evaluate_regulatory_deadlines(ticket, risk)
    exemptions = inc_repo.list_art34_exemptions(incident_id)
    latest_art34 = exemptions[0] if exemptions else None
    data = build_notification_blocks(ticket, risk, deadlines, latest_art34)

    if not preview:
        record_ledger_event(
            ledger_repo,
            module="incidents",
            action="incident.notification_blocks_exported",
            entity_id=incident_id,
            actor="dpo",
            payload_summary={"format": export_format},
        )

    if export_format == "md":
        return Response(
            content=render_notification_blocks_markdown(data),
            media_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="notificacion_{incident_id}.md"'
            },
        )
    if export_format == "pdf":
        pdf_bytes = build_notification_blocks_pdf(data, manager.get_active_workspace())
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="notificacion_{incident_id}.pdf"'
            },
        )
    return build_audit_json_payload("notification_blocks", NOTIFICATION_MAPPER_VERSION, data)
