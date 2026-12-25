from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.exporters import build_audit_json_payload
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.docgen.dpa_draft import build_dpa_draft_data, render_dpa_draft_markdown
from backend.modules.docgen.layered_notice import (
    DOCGEN_RULES_VERSION,
    build_layered_notice_data,
    render_layered_notice_html,
    render_layered_notice_markdown,
)
from backend.modules.docgen.pdf_templates import build_dpa_draft_pdf, build_layered_notice_pdf
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.risk_repository import SQLiteRATRiskRepository
from backend.modules.rat_grc.risk_router import get_rat_risk_repository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.retention.repository import SQLiteRetentionRepository
from backend.modules.retention.router import get_retention_repository
from backend.modules.vendors.repository import VendorRepository
from backend.modules.vendors.router import get_vendor_repository

router = APIRouter(prefix="/api/v1/docgen", tags=["Generador Documental Determinista"])


@router.get("/rat/{activity_id}/layered-notice")
def generate_layered_notice(
    activity_id: str,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["json", "html", "md", "pdf"], Query(alias="format")] = "json",
    preview: bool = False,
):
    activity = rat_repo.get_by_id(activity_id)
    if activity is None:
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    linked_vendors = [v for v in vendor_repo.list_all() if activity_id in v.linked_rat_ids]
    ai_list = rat_repo.list_ai_act_assessments(activity_id)
    data = build_layered_notice_data(
        activity=activity,
        retention_schedule=ret_repo.get_schedule(activity_id),
        linked_vendors=linked_vendors,
        tia_by_vendor=vendor_repo.list_latest_tia_by_vendor(),
        latest_ai_act=ai_list[0] if ai_list else None,
        toms_record=risk_repo.get_toms(activity_id),
    )

    if not preview:
        record_ledger_event(
            ledger_repo,
            module="docgen",
            action="docgen.layered_notice_generated",
            entity_id=activity_id,
            actor="dpo",
            payload_summary={"format": export_format},
        )

    if export_format == "html":
        return Response(
            content=render_layered_notice_html(data),
            media_type="text/html; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="clausula_art11_{activity_id}.html"'},
        )
    if export_format == "md":
        return Response(
            content=render_layered_notice_markdown(data),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="clausula_art11_{activity_id}.md"'},
        )
    if export_format == "pdf":
        pdf_bytes = build_layered_notice_pdf(data, manager.get_active_workspace())
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="clausula_art11_{activity_id}.pdf"'},
        )
    return build_audit_json_payload("docgen", DOCGEN_RULES_VERSION, data)


@router.get("/vendors/{vendor_id}/dpa-draft")
def generate_dpa_draft(
    vendor_id: str,
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["json", "md", "pdf"], Query(alias="format")] = "json",
    preview: bool = False,
):
    vendor = vendor_repo.get_by_id(vendor_id)
    if vendor is None:
        raise HTTPException(status_code=404, detail="Encargado no encontrado")
    linked_ids = set(vendor.linked_rat_ids)
    linked_activities = [a for a in rat_repo.list_all() if a.id in linked_ids]
    tias = vendor_repo.list_tia_assessments(vendor_id)
    data = build_dpa_draft_data(
        vendor=vendor,
        linked_activities=linked_activities,
        latest_tia=tias[0] if tias else None,
        security_posture=vendor_repo.get_security_posture(vendor_id),
    )

    if not preview:
        record_ledger_event(
            ledger_repo,
            module="docgen",
            action="docgen.dpa_draft_generated",
            entity_id=vendor_id,
            actor="dpo",
            payload_summary={"format": export_format},
        )

    if export_format == "md":
        return Response(
            content=render_dpa_draft_markdown(data),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="dpa_borrador_{vendor_id}.md"'},
        )
    if export_format == "pdf":
        pdf_bytes = build_dpa_draft_pdf(data, manager.get_active_workspace())
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="dpa_borrador_{vendor_id}.pdf"'},
        )
    return build_audit_json_payload("docgen", DOCGEN_RULES_VERSION, data)
