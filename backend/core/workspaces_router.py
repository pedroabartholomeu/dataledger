from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field

from backend.core.audit_ledger import SQLiteAuditLedgerRepository, record_ledger_event
from backend.core.consultancy import build_multi_workspace_overview
from backend.core.logging_config import get_logger
from backend.core.workspace_templates import WorkspaceTemplateId
from backend.core.workspaces import (
    BackupValidationError,
    WorkspaceManager,
    get_workspace_manager,
    validate_workspace_name,
)

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/workspaces", tags=["Workspaces & Backups SQLite"])


class CreateWorkspaceRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=40)
    template: WorkspaceTemplateId = "empty"


@router.get("")
def list_workspaces(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
):
    return {
        "active_workspace": manager.get_active_workspace(),
        "workspaces": manager.list_workspaces(),
    }


@router.get("/overview")
def get_workspaces_overview(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
):
    return build_multi_workspace_overview(manager)


@router.post("", status_code=201)
def create_workspace(
    body: CreateWorkspaceRequest,
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
):
    try:
        created = manager.create_workspace(body.name, template=body.template)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    logger.info("workspace_created name=%s template=%s", created["name"], body.template)
    ledger_repo = SQLiteAuditLedgerRepository(
        database_url=manager.get_workspace_database_url(created["name"])
    )
    record_ledger_event(
        ledger_repo,
        module="workspace",
        action="workspace.created",
        entity_id=created["name"],
        actor="system",
        payload_summary={"template": body.template},
    )
    return created


@router.post("/{name}/activate")
def activate_workspace(
    name: str,
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
):
    try:
        active = manager.activate_workspace(name)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    logger.info("workspace_activated name=%s", active)
    return {
        "active_workspace": active,
        "workspaces": manager.list_workspaces(),
    }


@router.get("/{name}/backup")
def download_workspace_backup(
    name: str,
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> Response:
    try:
        valid = validate_workspace_name(name)
        payload = manager.export_backup_bytes(valid)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    logger.info("workspace_backup_exported name=%s bytes=%d", valid, len(payload))
    return Response(
        content=payload,
        media_type="application/x-sqlite3",
        headers={"Content-Disposition": f'attachment; filename="dpo_workspace_{valid}.db"'},
    )


@router.post("/{name}/restore")
async def restore_workspace_backup(
    name: str,
    file: Annotated[UploadFile, File()],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
):
    payload = await file.read()
    try:
        valid = validate_workspace_name(name)
        restored = manager.restore_backup_bytes(valid, payload)
    except BackupValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    logger.info("workspace_backup_restored name=%s bytes=%d", valid, len(payload))
    ledger_repo = SQLiteAuditLedgerRepository(
        database_url=manager.get_workspace_database_url(valid)
    )
    record_ledger_event(
        ledger_repo,
        module="workspace",
        action="workspace.backup_restored",
        entity_id=valid,
        actor="system",
        payload_summary={"bytes": len(payload)},
    )
    return {"status": "restored", "workspace": restored}
