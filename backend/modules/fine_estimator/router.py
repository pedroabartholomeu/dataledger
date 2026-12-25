from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.exporters import build_audit_json_payload
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.fine_estimator.exporters import build_fine_estimation_pdf
from backend.modules.fine_estimator.models import FineSimulationInput
from backend.modules.fine_estimator.repository import SQLiteFineEstimatorRepository
from backend.modules.fine_estimator.rules import (
    EDPB_FINE_RULES_VERSION,
    evaluate_edpb_fine,
    prefill_from_workspace_context,
)
from backend.modules.incidents.repository import IncidentRepository
from backend.modules.incidents.router import get_incident_repository
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.vendors.repository import VendorRepository
from backend.modules.vendors.router import get_vendor_repository

router = APIRouter(prefix="/api/v1/fine-estimator", tags=["Simulador Multas CEPD 04/2022"])


def get_fine_estimator_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> SQLiteFineEstimatorRepository:
    repo = SQLiteFineEstimatorRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


@router.post("/simulate")
def simulate_edpb_fine(data: FineSimulationInput):
    result = evaluate_edpb_fine(data)
    return build_audit_json_payload(
        "fine_estimator", EDPB_FINE_RULES_VERSION, result.model_dump(mode="json")
    )


@router.get("/prefill")
def get_fine_estimator_prefill(
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    source_incident_id: str | None = None,
    source_activity_id: str | None = None,
):
    incident = inc_repo.get_by_id(source_incident_id) if source_incident_id else None
    if source_incident_id and incident is None:
        raise HTTPException(status_code=404, detail=f"Incidente '{source_incident_id}' no encontrado")

    activity = rat_repo.get_by_id(source_activity_id) if source_activity_id else None
    if source_activity_id and activity is None:
        raise HTTPException(status_code=404, detail=f"Tratamiento '{source_activity_id}' no encontrado")

    has_strong_encryption = False
    if incident is not None:
        ex_list = inc_repo.list_art34_exemptions(incident.incident_id)
        if ex_list and ex_list[0].outcome == "exempt_art34_3_a_encryption":
            has_strong_encryption = True

    linked_vendors = []
    if activity is not None:
        linked_vendors = [
            v for v in vendor_repo.list_all() if activity.id in v.linked_rat_ids
        ]

    payload = prefill_from_workspace_context(
        incident=incident,
        activity=activity,
        linked_vendors=linked_vendors,
        has_strong_encryption=has_strong_encryption,
    )
    return build_audit_json_payload("fine_estimator", EDPB_FINE_RULES_VERSION, payload)


@router.get("/assessments")
def list_fine_estimations(
    repo: Annotated[SQLiteFineEstimatorRepository, Depends(get_fine_estimator_repository)],
):
    items = repo.list_all()
    payload = {"items": [item.model_dump(mode="json") for item in items], "total": len(items)}
    return build_audit_json_payload("fine_estimator", EDPB_FINE_RULES_VERSION, payload)


@router.post("/assessments", status_code=201)
def save_fine_estimation(
    data: FineSimulationInput,
    repo: Annotated[SQLiteFineEstimatorRepository, Depends(get_fine_estimator_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    estimation_id = repo.next_estimation_id()
    result = evaluate_edpb_fine(data, estimation_id=estimation_id)
    repo.save(result)
    record_ledger_event(
        ledger_repo,
        module="fine_estimator",
        action="fine_estimator.recorded",
        entity_id=estimation_id,
        actor="dpo",
        payload_summary={
            "infringement_tier": data.infringement_tier,
            "seriousness_level": data.seriousness_level,
            "estimated_mid_eur": result.estimated_mid_eur,
            "legal_max_eur": result.legal_max_eur,
        },
    )
    return build_audit_json_payload(
        "fine_estimator", EDPB_FINE_RULES_VERSION, result.model_dump(mode="json")
    )


@router.get("/assessments/{estimation_id}/export")
def export_fine_estimation(
    estimation_id: str,
    repo: Annotated[SQLiteFineEstimatorRepository, Depends(get_fine_estimator_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["pdf"], Query(alias="format")] = "pdf",
) -> Response:
    item = repo.get(estimation_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Estimacion '{estimation_id}' no encontrada")
    pdf_bytes = build_fine_estimation_pdf(item, manager.get_active_workspace())
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="exposicion_cepd_{estimation_id}.pdf"'},
    )
