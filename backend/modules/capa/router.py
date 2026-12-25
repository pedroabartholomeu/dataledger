from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.exporters import build_audit_json_payload
from backend.core.pdf_governance_reports import build_capa_pdf
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.capa.exporters import export_capa_to_csv
from backend.modules.capa.models import CAPAActionCreate, CAPAActionUpdate
from backend.modules.capa.repository import SQLiteCAPARepository
from backend.modules.capa.rules import CAPA_RULES_VERSION, suggest_capa_actions
from backend.modules.incidents.repository import IncidentRepository
from backend.modules.incidents.router import get_incident_repository
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.risk_repository import SQLiteRATRiskRepository
from backend.modules.rat_grc.risk_router import get_rat_risk_repository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.retention.repository import SQLiteRetentionRepository
from backend.modules.retention.router import get_retention_repository
from backend.modules.training.repository import SQLiteTrainingRepository
from backend.modules.training.router import get_training_repository
from backend.modules.vendors.repository import VendorRepository
from backend.modules.vendors.router import get_vendor_repository

router = APIRouter(prefix="/api/v1/capa", tags=["Planes de Accion y Remediacion (CAPA)"])


def get_capa_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> SQLiteCAPARepository:
    repo = SQLiteCAPARepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


@router.get("/actions")
def list_capa_actions(
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    status: str | None = None,
    severity: str | None = None,
    source_module: str | None = None,
    q: str | None = None,
):
    actions = capa_repo.list_actions(
        status=status or None,
        severity=severity or None,
        source_module=source_module or None,
        query=q or None,
    )
    return build_audit_json_payload(
        "capa",
        CAPA_RULES_VERSION,
        [a.model_dump(mode="json") for a in actions],
    )


@router.post("/actions", status_code=201)
def create_capa_action(
    body: CAPAActionCreate,
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    created = capa_repo.create(body)
    record_ledger_event(
        ledger_repo,
        module="capa",
        action="capa.created",
        entity_id=created.capa_id,
        actor=created.owner_role,
        payload_summary={
            "source_module": created.source_module,
            "source_entity_id": created.source_entity_id,
            "severity": created.severity,
            "status": created.status,
        },
    )
    return build_audit_json_payload("capa", CAPA_RULES_VERSION, created.model_dump(mode="json"))


@router.patch("/actions/{capa_id}")
def update_capa_action(
    capa_id: str,
    body: CAPAActionUpdate,
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    updated = capa_repo.update(capa_id, body)
    if updated is None:
        raise HTTPException(status_code=404, detail="Accion CAPA no encontrada")
    action_name = "capa.closed" if updated.status == "verified_closed" else "capa.updated"
    record_ledger_event(
        ledger_repo,
        module="capa",
        action=action_name,
        entity_id=updated.capa_id,
        actor=updated.owner_role,
        payload_summary={
            "source_module": updated.source_module,
            "source_entity_id": updated.source_entity_id,
            "severity": updated.severity,
            "status": updated.status,
        },
    )
    return build_audit_json_payload("capa", CAPA_RULES_VERSION, updated.model_dump(mode="json"))


@router.get("/suggested")
def list_suggested_capa_actions(
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    trn_repo: Annotated[SQLiteTrainingRepository, Depends(get_training_repository)],
):
    suggestions = suggest_capa_actions(
        existing_actions=capa_repo.list_actions(),
        rat_activities=rat_repo.list_all(),
        vendors=vendor_repo.list_all(),
        dpia_by_activity=rat_repo.list_latest_dpia_by_activity(),
        ai_act_by_activity=rat_repo.list_latest_ai_act_by_activity(),
        tia_by_vendor=vendor_repo.list_latest_tia_by_vendor(),
        incident_tickets=inc_repo.list_all(),
        dpia_full_by_activity=risk_repo.list_latest_dpia_full_by_activity(),
        lia_by_activity=risk_repo.list_latest_lia_by_activity(),
        toms_by_activity=risk_repo.list_toms_by_activity(),
        vendor_security_by_vendor=vendor_repo.list_security_postures(),
        retention_by_activity=ret_repo.list_schedules(),
        training_sessions=trn_repo.list_all(),
    )
    return build_audit_json_payload(
        "capa",
        CAPA_RULES_VERSION,
        [s.model_dump(mode="json") for s in suggestions],
    )


@router.get("/export")
def export_capa_actions(
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["csv", "pdf"], Query(alias="format")] = "csv",
) -> Response:
    actions = capa_repo.list_actions()
    if export_format == "pdf":
        pdf_bytes = build_capa_pdf(
            [a.model_dump(mode="json") for a in actions],
            manager.get_active_workspace(),
            CAPA_RULES_VERSION,
        )
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="planes_accion_capa.pdf"'},
        )
    return Response(
        content=export_capa_to_csv(actions),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="planes_accion_capa.csv"'},
    )
