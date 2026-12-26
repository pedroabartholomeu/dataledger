from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.logging_config import get_logger
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.evidence_vault.models import (
    EVIDENCE_VAULT_RULES_VERSION,
    EvidenceEntityType,
    EvidenceVaultItem,
)
from backend.modules.evidence_vault.repository import SQLiteEvidenceVaultRepository
from backend.modules.evidence_vault.storage import (
    EvidenceValidationError,
    delete_evidence_file,
    read_evidence_file,
    sanitize_evidence_filename,
    save_evidence_file,
    validate_evidence_payload,
    verify_evidence_on_disk,
)

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/evidences", tags=["Bóveda Local de Evidencias SHA-256"])


def get_evidence_vault_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> SQLiteEvidenceVaultRepository:
    repo = SQLiteEvidenceVaultRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


@router.get("")
def list_evidences(
    repo: Annotated[SQLiteEvidenceVaultRepository, Depends(get_evidence_vault_repository)],
    entity_type: Annotated[EvidenceEntityType | None, Query()] = None,
    entity_id: Annotated[str | None, Query()] = None,
):
    items = repo.list_items(entity_type=entity_type, entity_id=entity_id)
    return {
        "rules_version": EVIDENCE_VAULT_RULES_VERSION,
        "count": len(items),
        "items": [item.model_dump(mode="json") for item in items],
    }


@router.post("/upload", status_code=201)
async def upload_evidence(
    file: Annotated[UploadFile, File()],
    entity_type: Annotated[EvidenceEntityType, Form()],
    entity_id: Annotated[str, Form(min_length=2, max_length=60)],
    repo: Annotated[SQLiteEvidenceVaultRepository, Depends(get_evidence_vault_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
    notes: Annotated[str, Form(max_length=500)] = "",
):
    raw_bytes = await file.read()
    try:
        validate_evidence_payload(raw_bytes)
        safe_name, content_type = sanitize_evidence_filename(file.filename)
    except EvidenceValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    active_ws = manager.get_active_workspace()
    evidences_dir = manager.get_workspace_evidences_dir(active_ws)
    evidence_id = repo.next_evidence_id()
    stored_filename, sha256_hash = save_evidence_file(
        evidences_dir,
        evidence_id,
        safe_name,
        raw_bytes,
    )
    item = EvidenceVaultItem(
        evidence_id=evidence_id,
        entity_type=entity_type,
        entity_id=entity_id.strip(),
        original_filename=safe_name,
        stored_filename=stored_filename,
        content_type=content_type,
        size_bytes=len(raw_bytes),
        sha256_hash=sha256_hash,
        notes=notes.strip(),
    )
    repo.create(item)
    record_ledger_event(
        ledger_repo,
        module="evidence_vault",
        action="evidence.uploaded",
        entity_id=item.evidence_id,
        actor="dpo",
        payload_summary={
            "entity_type": item.entity_type,
            "entity_id": item.entity_id,
            "sha256_hash": item.sha256_hash,
            "size_bytes": item.size_bytes,
        },
    )
    logger.info(
        "evidence_uploaded evidence_id=%s entity=%s:%s bytes=%d",
        item.evidence_id,
        item.entity_type,
        item.entity_id,
        item.size_bytes,
    )
    return {"data": item.model_dump(mode="json")}


@router.get("/{evidence_id}/download")
def download_evidence(
    evidence_id: str,
    repo: Annotated[SQLiteEvidenceVaultRepository, Depends(get_evidence_vault_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> Response:
    item = repo.get(evidence_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Evidencia '{evidence_id}' no encontrada.")
    evidences_dir = manager.get_workspace_evidences_dir(manager.get_active_workspace())
    try:
        raw = read_evidence_file(evidences_dir, item.stored_filename)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail="El archivo binario no se encuentra en la carpeta de evidencias del workspace.",
        ) from exc
    return Response(
        content=raw,
        media_type=item.content_type or "application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{item.original_filename}"',
            "X-Evidence-SHA256": item.sha256_hash,
        },
    )


@router.get("/{evidence_id}/verify")
def verify_single_evidence(
    evidence_id: str,
    repo: Annotated[SQLiteEvidenceVaultRepository, Depends(get_evidence_vault_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
):
    item = repo.get(evidence_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Evidencia '{evidence_id}' no encontrada.")
    evidences_dir = manager.get_workspace_evidences_dir(manager.get_active_workspace())
    result = verify_evidence_on_disk(evidences_dir, item)
    return {"data": result.model_dump(mode="json")}


@router.post("/verify-all")
def verify_all_evidences(
    repo: Annotated[SQLiteEvidenceVaultRepository, Depends(get_evidence_vault_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
):
    evidences_dir = manager.get_workspace_evidences_dir(manager.get_active_workspace())
    items = repo.list_items()
    results = [verify_evidence_on_disk(evidences_dir, item) for item in items]
    return {
        "total": len(results),
        "verified_count": sum(1 for r in results if r.status == "verified"),
        "tampered_count": sum(1 for r in results if r.status == "tampered"),
        "missing_count": sum(1 for r in results if r.status == "missing"),
        "items": [r.model_dump(mode="json") for r in results],
    }


@router.delete("/{evidence_id}")
def delete_evidence(
    evidence_id: str,
    repo: Annotated[SQLiteEvidenceVaultRepository, Depends(get_evidence_vault_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    item = repo.get(evidence_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Evidencia '{evidence_id}' no encontrada.")
    evidences_dir = manager.get_workspace_evidences_dir(manager.get_active_workspace())
    delete_evidence_file(evidences_dir, item.stored_filename)
    repo.delete(evidence_id)
    record_ledger_event(
        ledger_repo,
        module="evidence_vault",
        action="evidence.deleted",
        entity_id=evidence_id,
        actor="dpo",
        payload_summary={
            "entity_type": item.entity_type,
            "entity_id": item.entity_id,
            "sha256_hash": item.sha256_hash,
        },
    )
    logger.info("evidence_deleted evidence_id=%s", evidence_id)
    return {"status": "deleted", "evidence_id": evidence_id}
