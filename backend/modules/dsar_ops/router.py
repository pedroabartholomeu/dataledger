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
from backend.core.exporters import build_audit_json_payload, export_to_json_str
from backend.core.logging_config import get_logger
from backend.core.pdf_reports import build_dsar_pdf, build_executive_analytics_pdf
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.capa.repository import SQLiteCAPARepository
from backend.modules.capa.router import get_capa_repository
from backend.modules.crosswalk.rules import evaluate_compliance_crosswalk
from backend.modules.dpo_opinions.repository import SQLiteDPOOpinionRepository
from backend.modules.dpo_opinions.router import get_dpo_opinion_repository
from backend.modules.dsar_ops.analytics import compute_privacy_ops_kpis
from backend.modules.dsar_ops.exporters import (
    export_analytics_to_csv,
    export_analytics_to_markdown,
    export_dsar_request_to_csv,
    export_dsar_request_to_markdown,
)
from backend.modules.dsar_ops.models import DSAREventRecord, DSARRequest
from backend.modules.dsar_ops.repository import DSARRepository, SQLiteDSARRepository
from backend.modules.dsar_ops.response_templates import (
    DSARResponseTemplateType,
    build_dsar_response_document,
    build_dsar_response_pdf,
)
from backend.modules.dsar_ops.rules import (
    DSAR_RULES_VERSION,
    build_deterministic_dsar_draft,
    evaluate_dsar_request,
)
from backend.modules.incidents.repository import IncidentRepository
from backend.modules.incidents.router import get_incident_repository
from backend.modules.privacy_gate.repository import SQLitePrivacyGateRepository
from backend.modules.privacy_gate.router import get_privacy_gate_repository
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.risk_repository import SQLiteRATRiskRepository
from backend.modules.rat_grc.risk_router import get_rat_risk_repository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.retention.repository import SQLiteRetentionRepository
from backend.modules.retention.router import get_retention_repository
from backend.modules.shadow_data.repository import ShadowDataRepository
from backend.modules.shadow_data.router import get_shadow_repository
from backend.modules.training.repository import SQLiteTrainingRepository
from backend.modules.training.router import get_training_repository
from backend.modules.vendors.repository import VendorRepository
from backend.modules.vendors.router import get_vendor_repository

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/dsar", tags=["DSAR ARSOPOL & Privacy Ops KPIs"])


def get_dsar_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> DSARRepository:
    repo = SQLiteDSARRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


def _evaluate_bundle(
    request: DSARRequest,
    rat_repo: RATRepository,
    dsar_repo: DSARRepository,
    include_events: bool = False,
) -> dict[str, Any]:
    evaluation, alerts = evaluate_dsar_request(request, rat_repo.list_all())
    bundle: dict[str, Any] = {
        "request": request.model_dump(mode="json"),
        "evaluation": evaluation.model_dump(mode="json"),
        "alerts": [a.model_dump(mode="json") for a in alerts],
    }
    if include_events:
        events = dsar_repo.list_events(request.request_id)
        bundle["events"] = [e.model_dump(mode="json") for e in events]
    return bundle


@router.get("/analytics")
def get_privacy_ops_analytics(
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    shadow_repo: Annotated[ShadowDataRepository, Depends(get_shadow_repository)],
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    trn_repo: Annotated[SQLiteTrainingRepository, Depends(get_training_repository)],
    pg_repo: Annotated[SQLitePrivacyGateRepository, Depends(get_privacy_gate_repository)],
    opinion_repo: Annotated[SQLiteDPOOpinionRepository, Depends(get_dpo_opinion_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    rat_list = rat_repo.list_all()
    shadow_list = shadow_repo.list_all()
    inc_list = inc_repo.list_all()
    dsar_list = dsar_repo.list_all()
    vendor_list = vendor_repo.list_all()
    dpia_map = rat_repo.list_latest_dpia_by_activity()
    tia_map = vendor_repo.list_latest_tia_by_vendor()
    ai_map = rat_repo.list_latest_ai_act_by_activity()
    capa_list = capa_repo.list_actions()
    dpia_full_map = risk_repo.list_latest_dpia_full_by_activity()
    lia_map = risk_repo.list_latest_lia_by_activity()
    toms_map = risk_repo.list_toms_by_activity()
    vsec_map = vendor_repo.list_security_postures()
    ret_map = ret_repo.list_schedules()
    trn_list = trn_repo.list_all()
    pg_list = pg_repo.list_all()
    crosswalk = evaluate_compliance_crosswalk(
        rat_activities=rat_list,
        shadow_scans=shadow_list,
        incident_tickets=inc_list,
        dsar_requests=dsar_list,
        vendors=vendor_list,
        dpia_by_activity=dpia_map,
        dpia_full_by_activity=dpia_full_map,
        lia_by_activity=lia_map,
        toms_by_activity=toms_map,
        ai_act_by_activity=ai_map,
        tia_by_vendor=tia_map,
        vendor_security_by_vendor=vsec_map,
        retention_by_activity=ret_map,
        training_sessions=trn_list,
        capa_actions=capa_list,
        privacy_gate_assessments=pg_list,
        ledger_verification=ledger_repo.verify_chain(),
    )
    kpis = compute_privacy_ops_kpis(
        dsar_requests=dsar_list,
        rat_activities=rat_list,
        shadow_scans=shadow_list,
        incident_tickets=inc_list,
        vendors=vendor_list,
        dpia_screenings_by_activity=dpia_map,
        tia_assessments_by_vendor=tia_map,
        ai_act_by_activity=ai_map,
        capa_actions=capa_list,
        dpia_full_by_activity=dpia_full_map,
        lia_by_activity=lia_map,
        toms_by_activity=toms_map,
        vendor_security_by_vendor=vsec_map,
        retention_by_activity=ret_map,
        training_sessions=trn_list,
        privacy_gate_assessments=pg_list,
        dpo_opinions=opinion_repo.list_all(),
        framework_scores=[s.model_dump(mode="json") for s in crosswalk.framework_scores],
    )
    return build_audit_json_payload("dsar_ops", DSAR_RULES_VERSION, kpis.model_dump(mode="json"))


@router.get("/analytics/export")
def export_privacy_ops_analytics(
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    shadow_repo: Annotated[ShadowDataRepository, Depends(get_shadow_repository)],
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    trn_repo: Annotated[SQLiteTrainingRepository, Depends(get_training_repository)],
    pg_repo: Annotated[SQLitePrivacyGateRepository, Depends(get_privacy_gate_repository)],
    opinion_repo: Annotated[SQLiteDPOOpinionRepository, Depends(get_dpo_opinion_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["csv", "markdown", "json", "pdf"], Query(alias="format")] = "markdown",
) -> Response:
    rat_list = rat_repo.list_all()
    shadow_list = shadow_repo.list_all()
    inc_list = inc_repo.list_all()
    dsar_list = dsar_repo.list_all()
    vendor_list = vendor_repo.list_all()
    dpia_map = rat_repo.list_latest_dpia_by_activity()
    tia_map = vendor_repo.list_latest_tia_by_vendor()
    ai_map = rat_repo.list_latest_ai_act_by_activity()
    capa_list = capa_repo.list_actions()
    dpia_full_map = risk_repo.list_latest_dpia_full_by_activity()
    lia_map = risk_repo.list_latest_lia_by_activity()
    toms_map = risk_repo.list_toms_by_activity()
    vsec_map = vendor_repo.list_security_postures()
    ret_map = ret_repo.list_schedules()
    trn_list = trn_repo.list_all()
    pg_list = pg_repo.list_all()
    crosswalk = evaluate_compliance_crosswalk(
        rat_activities=rat_list,
        shadow_scans=shadow_list,
        incident_tickets=inc_list,
        dsar_requests=dsar_list,
        vendors=vendor_list,
        dpia_by_activity=dpia_map,
        dpia_full_by_activity=dpia_full_map,
        lia_by_activity=lia_map,
        toms_by_activity=toms_map,
        ai_act_by_activity=ai_map,
        tia_by_vendor=tia_map,
        vendor_security_by_vendor=vsec_map,
        retention_by_activity=ret_map,
        training_sessions=trn_list,
        capa_actions=capa_list,
        privacy_gate_assessments=pg_list,
        ledger_verification=ledger_repo.verify_chain(),
    )
    kpis = compute_privacy_ops_kpis(
        dsar_requests=dsar_list,
        rat_activities=rat_list,
        shadow_scans=shadow_list,
        incident_tickets=inc_list,
        vendors=vendor_list,
        dpia_screenings_by_activity=dpia_map,
        tia_assessments_by_vendor=tia_map,
        ai_act_by_activity=ai_map,
        capa_actions=capa_list,
        dpia_full_by_activity=dpia_full_map,
        lia_by_activity=lia_map,
        toms_by_activity=toms_map,
        vendor_security_by_vendor=vsec_map,
        retention_by_activity=ret_map,
        training_sessions=trn_list,
        privacy_gate_assessments=pg_list,
        dpo_opinions=opinion_repo.list_all(),
        framework_scores=[s.model_dump(mode="json") for s in crosswalk.framework_scores],
    ).model_dump(mode="json")

    if export_format == "pdf":
        pdf_bytes = build_executive_analytics_pdf(
            kpis, manager.get_active_workspace(), DSAR_RULES_VERSION
        )
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="privacy_ops_analytics.pdf"'},
        )

    if export_format == "csv":
        return Response(
            content=export_analytics_to_csv(kpis),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="privacy_ops_analytics.csv"'},
        )
    if export_format == "json":
        return Response(
            content=export_to_json_str("dsar_ops", DSAR_RULES_VERSION, kpis),
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="privacy_ops_analytics.json"'},
        )
    return Response(
        content=export_analytics_to_markdown(kpis),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="privacy_ops_analytics.md"'},
    )


@router.post("/requests")
def upsert_dsar_request(
    request: DSARRequest,
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    dsar_repo.upsert(request)
    evaluated = _evaluate_bundle(request, rat_repo, dsar_repo, include_events=False)
    record_ledger_event(
        ledger_repo,
        module="dsar",
        action="dsar.saved",
        entity_id=request.request_id,
        actor="dpo",
        payload_summary={
            "right_type": request.right_type.value,
            "status": request.status.value,
            "sla_status": evaluated["evaluation"]["sla_status"],
        },
    )
    logger.info(
        "dsar_request_saved request_id=%s right=%s sla=%s alerts=%d",
        request.request_id,
        request.right_type.value,
        evaluated["evaluation"]["sla_status"],
        len(evaluated["alerts"]),
    )
    return {"status": "saved", **evaluated}


@router.get("/requests")
def list_dsar_requests(
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    requests = dsar_repo.list_all()
    results = [_evaluate_bundle(r, rat_repo, dsar_repo, include_events=False) for r in requests]
    return build_audit_json_payload("dsar_ops", DSAR_RULES_VERSION, results)


@router.get("/requests/{request_id}")
def get_dsar_request(
    request_id: str,
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    request = dsar_repo.get_by_id(request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Solicitud DSAR no encontrada")
    evaluated = _evaluate_bundle(request, rat_repo, dsar_repo, include_events=True)
    return build_audit_json_payload("dsar_ops", DSAR_RULES_VERSION, evaluated)


@router.delete("/requests/{request_id}")
def delete_dsar_request(
    request_id: str,
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if not dsar_repo.delete(request_id):
        raise HTTPException(status_code=404, detail="Solicitud DSAR no encontrada")
    record_ledger_event(
        ledger_repo,
        module="dsar",
        action="dsar.deleted",
        entity_id=request_id,
        actor="dpo",
        payload_summary={"deleted": True},
    )
    return {"status": "deleted", "request_id": request_id}


@router.post("/requests/{request_id}/events", status_code=201)
def add_dsar_event(
    request_id: str,
    event: DSAREventRecord,
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if dsar_repo.get_by_id(request_id) is None:
        raise HTTPException(status_code=404, detail="Solicitud DSAR no encontrada")
    if event.request_id != request_id:
        raise HTTPException(
            status_code=422,
            detail="El request_id del evento no coincide con la ruta",
        )
    dsar_repo.add_event(event)
    record_ledger_event(
        ledger_repo,
        module="dsar",
        action="dsar.event_recorded",
        entity_id=request_id,
        actor=event.actor,
        payload_summary={"event_id": event.event_id, "action": event.action},
    )
    return {"status": "recorded", "event": event.model_dump(mode="json")}


@router.get("/requests/{request_id}/export")
def export_dsar_request(
    request_id: str,
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["csv", "markdown", "json", "pdf"], Query(alias="format")] = "markdown",
) -> Response:
    request = dsar_repo.get_by_id(request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Solicitud DSAR no encontrada")
    evaluated = _evaluate_bundle(request, rat_repo, dsar_repo, include_events=True)

    if export_format == "pdf":
        evaluation, alerts = evaluate_dsar_request(request, rat_repo.list_all())
        draft_text = build_deterministic_dsar_draft(request, evaluation, alerts)
        pdf_bytes = build_dsar_pdf(
            evaluated, draft_text, manager.get_active_workspace(), DSAR_RULES_VERSION
        )
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="dsar_{request_id}.pdf"'},
        )

    if export_format == "csv":
        return Response(
            content=export_dsar_request_to_csv(evaluated),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="dsar_{request_id}.csv"'},
        )
    if export_format == "json":
        return Response(
            content=export_to_json_str("dsar_ops", DSAR_RULES_VERSION, evaluated),
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="dsar_{request_id}.json"'},
        )
    return Response(
        content=export_dsar_request_to_markdown(evaluated),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="dsar_{request_id}.md"'},
    )


@router.get("/requests/{request_id}/response-template")
def get_dsar_response_template(
    request_id: str,
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    template: Annotated[DSARResponseTemplateType, Query()] = "ack",
    export_format: Annotated[Literal["json", "markdown", "pdf"], Query(alias="format")] = "json",
    seal: bool = False,
):
    request = dsar_repo.get_by_id(request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Solicitud DSAR no encontrada")

    doc = build_dsar_response_document(request, template, rat_repo.list_all())
    if seal or export_format in {"markdown", "pdf"}:
        record_ledger_event(
            ledger_repo,
            module="dsar",
            action="dsar.response_generated",
            entity_id=request_id,
            actor="dpo",
            payload_summary={"template": template, "format": export_format},
        )

    if export_format == "pdf":
        pdf_bytes = build_dsar_response_pdf(doc, manager.get_active_workspace())
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="respuesta_dsar_{request_id}_{template}.pdf"'
            },
        )
    if export_format == "markdown":
        return Response(
            content=str(doc["markdown"]).encode("utf-8"),
            media_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="respuesta_dsar_{request_id}_{template}.md"'
            },
        )
    return build_audit_json_payload("dsar_ops", DSAR_RULES_VERSION, doc)


@router.post("/requests/{request_id}/draft-response")
async def generate_dsar_draft_response(
    request_id: str,
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    request = dsar_repo.get_by_id(request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Solicitud DSAR no encontrada")
    evaluation, alerts = evaluate_dsar_request(request, rat_repo.list_all())
    deterministic_draft = build_deterministic_dsar_draft(request, evaluation, alerts)

    if settings.ollama_enabled:
        client = LocalAIClient()
        if await client.is_available():
            try:
                system_prompt = (
                    "Redacta un borrador formal de contestación DSAR en español basado exclusivamente "
                    "en los datos deterministas proporcionados. No incluyas alertas internas."
                )
                ai_draft = await client.generate_draft(system_prompt, deterministic_draft)
                if ai_draft:
                    return {
                        "request_id": request_id,
                        "source": "local_ollama",
                        "draft": ai_draft,
                        "requires_human_review": True,
                    }
            except (httpx.HTTPError, OSError):
                logger.info("Fallo Ollama local en borrador DSAR; usando fallback determinista.")

    return {
        "request_id": request_id,
        "source": "deterministic_fallback",
        "draft": deterministic_draft,
        "requires_human_review": True,
    }
