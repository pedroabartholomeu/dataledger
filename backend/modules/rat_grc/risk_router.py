from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.exporters import build_audit_json_payload
from backend.core.pdf_risk_reports import build_dpia_full_pdf, build_lia_pdf
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.rat_grc.dpia_full import DPIAFullDecisionRequest, DPIAFullInput
from backend.modules.rat_grc.dpia_full_rules import DPIA_FULL_RULES_VERSION, evaluate_dpia_full
from backend.modules.rat_grc.lia import LIAAssessmentInput, LIADecisionRequest
from backend.modules.rat_grc.lia_rules import LIA_RULES_VERSION, evaluate_lia_assessment
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.risk_repository import SQLiteRATRiskRepository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.rat_grc.toms import TOMSControlsInput, TOMSControlsRecord
from backend.modules.rat_grc.toms_rules import TOMS_RULES_VERSION, evaluate_toms_controls

router = APIRouter(prefix="/api/v1/rat", tags=["EIPD Completa, LIA y TOMs"])


def get_rat_risk_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> SQLiteRATRiskRepository:
    repo = SQLiteRATRiskRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


# --- EIPD Completa (Art. 35.7 / 36) ---
@router.post("/activities/{activity_id}/dpia-full", status_code=201)
def create_dpia_full(
    activity_id: str,
    body: DPIAFullInput,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    activity = rat_repo.get_by_id(activity_id)
    if not activity:
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    result = evaluate_dpia_full(activity, body)
    risk_repo.add_dpia_full(result)
    record_ledger_event(
        ledger_repo,
        module="dpia",
        action="dpia_full.created",
        entity_id=activity_id,
        actor="dpo",
        payload_summary={
            "assessment_id": result.assessment_id,
            "inherent_score": result.inherent_score,
            "residual_score": result.residual_score,
            "prior_consultation_art36_required": result.prior_consultation_art36_required,
        },
    )
    return {"status": "recorded", "assessment": result.model_dump(mode="json")}


@router.get("/activities/{activity_id}/dpia-full")
def list_dpia_full(
    activity_id: str,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
):
    if not rat_repo.get_by_id(activity_id):
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    items = risk_repo.list_dpia_full(activity_id)
    return build_audit_json_payload(
        "dpia_full",
        DPIA_FULL_RULES_VERSION,
        [item.model_dump(mode="json") for item in items],
    )


@router.post("/activities/{activity_id}/dpia-full/{assessment_id}/decision")
def decide_dpia_full(
    activity_id: str,
    assessment_id: str,
    body: DPIAFullDecisionRequest,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if not rat_repo.get_by_id(activity_id):
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    existing = risk_repo.get_dpia_full_by_id(assessment_id)
    if not existing or existing.activity_id != activity_id:
        raise HTTPException(status_code=404, detail="Evaluación EIPD completa no encontrada")
    updated = existing.model_copy(
        update={
            "dpo_decision": body.dpo_decision,
            "dpo_rationale": body.dpo_rationale.strip() or None,
            "decided_by": body.decided_by.strip(),
            "decided_at_utc": datetime.now(UTC),
        }
    )
    risk_repo.update_dpia_full_decision(updated)
    record_ledger_event(
        ledger_repo,
        module="dpia",
        action="dpia_full.decision_recorded",
        entity_id=activity_id,
        actor=body.decided_by.strip(),
        payload_summary={
            "assessment_id": assessment_id,
            "dpo_decision": body.dpo_decision,
        },
    )
    return {"status": "updated", "assessment": updated.model_dump(mode="json")}


@router.get("/activities/{activity_id}/dpia-full/{assessment_id}/export")
def export_dpia_full(
    activity_id: str,
    assessment_id: str,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["pdf"], Query(alias="format")] = "pdf",
) -> Response:
    activity = rat_repo.get_by_id(activity_id)
    if not activity:
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    existing = risk_repo.get_dpia_full_by_id(assessment_id)
    if not existing or existing.activity_id != activity_id:
        raise HTTPException(status_code=404, detail="Evaluación EIPD completa no encontrada")
    pdf_bytes = build_dpia_full_pdf(
        existing.model_dump(mode="json"),
        activity.name,
        manager.get_active_workspace(),
        DPIA_FULL_RULES_VERSION,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="eipd_full_{assessment_id}.pdf"'},
    )


# --- LIA (Art. 6.1.f) ---
@router.post("/activities/{activity_id}/lia", status_code=201)
def create_lia(
    activity_id: str,
    body: LIAAssessmentInput,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    activity = rat_repo.get_by_id(activity_id)
    if not activity:
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    result = evaluate_lia_assessment(activity, body)
    risk_repo.add_lia(result)
    record_ledger_event(
        ledger_repo,
        module="lia",
        action="lia.created",
        entity_id=activity_id,
        actor="dpo",
        payload_summary={"lia_id": result.lia_id, "outcome": result.outcome},
    )
    return {"status": "recorded", "lia": result.model_dump(mode="json")}


@router.get("/activities/{activity_id}/lia")
def list_lia(
    activity_id: str,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
):
    if not rat_repo.get_by_id(activity_id):
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    items = risk_repo.list_lia(activity_id)
    return build_audit_json_payload(
        "lia",
        LIA_RULES_VERSION,
        [item.model_dump(mode="json") for item in items],
    )


@router.post("/activities/{activity_id}/lia/{lia_id}/decision")
def decide_lia(
    activity_id: str,
    lia_id: str,
    body: LIADecisionRequest,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if not rat_repo.get_by_id(activity_id):
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    existing = risk_repo.get_lia_by_id(lia_id)
    if not existing or existing.activity_id != activity_id:
        raise HTTPException(status_code=404, detail="Evaluación LIA no encontrada")
    updated = existing.model_copy(
        update={
            "dpo_decision": body.dpo_decision,
            "dpo_rationale": body.dpo_rationale.strip() or None,
            "decided_by": body.decided_by.strip(),
            "decided_at_utc": datetime.now(UTC),
        }
    )
    risk_repo.update_lia_decision(updated)
    record_ledger_event(
        ledger_repo,
        module="lia",
        action="lia.decision_recorded",
        entity_id=activity_id,
        actor=body.decided_by.strip(),
        payload_summary={"lia_id": lia_id, "dpo_decision": body.dpo_decision},
    )
    return {"status": "updated", "lia": updated.model_dump(mode="json")}


@router.get("/activities/{activity_id}/lia/{lia_id}/export")
def export_lia(
    activity_id: str,
    lia_id: str,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["pdf"], Query(alias="format")] = "pdf",
) -> Response:
    activity = rat_repo.get_by_id(activity_id)
    if not activity:
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    existing = risk_repo.get_lia_by_id(lia_id)
    if not existing or existing.activity_id != activity_id:
        raise HTTPException(status_code=404, detail="Evaluación LIA no encontrada")
    pdf_bytes = build_lia_pdf(
        existing.model_dump(mode="json"),
        activity.name,
        manager.get_active_workspace(),
        LIA_RULES_VERSION,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="lia_{lia_id}.pdf"'},
    )


# --- TOMs (Art. 32 / ENS) ---
@router.put("/activities/{activity_id}/toms")
def save_toms(
    activity_id: str,
    body: TOMSControlsInput,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    activity = rat_repo.get_by_id(activity_id)
    if not activity:
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    record = TOMSControlsRecord(activity_id=activity_id, **body.model_dump())
    risk_repo.upsert_toms(record)
    signals = evaluate_toms_controls(activity, record)
    record_ledger_event(
        ledger_repo,
        module="toms",
        action="toms.updated",
        entity_id=activity_id,
        actor="dpo",
        payload_summary={
            "ens_category_reference": record.ens_category_reference,
            "signals_count": len(signals),
        },
    )
    return {
        "status": "saved",
        "toms": record.model_dump(mode="json"),
        "signals": [s.model_dump(mode="json") for s in signals],
        "rules_version": TOMS_RULES_VERSION,
    }


@router.get("/activities/{activity_id}/toms")
def get_toms(
    activity_id: str,
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
):
    activity = rat_repo.get_by_id(activity_id)
    if not activity:
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    record = risk_repo.get_toms(activity_id)
    signals = evaluate_toms_controls(activity, record)
    return build_audit_json_payload(
        "toms",
        TOMS_RULES_VERSION,
        {
            "toms": record.model_dump(mode="json") if record else None,
            "signals": [s.model_dump(mode="json") for s in signals],
        },
    )
