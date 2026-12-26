from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.logging_config import get_logger
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.annual_report.exporters import (
    ANNUAL_REPORT_RULES_VERSION,
    build_annual_report_data,
    build_annual_report_markdown,
    build_annual_report_pdf,
)
from backend.modules.annual_report.snapshots import (
    SQLiteAuditSnapshotRepository,
    capture_workspace_metrics,
    compute_snapshot_diff,
)

logger = get_logger(__name__)
router = APIRouter(
    prefix="/api/v1/annual-report",
    tags=["Memoria Anual DPO (Art. 38.3) & Comparador Diff"],
)


def get_audit_snapshot_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> SQLiteAuditSnapshotRepository:
    repo = SQLiteAuditSnapshotRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


@router.get("/export")
def export_annual_report(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
    snapshot_repo: Annotated[
        SQLiteAuditSnapshotRepository, Depends(get_audit_snapshot_repository)
    ],
    export_format: Annotated[Literal["pdf", "markdown"], Query(alias="format")] = "pdf",
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
) -> Response:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="La fecha de inicio no puede ser posterior a la fecha de fin.",
        )

    workspace_name = manager.get_active_workspace()
    db_url = manager.get_active_database_url()
    report_data = build_annual_report_data(
        workspace_name=workspace_name,
        database_url=db_url,
        start_date=start_date,
        end_date=end_date,
    )
    record_ledger_event(
        ledger_repo,
        module="annual_report",
        action="annual_report.generated",
        entity_id=f"MEMORIA_{workspace_name}_{report_data['period_end']}",
        actor="dpo",
        payload_summary={
            "format": export_format,
            "period_start": report_data["period_start"],
            "period_end": report_data["period_end"],
            "overall_compliance_pct": report_data["crosswalk"]["overall_compliance_pct"],
        },
    )
    metrics, head_hash = capture_workspace_metrics(db_url)
    snapshot = snapshot_repo.save_snapshot(
        source_type="annual_report",
        ledger_head_hash=head_hash,
        metrics=metrics,
    )
    logger.info(
        "annual_report_exported workspace=%s format=%s snapshot_id=%s",
        workspace_name,
        export_format,
        snapshot.snapshot_id,
    )

    if export_format == "markdown":
        md_text = build_annual_report_markdown(report_data)
        return Response(
            content=md_text.encode("utf-8"),
            media_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="Memoria_Anual_DPO_{workspace_name}.md"',
                "X-Audit-Snapshot-Id": snapshot.snapshot_id,
            },
        )

    pdf_bytes = build_annual_report_pdf(report_data)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="Memoria_Anual_DPO_{workspace_name}.pdf"',
            "X-Audit-Snapshot-Id": snapshot.snapshot_id,
        },
    )


@router.get("/snapshots")
def list_audit_snapshots(
    snapshot_repo: Annotated[
        SQLiteAuditSnapshotRepository, Depends(get_audit_snapshot_repository)
    ],
):
    items = snapshot_repo.list_snapshots()
    return {
        "rules_version": ANNUAL_REPORT_RULES_VERSION,
        "count": len(items),
        "items": [item.model_dump(mode="json") for item in items],
    }


@router.get("/diff")
def get_audit_snapshot_diff(
    snapshot_id: Annotated[str, Query(min_length=3, max_length=40)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    snapshot_repo: Annotated[
        SQLiteAuditSnapshotRepository, Depends(get_audit_snapshot_repository)
    ],
):
    baseline = snapshot_repo.get(snapshot_id)
    if baseline is None:
        raise HTTPException(
            status_code=404,
            detail=f"Snapshot de auditoría '{snapshot_id}' no encontrado.",
        )
    current_metrics, current_head_hash = capture_workspace_metrics(
        manager.get_active_database_url()
    )
    diff = compute_snapshot_diff(baseline, current_metrics, current_head_hash)
    return {"data": diff.model_dump(mode="json")}
