import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile

from backend.core.exporters import (
    build_audit_json_payload,
    export_shadow_scan_to_csv,
    export_shadow_scan_to_markdown,
    export_to_json_str,
)
from backend.core.logging_config import get_logger
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.shadow_data.detector import detect_column_findings
from backend.modules.shadow_data.models import DPODispositionRequest, ShadowDataScanRecord
from backend.modules.shadow_data.parser import FileValidationError, parse_uploaded_file
from backend.modules.shadow_data.repository import ShadowDataRepository, SQLiteShadowDataRepository
from backend.modules.shadow_data.rules import SHADOW_RULES_VERSION, evaluate_shadow_data

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/shadow-data", tags=["Shadow Data (CSV / Excel)"])


def get_shadow_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> ShadowDataRepository:
    repo = SQLiteShadowDataRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


@router.post("/scan", status_code=201)
async def scan_file_for_shadow_data(
    file: Annotated[UploadFile, File()],
    shadow_repo: Annotated[ShadowDataRepository, Depends(get_shadow_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    department_declared: Annotated[str | None, Form()] = None,
    linked_rat_id: Annotated[str | None, Form()] = None,
):
    content = await file.read()
    try:
        parsed = parse_uploaded_file(file.filename or "archivo.csv", content)
    except FileValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    column_findings = detect_column_findings(parsed)
    rat_activities = rat_repo.list_all()
    scan_id = f"SHD-{uuid.uuid4().hex[:8].upper()}"
    shadow_findings = evaluate_shadow_data(
        scan_id=scan_id,
        column_findings=column_findings,
        rat_activities=rat_activities,
        department_declared=department_declared.strip() if department_declared else None,
        linked_rat_id=linked_rat_id.strip() if linked_rat_id else None,
    )

    record = ShadowDataScanRecord(
        scan_id=scan_id,
        filename_sanitized=parsed.filename_sanitized,
        file_format=parsed.file_format,
        file_size_bytes=parsed.file_size_bytes,
        file_sha256=parsed.file_sha256,
        department_declared=department_declared.strip() if department_declared else None,
        linked_rat_id=linked_rat_id.strip() if linked_rat_id else None,
        rows_sampled=parsed.total_rows_sampled,
        columns_analyzed=parsed.total_columns_analyzed,
        rules_version=SHADOW_RULES_VERSION,
        column_findings=column_findings,
        shadow_findings=shadow_findings,
    )
    shadow_repo.save(record)

    # Allowlist estricta: solo IDs técnicos y conteos (cero PII, cero nombres de celdas)
    logger.info(
        "shadow_scan_completed scan_id=%s format=%s cols=%d pii_cols=%d findings=%d",
        record.scan_id,
        record.file_format,
        record.columns_analyzed,
        len(column_findings),
        len(shadow_findings),
    )
    return record.model_dump(mode="json")


@router.get("/scans")
def list_scans(shadow_repo: Annotated[ShadowDataRepository, Depends(get_shadow_repository)]):
    records = shadow_repo.list_all()
    return build_audit_json_payload(
        "shadow_data",
        SHADOW_RULES_VERSION,
        [r.model_dump(mode="json") for r in records],
    )


@router.get("/scans/{scan_id}")
def get_scan_detail(
    scan_id: str,
    shadow_repo: Annotated[ShadowDataRepository, Depends(get_shadow_repository)],
):
    record = shadow_repo.get_by_id(scan_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Escaneo de Shadow Data no encontrado")
    return build_audit_json_payload("shadow_data", SHADOW_RULES_VERSION, record.model_dump(mode="json"))


@router.post("/scans/{scan_id}/disposition")
def record_disposition(
    scan_id: str,
    payload: DPODispositionRequest,
    shadow_repo: Annotated[ShadowDataRepository, Depends(get_shadow_repository)],
):
    updated = shadow_repo.update_disposition(
        scan_id=scan_id,
        dpo_disposition=payload.dpo_disposition,
        reviewed_by=payload.reviewed_by.strip(),
        review_note=payload.review_note.strip(),
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Escaneo de Shadow Data no encontrado")
    return updated.model_dump(mode="json")


@router.get("/scans/{scan_id}/export")
def export_scan(
    scan_id: str,
    shadow_repo: Annotated[ShadowDataRepository, Depends(get_shadow_repository)],
    export_format: Annotated[Literal["csv", "markdown", "json"], Query(alias="format")] = "markdown",
) -> Response:
    record = shadow_repo.get_by_id(scan_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Escaneo de Shadow Data no encontrado")
    data = record.model_dump(mode="json")

    if export_format == "csv":
        return Response(
            content=export_shadow_scan_to_csv(data),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="shadow_{scan_id}.csv"'},
        )

    if export_format == "json":
        return Response(
            content=export_to_json_str("shadow_data", SHADOW_RULES_VERSION, data),
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="shadow_{scan_id}.json"'},
        )

    return Response(
        content=export_shadow_scan_to_markdown(data),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="shadow_{scan_id}.md"'},
    )
