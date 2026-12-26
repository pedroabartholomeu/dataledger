from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.exporters import build_audit_json_payload
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.capa.repository import SQLiteCAPARepository
from backend.modules.capa.router import get_capa_repository
from backend.modules.dsar_ops.repository import DSARRepository
from backend.modules.dsar_ops.router import get_dsar_repository
from backend.modules.incidents.repository import IncidentRepository
from backend.modules.incidents.router import get_incident_repository
from backend.modules.productivity.csv_importer import (
    BulkRatImportRequest,
    BulkVendorImportRequest,
    import_rat_rows,
    import_vendor_rows,
)
from backend.modules.productivity.radar import collect_deadline_radar, export_radar_to_ics
from backend.modules.productivity.starter_kits import (
    PRODUCTIVITY_VERSION,
    StarterKitInput,
    apply_starter_kit,
    build_rat_templates,
    build_vendor_templates,
)
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.retention.repository import SQLiteRetentionRepository
from backend.modules.retention.router import get_retention_repository
from backend.modules.training.repository import SQLiteTrainingRepository
from backend.modules.training.router import get_training_repository
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.repository import VendorRepository
from backend.modules.vendors.router import get_vendor_repository

router = APIRouter(prefix="/api/v1/productivity", tags=["Productividad Operativa"])


def _next_id(existing: list[str], prefix: str) -> str:
    max_num = 0
    for item_id in existing:
        if item_id.startswith(prefix):
            try:
                max_num = max(max_num, int(item_id.removeprefix(prefix)))
            except ValueError:
                continue
    return f"{prefix}{max_num + 1:03d}"


@router.get("/templates")
def get_template_catalog():
    return build_audit_json_payload(
        "productivity",
        PRODUCTIVITY_VERSION,
        {
            "rat_templates": build_rat_templates(),
            "vendor_templates": build_vendor_templates(),
        },
    )


@router.post("/starter-kit/apply", status_code=201)
def apply_starter_kit_endpoint(
    payload: StarterKitInput,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    result = apply_starter_kit(
        payload,
        rat_repo=rat_repo,
        ret_repo=ret_repo,
        vendor_repo=vendor_repo,
        capa_repo=capa_repo,
    )
    record_ledger_event(
        ledger_repo,
        module="productivity",
        action="starter_kit.applied",
        entity_id=payload.profile,
        actor="dpo",
        payload_summary={
            "rat_count": len(result.created_rat_ids),
            "vendor_count": len(result.created_vendor_ids),
            "capa_count": len(result.created_capa_ids),
        },
    )
    return build_audit_json_payload(
        "productivity", PRODUCTIVITY_VERSION, result.model_dump(mode="json")
    )


@router.post("/templates/rat/{template_id}", status_code=201)
def clone_rat_template(
    template_id: str,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    match = next((t for t in build_rat_templates() if t["template_id"] == template_id), None)
    if match is None:
        raise HTTPException(status_code=404, detail=f"Plantilla RAT '{template_id}' no encontrada.")
    new_id = _next_id([a.id for a in rat_repo.list_all()], "RAT-TPL-")
    raw = dict(match["activity"])
    raw["id"] = new_id
    raw["last_reviewed_at"] = date.today().isoformat()
    activity = TreatmentActivity.model_validate(raw)
    rat_repo.upsert(activity)
    record_ledger_event(
        ledger_repo,
        module="productivity",
        action="template.cloned",
        entity_id=new_id,
        actor="dpo",
        payload_summary={"template_id": template_id, "kind": "rat"},
    )
    return build_audit_json_payload(
        "productivity", PRODUCTIVITY_VERSION, activity.model_dump(mode="json")
    )


@router.post("/templates/vendor/{template_id}", status_code=201)
def clone_vendor_template(
    template_id: str,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    match = next((t for t in build_vendor_templates() if t["template_id"] == template_id), None)
    if match is None:
        raise HTTPException(status_code=404, detail=f"Plantilla proveedor '{template_id}' no encontrada.")
    new_id = _next_id([v.id for v in vendor_repo.list_all()], "VND-TPL-")
    raw = dict(match["vendor"])
    raw["id"] = new_id
    raw["last_assessed_at"] = date.today().isoformat()
    vendor = VendorProcessor.model_validate(raw)
    vendor_repo.upsert(vendor)
    record_ledger_event(
        ledger_repo,
        module="productivity",
        action="template.cloned",
        entity_id=new_id,
        actor="dpo",
        payload_summary={"template_id": template_id, "kind": "vendor"},
    )
    return build_audit_json_payload(
        "productivity", PRODUCTIVITY_VERSION, vendor.model_dump(mode="json")
    )


@router.get("/radar")
def get_deadline_radar(
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    trn_repo: Annotated[SQLiteTrainingRepository, Depends(get_training_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    days: Annotated[int, Query(ge=1, le=365)] = 30,
):
    items = collect_deadline_radar(
        dsar_requests=dsar_repo.list_all(),
        rat_activities=rat_repo.list_all(),
        incident_tickets=inc_repo.list_all(),
        retention_by_activity=ret_repo.list_schedules(),
        training_sessions=trn_repo.list_all(),
        vendors=vendor_repo.list_all(),
        capa_actions=capa_repo.list_actions(),
        horizon_days=days,
    )
    return build_audit_json_payload(
        "productivity",
        PRODUCTIVITY_VERSION,
        {"items": [i.model_dump(mode="json") for i in items], "total": len(items), "days": days},
    )


@router.get("/radar/export.ics")
def export_radar_ics(
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    trn_repo: Annotated[SQLiteTrainingRepository, Depends(get_training_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    days: Annotated[int, Query(ge=1, le=365)] = 30,
) -> Response:
    items = collect_deadline_radar(
        dsar_requests=dsar_repo.list_all(),
        rat_activities=rat_repo.list_all(),
        incident_tickets=inc_repo.list_all(),
        retention_by_activity=ret_repo.list_schedules(),
        training_sessions=trn_repo.list_all(),
        vendors=vendor_repo.list_all(),
        capa_actions=capa_repo.list_actions(),
        horizon_days=days,
    )
    ws = manager.get_active_workspace()
    ics = export_radar_to_ics(items, ws)
    return Response(
        content=ics.encode("utf-8"),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="dataledger_radar_{ws}.ics"'},
    )


@router.post("/import/rat")
def bulk_import_rat(
    payload: BulkRatImportRequest,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    result = import_rat_rows(payload.rows, rat_repo)
    record_ledger_event(
        ledger_repo,
        module="productivity",
        action="csv_import.rat",
        entity_id="BULK-RAT",
        actor="dpo",
        payload_summary={"imported": result.imported_count, "skipped": result.skipped_count},
    )
    return build_audit_json_payload(
        "productivity", PRODUCTIVITY_VERSION, result.model_dump(mode="json")
    )


@router.post("/import/vendors")
def bulk_import_vendors(
    payload: BulkVendorImportRequest,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    result = import_vendor_rows(payload.rows, vendor_repo)
    record_ledger_event(
        ledger_repo,
        module="productivity",
        action="csv_import.vendors",
        entity_id="BULK-VND",
        actor="dpo",
        payload_summary={"imported": result.imported_count, "skipped": result.skipped_count},
    )
    return build_audit_json_payload(
        "productivity", PRODUCTIVITY_VERSION, result.model_dump(mode="json")
    )
