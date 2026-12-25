from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.exporters import build_audit_json_payload
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.retention.exporters import (
    build_retention_certificate_pdf,
    build_retention_schedule_pdf,
    export_retention_to_csv,
)
from backend.modules.retention.models import (
    PRESCRIPTION_DEFAULT_YEARS,
    RetentionCertificateCreate,
    RetentionScheduleInput,
    RetentionScheduleRecord,
)
from backend.modules.retention.repository import SQLiteRetentionRepository
from backend.modules.retention.rules import RETENTION_RULES_VERSION, evaluate_retention_schedule

router = APIRouter(prefix="/api/v1/retention", tags=["Retencion y Bloqueo Art. 32 LOPDGDD"])


def get_retention_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> SQLiteRetentionRepository:
    repo = SQLiteRetentionRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


def _build_schedule_items(
    rat_repo: RATRepository,
    ret_repo: SQLiteRetentionRepository,
) -> list[dict[str, Any]]:
    activities = rat_repo.list_all()
    schedules = ret_repo.list_schedules()
    items: list[dict[str, Any]] = []
    for act in activities:
        sch = schedules.get(act.id)
        certs = ret_repo.list_certificates(act.id)
        ev = evaluate_retention_schedule(sch) if sch else None
        items.append(
            {
                "activity_id": act.id,
                "activity_name": act.name,
                "department": act.department,
                "retention_period": act.retention_period,
                "schedule": sch.model_dump(mode="json") if sch else None,
                "evaluation": ev.model_dump(mode="json") if ev else None,
                "certificates_count": len(certs),
                "latest_certificate": certs[0].model_dump(mode="json") if certs else None,
            }
        )
    return items


@router.get("/schedules")
def list_retention_schedules(
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
):
    return build_audit_json_payload(
        "retention",
        RETENTION_RULES_VERSION,
        _build_schedule_items(rat_repo, ret_repo),
    )


@router.put("/schedules/{activity_id}")
def save_retention_schedule(
    activity_id: str,
    body: RetentionScheduleInput,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if rat_repo.get_by_id(activity_id) is None:
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    record = RetentionScheduleRecord(
        activity_id=activity_id,
        updated_at_utc=datetime.now(UTC),
        **body.model_dump(),
    )
    ret_repo.upsert_schedule(record)
    evaluation = evaluate_retention_schedule(record)
    record_ledger_event(
        ledger_repo,
        module="retention",
        action="retention.schedule_saved",
        entity_id=activity_id,
        actor=record.custodian_role,
        payload_summary={
            "lifecycle_state": record.lifecycle_state,
            "prescription_basis": record.prescription_basis,
            "alert_status": evaluation.alert_status,
        },
    )
    return {
        "status": "saved",
        "schedule": record.model_dump(mode="json"),
        "evaluation": evaluation.model_dump(mode="json"),
    }


@router.post("/schedules/{activity_id}/certificates", status_code=201)
def emit_retention_certificate(
    activity_id: str,
    body: RetentionCertificateCreate,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if rat_repo.get_by_id(activity_id) is None:
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    cert = ret_repo.add_certificate(activity_id, body)
    existing = ret_repo.get_schedule(activity_id)
    new_state = "blocked_art32" if body.cert_type == "block_art32" else "suppressed_archived"
    if existing is None:
        updated = RetentionScheduleRecord(
            activity_id=activity_id,
            lifecycle_state=new_state,
            prescription_basis="civil_5y",
            prescription_years=PRESCRIPTION_DEFAULT_YEARS["civil_5y"],
            custodian_role=body.executed_by_role,
        )
    else:
        updated = existing.model_copy(
            update={"lifecycle_state": new_state, "updated_at_utc": datetime.now(UTC)}
        )
    ret_repo.upsert_schedule(updated)
    action_name = (
        "retention.block_certified"
        if body.cert_type == "block_art32"
        else "retention.deletion_certified"
    )
    record_ledger_event(
        ledger_repo,
        module="retention",
        action=action_name,
        entity_id=activity_id,
        actor=body.executed_by_role,
        payload_summary={"cert_id": cert.cert_id, "cert_type": cert.cert_type},
    )
    return {
        "status": "certified",
        "certificate": cert.model_dump(mode="json"),
        "schedule": updated.model_dump(mode="json"),
    }


@router.get("/schedules/{activity_id}/certificates")
def list_retention_certificates(
    activity_id: str,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
):
    if rat_repo.get_by_id(activity_id) is None:
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    certs = ret_repo.list_certificates(activity_id)
    return build_audit_json_payload(
        "retention",
        RETENTION_RULES_VERSION,
        [c.model_dump(mode="json") for c in certs],
    )


@router.get("/certificates/{cert_id}/export")
def export_retention_certificate(
    cert_id: str,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["pdf"], Query(alias="format")] = "pdf",
) -> Response:
    cert = ret_repo.get_certificate_by_id(cert_id)
    if cert is None:
        raise HTTPException(status_code=404, detail="Acta de retencion no encontrada")
    activity = rat_repo.get_by_id(cert.activity_id)
    pdf_bytes = build_retention_certificate_pdf(
        cert.model_dump(mode="json"),
        activity.name if activity else cert.activity_id,
        manager.get_active_workspace(),
        RETENTION_RULES_VERSION,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{cert_id}.pdf"'},
    )


@router.get("/export")
def export_retention(
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["csv", "pdf"], Query(alias="format")] = "csv",
) -> Response:
    items = _build_schedule_items(rat_repo, ret_repo)
    if export_format == "pdf":
        pdf_bytes = build_retention_schedule_pdf(
            items, manager.get_active_workspace(), RETENTION_RULES_VERSION
        )
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="calendario_retencion.pdf"'},
        )
    return Response(
        content=export_retention_to_csv(items),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="calendario_retencion.csv"'},
    )
