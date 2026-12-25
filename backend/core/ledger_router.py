from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response

from backend.core.audit_ledger import (
    LEDGER_RULES_VERSION,
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
)
from backend.core.exporters import build_audit_json_payload, export_to_json_str
from backend.core.pdf_governance_reports import build_ledger_pdf
from backend.core.workspaces import WorkspaceManager, get_workspace_manager

router = APIRouter(prefix="/api/v1/ledger", tags=["Libro Mayor Inmutable SHA-256"])


@router.get("/events")
def list_ledger_events(
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
    module: str | None = None,
    q: str | None = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    items, total = ledger_repo.list_events(
        module=module or None,
        query=q or None,
        limit=limit,
        offset=offset,
    )
    verification = ledger_repo.verify_chain()
    return build_audit_json_payload(
        "audit_ledger",
        LEDGER_RULES_VERSION,
        {
            "total": total,
            "limit": limit,
            "offset": offset,
            "head_hash": verification.head_hash,
            "status": verification.status,
            "events": [ev.model_dump(mode="json") for ev in items],
        },
    )


@router.get("/verify")
def verify_ledger_integrity(
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    result = ledger_repo.verify_chain()
    return build_audit_json_payload(
        "audit_ledger",
        LEDGER_RULES_VERSION,
        result.model_dump(mode="json"),
    )


@router.get("/export")
def export_ledger(
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["json", "pdf"], Query(alias="format")] = "json",
) -> Response:
    events = [ev.model_dump(mode="json") for ev in ledger_repo.list_all_ordered()]
    verification = ledger_repo.verify_chain().model_dump(mode="json")
    workspace = manager.get_active_workspace()

    if export_format == "pdf":
        pdf_bytes = build_ledger_pdf(events, verification, workspace, LEDGER_RULES_VERSION)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="audit_ledger.pdf"'},
        )

    payload = {"verification": verification, "events": events}
    return Response(
        content=export_to_json_str("audit_ledger", LEDGER_RULES_VERSION, payload),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="audit_ledger.json"'},
    )
