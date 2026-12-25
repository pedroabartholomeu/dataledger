from typing import Annotated, Any, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.ai_client import LocalAIClient
from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.config import settings
from backend.core.exporters import (
    build_audit_json_payload,
    export_incident_to_csv,
    export_incident_to_markdown,
    export_to_json_str,
)
from backend.core.logging_config import get_logger
from backend.core.pdf_reports import build_incident_pdf
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.incidents.models import IncidentDecisionRecord, SecurityIncidentTicket
from backend.modules.incidents.repository import IncidentRepository, SQLiteIncidentRepository
from backend.modules.incidents.risk import compute_enisa_risk
from backend.modules.incidents.rules import (
    INCIDENT_RULES_VERSION,
    build_deterministic_executive_draft,
    evaluate_rat_cross_checks,
    evaluate_regulatory_deadlines,
)
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.router import get_rat_repository

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/incidents", tags=["Triaje SOC ↔ DPO (RGPD + NIS2)"])


def get_incident_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> IncidentRepository:
    repo = SQLiteIncidentRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


def _evaluate_bundle(
    ticket: SecurityIncidentTicket,
    rat_repo: RATRepository,
    inc_repo: IncidentRepository,
    include_decisions: bool = False,
) -> dict[str, Any]:
    risk = compute_enisa_risk(ticket)
    deadlines = evaluate_regulatory_deadlines(ticket, risk)
    rat_checks = evaluate_rat_cross_checks(ticket, rat_repo.list_all())
    exemptions = inc_repo.list_art34_exemptions(ticket.incident_id)
    bundle: dict[str, Any] = {
        "ticket": ticket.model_dump(mode="json"),
        "risk_breakdown": risk.model_dump(mode="json"),
        "deadlines": [d.model_dump(mode="json") for d in deadlines],
        "rat_cross_checks": [c.model_dump(mode="json") for c in rat_checks],
        "latest_art34_exemption": exemptions[0].model_dump(mode="json") if exemptions else None,
    }
    if include_decisions:
        decisions = inc_repo.list_decisions(ticket.incident_id)
        bundle["decisions"] = [d.model_dump(mode="json") for d in decisions]
        bundle["art34_exemptions"] = [e.model_dump(mode="json") for e in exemptions]
    return bundle


@router.post("/tickets")
def upsert_incident_ticket(
    ticket: SecurityIncidentTicket,
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    inc_repo.upsert(ticket)
    evaluated = _evaluate_bundle(ticket, rat_repo, inc_repo, include_decisions=False)
    record_ledger_event(
        ledger_repo,
        module="incidents",
        action="incident.saved",
        entity_id=ticket.incident_id,
        actor="soc",
        payload_summary={
            "risk_level": evaluated["risk_breakdown"]["risk_level"],
            "clocks_count": len(evaluated["deadlines"]),
        },
    )
    logger.info(
        "incident_ticket_saved incident_id=%s risk=%s clocks=%d",
        ticket.incident_id,
        evaluated["risk_breakdown"]["risk_level"],
        len(evaluated["deadlines"]),
    )
    return {"status": "saved", **evaluated}


@router.get("/tickets")
def list_incident_tickets(
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    tickets = inc_repo.list_all()
    results = [_evaluate_bundle(t, rat_repo, inc_repo, include_decisions=False) for t in tickets]
    return build_audit_json_payload("incidents", INCIDENT_RULES_VERSION, results)


@router.get("/tickets/{incident_id}")
def get_incident_ticket(
    incident_id: str,
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    ticket = inc_repo.get_by_id(incident_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket de incidente no encontrado")
    evaluated = _evaluate_bundle(ticket, rat_repo, inc_repo, include_decisions=True)
    return build_audit_json_payload("incidents", INCIDENT_RULES_VERSION, evaluated)


@router.delete("/tickets/{incident_id}")
def delete_incident_ticket(
    incident_id: str,
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if not inc_repo.delete(incident_id):
        raise HTTPException(status_code=404, detail="Ticket de incidente no encontrado")
    record_ledger_event(
        ledger_repo,
        module="incidents",
        action="incident.deleted",
        entity_id=incident_id,
        actor="dpo",
        payload_summary={"deleted": True},
    )
    return {"status": "deleted", "incident_id": incident_id}


@router.post("/tickets/{incident_id}/decisions", status_code=201)
def add_incident_decision(
    incident_id: str,
    decision: IncidentDecisionRecord,
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if inc_repo.get_by_id(incident_id) is None:
        raise HTTPException(status_code=404, detail="Ticket de incidente no encontrado")
    if decision.incident_id != incident_id:
        raise HTTPException(
            status_code=422,
            detail="El incident_id de la decisión no coincide con la ruta",
        )
    inc_repo.add_decision(decision)
    record_ledger_event(
        ledger_repo,
        module="incidents",
        action="incident.decision_recorded",
        entity_id=incident_id,
        actor=decision.role,
        payload_summary={
            "decision_id": decision.decision_id,
            "notify_aepd": decision.notify_aepd,
            "notify_csirt_nis2": decision.notify_csirt_nis2,
            "notify_data_subjects": decision.notify_data_subjects,
        },
    )
    logger.info(
        "incident_decision_recorded incident_id=%s role=%s notify_aepd=%s notify_csirt=%s",
        incident_id,
        decision.role,
        decision.notify_aepd,
        decision.notify_csirt_nis2,
    )
    return {"status": "recorded", "decision": decision.model_dump(mode="json")}


@router.get("/tickets/{incident_id}/export")
def export_incident(
    incident_id: str,
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["csv", "markdown", "json", "pdf"], Query(alias="format")] = "markdown",
) -> Response:
    ticket = inc_repo.get_by_id(incident_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket de incidente no encontrado")
    evaluated = _evaluate_bundle(ticket, rat_repo, inc_repo, include_decisions=True)

    if export_format == "pdf":
        pdf_bytes = build_incident_pdf(
            evaluated, manager.get_active_workspace(), INCIDENT_RULES_VERSION
        )
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="incident_{incident_id}.pdf"'},
        )

    if export_format == "csv":
        return Response(
            content=export_incident_to_csv(evaluated),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="incident_{incident_id}.csv"'},
        )

    if export_format == "json":
        return Response(
            content=export_to_json_str("incidents", INCIDENT_RULES_VERSION, evaluated),
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="incident_{incident_id}.json"'},
        )

    return Response(
        content=export_incident_to_markdown(evaluated),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="incident_{incident_id}.md"'},
    )


@router.post("/tickets/{incident_id}/draft-summary")
async def generate_incident_draft_summary(
    incident_id: str,
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    ticket = inc_repo.get_by_id(incident_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket de incidente no encontrado")

    risk = compute_enisa_risk(ticket)
    deadlines = evaluate_regulatory_deadlines(ticket, risk)
    rat_checks = evaluate_rat_cross_checks(ticket, rat_repo.list_all())
    deterministic_draft = build_deterministic_executive_draft(ticket, risk, deadlines, rat_checks)

    if settings.ollama_enabled:
        client = LocalAIClient()
        if await client.is_available():
            try:
                system_prompt = (
                    "Redacta un resumen ejecutivo breve para Dirección/DPO basado exclusivamente "
                    "en los datos deterministas proporcionados. No alteres niveles de riesgo ni plazos."
                )
                ai_draft = await client.generate_draft(system_prompt, deterministic_draft)
                if ai_draft:
                    return {
                        "incident_id": incident_id,
                        "source": "local_ollama",
                        "draft": ai_draft,
                        "requires_human_review": True,
                    }
            except (httpx.HTTPError, OSError):
                logger.info("Fallo Ollama local para borrador; usando fallback determinista.")

    return {
        "incident_id": incident_id,
        "source": "deterministic_fallback",
        "draft": deterministic_draft,
        "requires_human_review": True,
    }
