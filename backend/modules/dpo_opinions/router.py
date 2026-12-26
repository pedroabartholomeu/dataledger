from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.logging_config import get_logger
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.dpo_opinions.exporters import build_opinion_pdf, export_opinions_to_csv
from backend.modules.dpo_opinions.models import (
    OPINION_RULES_VERSION,
    DPOOpinionCreate,
    DPOOpinionDecisionUpdate,
)
from backend.modules.dpo_opinions.repository import SQLiteDPOOpinionRepository

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/opinions", tags=["Dictámenes DPO (Art. 39.1.a RGPD)"])


def get_dpo_opinion_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> SQLiteDPOOpinionRepository:
    repo = SQLiteDPOOpinionRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


@router.get("")
def list_opinions(
    repo: Annotated[SQLiteDPOOpinionRepository, Depends(get_dpo_opinion_repository)],
    risk_level: Annotated[str | None, Query()] = None,
    decision: Annotated[str | None, Query()] = None,
):
    items = repo.list_all(risk_level=risk_level, decision=decision)
    return {
        "rules_version": OPINION_RULES_VERSION,
        "count": len(items),
        "high_risk_assumed_count": sum(1 for item in items if item.is_high_risk_assumed),
        "items": [item.model_dump(mode="json") for item in items],
    }


@router.post("", status_code=201)
def create_opinion(
    payload: DPOOpinionCreate,
    repo: Annotated[SQLiteDPOOpinionRepository, Depends(get_dpo_opinion_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    created = repo.create(payload)
    record_ledger_event(
        ledger_repo,
        module="dpo_opinions",
        action="opinion.created",
        entity_id=created.opinion_id,
        actor="dpo",
        payload_summary={
            "risk_level": created.risk_level,
            "department": created.requesting_department,
            "legal_reference": created.legal_reference,
            "linked_rat_count": len(created.linked_rat_ids),
            "linked_vendor_count": len(created.linked_vendor_ids),
        },
    )
    logger.info("dpo_opinion_created opinion_id=%s risk=%s", created.opinion_id, created.risk_level)
    return {"data": created.model_dump(mode="json")}


@router.patch("/{opinion_id}/decision")
def update_opinion_decision(
    opinion_id: str,
    body: DPOOpinionDecisionUpdate,
    repo: Annotated[SQLiteDPOOpinionRepository, Depends(get_dpo_opinion_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    updated = repo.update_decision(opinion_id, body)
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Dictamen '{opinion_id}' no encontrado.")
    record_ledger_event(
        ledger_repo,
        module="dpo_opinions",
        action="opinion.decision_updated",
        entity_id=updated.opinion_id,
        actor="management",
        payload_summary={
            "management_decision": updated.management_decision,
            "risk_level": updated.risk_level,
            "is_high_risk_assumed": updated.is_high_risk_assumed,
        },
    )
    logger.info(
        "dpo_opinion_decision_updated opinion_id=%s decision=%s high_risk_assumed=%s",
        updated.opinion_id,
        updated.management_decision,
        updated.is_high_risk_assumed,
    )
    return {"data": updated.model_dump(mode="json")}


@router.get("/export")
def export_opinions(
    repo: Annotated[SQLiteDPOOpinionRepository, Depends(get_dpo_opinion_repository)],
    export_format: Annotated[Literal["csv"], Query(alias="format")] = "csv",
) -> Response:
    opinions = repo.list_all()
    csv_text = export_opinions_to_csv(opinions)
    return Response(
        content=csv_text.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="dictamenes_dpo_art39.csv"'},
    )


@router.get("/{opinion_id}/export")
def export_single_opinion(
    opinion_id: str,
    repo: Annotated[SQLiteDPOOpinionRepository, Depends(get_dpo_opinion_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["pdf"], Query(alias="format")] = "pdf",
) -> Response:
    opinion = repo.get(opinion_id)
    if opinion is None:
        raise HTTPException(status_code=404, detail=f"Dictamen '{opinion_id}' no encontrado.")
    pdf_bytes = build_opinion_pdf(opinion, manager.get_active_workspace())
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="dictamen_{opinion.opinion_id}.pdf"'},
    )
