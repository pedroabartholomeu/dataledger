from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.exporters import build_audit_json_payload, export_to_json_str
from backend.core.logging_config import get_logger
from backend.core.pdf_reports import build_vendors_pdf
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.vendors.exporters import export_vendors_to_csv, export_vendors_to_markdown
from backend.modules.vendors.models import VendorAssessmentEvent, VendorProcessor
from backend.modules.vendors.repository import SQLiteVendorRepository, VendorRepository
from backend.modules.vendors.rules import VENDOR_RULES_VERSION, evaluate_vendor_compliance
from backend.modules.vendors.security_posture import (
    VendorSecurityPostureInput,
    VendorSecurityPostureRecord,
)
from backend.modules.vendors.security_rules import (
    VENDOR_SEC_RULES_VERSION,
    evaluate_vendor_security_posture,
)
from backend.modules.vendors.tia import TIAAssessmentInput, TIADecisionRequest
from backend.modules.vendors.tia_rules import TIA_RULES_VERSION, evaluate_vendor_tia

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/vendors", tags=["Encargados Art. 28 & TPRM"])


def get_vendor_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> VendorRepository:
    repo = SQLiteVendorRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


def _evaluate_bundle(
    vendor: VendorProcessor,
    rat_repo: RATRepository,
    vendor_repo: VendorRepository,
    include_events: bool = False,
) -> dict[str, Any]:
    rat_activities = rat_repo.list_all()
    signals = evaluate_vendor_compliance(vendor, rat_activities)
    tias = vendor_repo.list_tia_assessments(vendor.id)
    posture = vendor_repo.get_security_posture(vendor.id)
    sec_signals = evaluate_vendor_security_posture(vendor, rat_activities, posture)
    bundle: dict[str, Any] = {
        "vendor": vendor.model_dump(mode="json"),
        "signals_count": len(signals),
        "signals": [s.model_dump(mode="json") for s in signals],
        "latest_tia": tias[0].model_dump(mode="json") if tias else None,
        "security_posture": posture.model_dump(mode="json") if posture else None,
        "security_signals": [s.model_dump(mode="json") for s in sec_signals],
    }
    if include_events:
        events = vendor_repo.list_events(vendor.id)
        bundle["events"] = [e.model_dump(mode="json") for e in events]
        bundle["tia_assessments"] = [t.model_dump(mode="json") for t in tias]
    return bundle


@router.get("/processors")
def list_vendors(
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    items = [
        _evaluate_bundle(vendor, rat_repo, vendor_repo, include_events=False)
        for vendor in vendor_repo.list_all()
    ]
    return build_audit_json_payload("vendors", VENDOR_RULES_VERSION, items)


@router.post("/processors", status_code=201)
def create_or_save_vendor(
    vendor: VendorProcessor,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    vendor_repo.upsert(vendor)
    evaluated = _evaluate_bundle(vendor, rat_repo, vendor_repo, include_events=False)
    record_ledger_event(
        ledger_repo,
        module="vendors",
        action="vendor.saved",
        entity_id=vendor.id,
        actor="dpo",
        payload_summary={
            "dpa_status": vendor.dpa_status,
            "criticality": vendor.criticality,
            "signals_count": evaluated["signals_count"],
        },
    )
    logger.info(
        "vendor_saved id=%s dpa=%s signals=%d",
        vendor.id,
        vendor.dpa_status,
        evaluated["signals_count"],
    )
    return {"status": "saved", **evaluated}


@router.get("/processors/{vendor_id}")
def get_vendor(
    vendor_id: str,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    vendor = vendor_repo.get_by_id(vendor_id)
    if vendor is None:
        raise HTTPException(status_code=404, detail="Encargado no encontrado")
    evaluated = _evaluate_bundle(vendor, rat_repo, vendor_repo, include_events=False)
    return build_audit_json_payload("vendors", VENDOR_RULES_VERSION, evaluated)


@router.put("/processors/{vendor_id}")
def update_vendor(
    vendor_id: str,
    vendor: VendorProcessor,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if vendor.id != vendor_id:
        raise HTTPException(status_code=422, detail="El id del encargado no coincide con la ruta")
    if vendor_repo.get_by_id(vendor_id) is None:
        raise HTTPException(status_code=404, detail="Encargado no encontrado")
    vendor_repo.upsert(vendor)
    evaluated = _evaluate_bundle(vendor, rat_repo, vendor_repo, include_events=False)
    record_ledger_event(
        ledger_repo,
        module="vendors",
        action="vendor.updated",
        entity_id=vendor.id,
        actor="dpo",
        payload_summary={
            "dpa_status": vendor.dpa_status,
            "criticality": vendor.criticality,
            "signals_count": evaluated["signals_count"],
        },
    )
    logger.info("vendor_updated id=%s dpa=%s signals=%d", vendor.id, vendor.dpa_status, evaluated["signals_count"])
    return {"status": "updated", **evaluated}


@router.delete("/processors/{vendor_id}")
def delete_vendor(
    vendor_id: str,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if not vendor_repo.delete(vendor_id):
        raise HTTPException(status_code=404, detail="Encargado no encontrado")
    record_ledger_event(
        ledger_repo,
        module="vendors",
        action="vendor.deleted",
        entity_id=vendor_id,
        actor="dpo",
        payload_summary={"deleted": True},
    )
    return {"status": "deleted", "vendor_id": vendor_id}


@router.post("/processors/{vendor_id}/events", status_code=201)
def add_vendor_event(
    vendor_id: str,
    event: VendorAssessmentEvent,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if vendor_repo.get_by_id(vendor_id) is None:
        raise HTTPException(status_code=404, detail="Encargado no encontrado")
    if event.vendor_id != vendor_id:
        raise HTTPException(status_code=422, detail="El vendor_id del evento no coincide con la ruta")
    vendor_repo.add_event(event)
    record_ledger_event(
        ledger_repo,
        module="vendors",
        action="vendor.event_recorded",
        entity_id=vendor_id,
        actor=event.actor,
        payload_summary={"event_id": event.event_id, "event_type": event.event_type},
    )
    return {"status": "recorded", "event": event.model_dump(mode="json")}


@router.get("/processors/{vendor_id}/audit")
def get_vendor_audit(
    vendor_id: str,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    vendor = vendor_repo.get_by_id(vendor_id)
    if vendor is None:
        raise HTTPException(status_code=404, detail="Encargado no encontrado")
    evaluated = _evaluate_bundle(vendor, rat_repo, vendor_repo, include_events=True)
    return build_audit_json_payload("vendors", VENDOR_RULES_VERSION, evaluated)


@router.post("/processors/{vendor_id}/tia", status_code=201)
def run_vendor_tia(
    vendor_id: str,
    tia_input: TIAAssessmentInput,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    vendor = vendor_repo.get_by_id(vendor_id)
    if vendor is None:
        raise HTTPException(status_code=404, detail="Encargado no encontrado")
    result = evaluate_vendor_tia(vendor, rat_repo.list_all(), tia_input)
    vendor_repo.add_tia_assessment(result)
    record_ledger_event(
        ledger_repo,
        module="tia",
        action="tia.assessed",
        entity_id=vendor_id,
        actor="dpo",
        payload_summary={"tia_id": result.tia_id, "outcome": result.outcome},
    )
    logger.info("vendor_tia_recorded vendor=%s outcome=%s", vendor_id, result.outcome)
    return {"status": "recorded", "tia": result.model_dump(mode="json")}


@router.get("/processors/{vendor_id}/tias")
def list_vendor_tias(
    vendor_id: str,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
):
    if vendor_repo.get_by_id(vendor_id) is None:
        raise HTTPException(status_code=404, detail="Encargado no encontrado")
    tias = vendor_repo.list_tia_assessments(vendor_id)
    return build_audit_json_payload(
        "vendors",
        TIA_RULES_VERSION,
        [t.model_dump(mode="json") for t in tias],
    )


@router.post("/processors/{vendor_id}/tias/{tia_id}/decision")
def decide_vendor_tia(
    vendor_id: str,
    tia_id: str,
    decision: TIADecisionRequest,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if vendor_repo.get_by_id(vendor_id) is None:
        raise HTTPException(status_code=404, detail="Encargado no encontrado")
    existing = vendor_repo.get_tia_by_id(tia_id)
    if existing is None or existing.vendor_id != vendor_id:
        raise HTTPException(status_code=404, detail="Evaluación TIA no encontrada")
    updated = existing.model_copy(
        update={
            "dpo_decision": decision.dpo_decision,
            "dpo_rationale": decision.dpo_rationale.strip() or None,
            "decided_by": decision.decided_by.strip(),
            "decided_at_utc": datetime.now(UTC),
        }
    )
    vendor_repo.update_tia_decision(updated)
    record_ledger_event(
        ledger_repo,
        module="tia",
        action="tia.decision_recorded",
        entity_id=vendor_id,
        actor=decision.decided_by.strip(),
        payload_summary={"tia_id": tia_id, "dpo_decision": decision.dpo_decision},
    )
    return {"status": "updated", "tia": updated.model_dump(mode="json")}


@router.put("/processors/{vendor_id}/security-posture")
def save_vendor_security_posture(
    vendor_id: str,
    body: VendorSecurityPostureInput,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    vendor = vendor_repo.get_by_id(vendor_id)
    if vendor is None:
        raise HTTPException(status_code=404, detail="Encargado no encontrado")
    record = VendorSecurityPostureRecord(vendor_id=vendor_id, **body.model_dump())
    vendor_repo.upsert_security_posture(record)
    signals = evaluate_vendor_security_posture(vendor, rat_repo.list_all(), record)
    record_ledger_event(
        ledger_repo,
        module="nis2",
        action="vendor.security_posture_updated",
        entity_id=vendor_id,
        actor="dpo",
        payload_summary={
            "ens_certified_level": record.ens_certified_level,
            "iso_27001_certified": record.iso_27001_certified,
            "soc2_type2_certified": record.soc2_type2_certified,
            "signals_count": len(signals),
        },
    )
    return {
        "status": "saved",
        "security_posture": record.model_dump(mode="json"),
        "security_signals": [s.model_dump(mode="json") for s in signals],
        "rules_version": VENDOR_SEC_RULES_VERSION,
    }


@router.get("/processors/{vendor_id}/security-posture")
def get_vendor_security_posture(
    vendor_id: str,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    vendor = vendor_repo.get_by_id(vendor_id)
    if vendor is None:
        raise HTTPException(status_code=404, detail="Encargado no encontrado")
    posture = vendor_repo.get_security_posture(vendor_id)
    signals = evaluate_vendor_security_posture(vendor, rat_repo.list_all(), posture)
    return build_audit_json_payload(
        "nis2",
        VENDOR_SEC_RULES_VERSION,
        {
            "security_posture": posture.model_dump(mode="json") if posture else None,
            "security_signals": [s.model_dump(mode="json") for s in signals],
        },
    )


@router.get("/export")
def export_vendors(
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["csv", "markdown", "json", "pdf"], Query(alias="format")] = "markdown",
) -> Response:
    items = [
        _evaluate_bundle(vendor, rat_repo, vendor_repo, include_events=False)
        for vendor in vendor_repo.list_all()
    ]
    if export_format == "pdf":
        pdf_bytes = build_vendors_pdf(items, manager.get_active_workspace(), VENDOR_RULES_VERSION)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="encargados_art28.pdf"'},
        )
    if export_format == "csv":
        return Response(
            content=export_vendors_to_csv(items),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="encargados_art28.csv"'},
        )
    if export_format == "json":
        return Response(
            content=export_to_json_str("vendors", VENDOR_RULES_VERSION, items),
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="encargados_art28.json"'},
        )
    return Response(
        content=export_vendors_to_markdown(items),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="encargados_art28.md"'},
    )
