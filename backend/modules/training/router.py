from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.exporters import build_audit_json_payload
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.training.exporters import build_training_pdf, export_training_to_csv
from backend.modules.training.models import TrainingSessionCreate, TrainingSessionUpdate
from backend.modules.training.repository import SQLiteTrainingRepository
from backend.modules.training.rules import TRAINING_RULES_VERSION, evaluate_training_session

router = APIRouter(prefix="/api/v1/training", tags=["Formacion y Concienciacion Art. 39.1.b"])


def get_training_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> SQLiteTrainingRepository:
    repo = SQLiteTrainingRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


def _bundle_items(
    repo: SQLiteTrainingRepository,
    *,
    scope: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for rec in repo.list_all():
        if scope and rec.regulatory_scope != scope:
            continue
        ev = evaluate_training_session(rec)
        if status and ev.status != status:
            continue
        items.append(
            {
                "session": rec.model_dump(mode="json"),
                "evaluation": ev.model_dump(mode="json"),
            }
        )
    return items


@router.get("/sessions")
def list_training_sessions(
    repo: Annotated[SQLiteTrainingRepository, Depends(get_training_repository)],
    scope: str | None = None,
    status: str | None = None,
):
    return build_audit_json_payload(
        "training",
        TRAINING_RULES_VERSION,
        _bundle_items(repo, scope=scope or None, status=status or None),
    )


@router.post("/sessions", status_code=201)
def create_training_session(
    body: TrainingSessionCreate,
    repo: Annotated[SQLiteTrainingRepository, Depends(get_training_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    rec = repo.create(body)
    ev = evaluate_training_session(rec)
    record_ledger_event(
        ledger_repo,
        module="training",
        action="training.session_recorded",
        entity_id=rec.session_id,
        actor="dpo",
        payload_summary={
            "regulatory_scope": rec.regulatory_scope,
            "completion_rate_pct": rec.completion_rate_pct,
            "status": ev.status,
        },
    )
    return build_audit_json_payload(
        "training",
        TRAINING_RULES_VERSION,
        {"session": rec.model_dump(mode="json"), "evaluation": ev.model_dump(mode="json")},
    )


@router.patch("/sessions/{session_id}")
def update_training_session(
    session_id: str,
    body: TrainingSessionUpdate,
    repo: Annotated[SQLiteTrainingRepository, Depends(get_training_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    rec = repo.update(session_id, body)
    if rec is None:
        raise HTTPException(status_code=404, detail="Sesion de formacion no encontrada")
    ev = evaluate_training_session(rec)
    record_ledger_event(
        ledger_repo,
        module="training",
        action="training.session_updated",
        entity_id=rec.session_id,
        actor="dpo",
        payload_summary={
            "regulatory_scope": rec.regulatory_scope,
            "completion_rate_pct": rec.completion_rate_pct,
            "status": ev.status,
        },
    )
    return build_audit_json_payload(
        "training",
        TRAINING_RULES_VERSION,
        {"session": rec.model_dump(mode="json"), "evaluation": ev.model_dump(mode="json")},
    )


@router.get("/export")
def export_training(
    repo: Annotated[SQLiteTrainingRepository, Depends(get_training_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["csv", "pdf"], Query(alias="format")] = "csv",
) -> Response:
    items = _bundle_items(repo)
    if export_format == "pdf":
        pdf_bytes = build_training_pdf(items, manager.get_active_workspace(), TRAINING_RULES_VERSION)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="formacion_concienciacion.pdf"'},
        )
    return Response(
        content=export_training_to_csv(items),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="formacion_concienciacion.csv"'},
    )
