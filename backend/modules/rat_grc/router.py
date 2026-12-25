from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.exporters import (
    build_audit_json_payload,
    export_rat_to_csv,
    export_rat_to_markdown,
    export_to_json_str,
)
from backend.core.legal_catalog import TECHNICAL_CONTROLS_CATALOG
from backend.core.pdf_reports import build_rat_pdf
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.rat_grc.ai_act import AIActAssessmentInput, AIActDecisionRequest
from backend.modules.rat_grc.ai_act_rules import AI_ACT_RULES_VERSION, evaluate_ai_act_assessment
from backend.modules.rat_grc.dpia import DPIADecisionRequest, DPIAScreeningInput
from backend.modules.rat_grc.dpia_rules import evaluate_dpia_screening
from backend.modules.rat_grc.lia_rules import uses_legitimate_interest
from backend.modules.rat_grc.models import DPOReviewRecord, TreatmentActivity
from backend.modules.rat_grc.repository import RATRepository, SQLiteRATRepository
from backend.modules.rat_grc.risk_repository import SQLiteRATRiskRepository
from backend.modules.rat_grc.rules import RULES_VERSION, evaluate_treatment_compliance
from backend.modules.rat_grc.toms_rules import evaluate_toms_controls

router = APIRouter(prefix="/api/v1/rat", tags=["RAT & Controles Art. 32"])


def get_rat_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> RATRepository:
    repo = SQLiteRATRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


def _build_evaluated_entries(
    repo: RATRepository,
    risk_repo: SQLiteRATRiskRepository | None = None,
) -> list[dict[str, Any]]:
    activities = repo.list_all()
    latest_dpia = repo.list_latest_dpia_by_activity()
    latest_ai_act = repo.list_latest_ai_act_by_activity()
    latest_dpia_full = risk_repo.list_latest_dpia_full_by_activity() if risk_repo else {}
    latest_lia = risk_repo.list_latest_lia_by_activity() if risk_repo else {}
    toms_map = risk_repo.list_toms_by_activity() if risk_repo else {}
    results: list[dict[str, Any]] = []
    for act in activities:
        findings = evaluate_treatment_compliance(act)
        dpia = latest_dpia.get(act.id)
        ai_act = latest_ai_act.get(act.id)
        dpia_full = latest_dpia_full.get(act.id)
        lia = latest_lia.get(act.id)
        toms = toms_map.get(act.id)
        toms_signals = evaluate_toms_controls(act, toms)
        results.append(
            {
                "activity": act.model_dump(mode="json"),
                "findings_count": len(findings),
                "findings": [f.model_dump(mode="json") for f in findings],
                "latest_dpia_screening": dpia.model_dump(mode="json") if dpia else None,
                "latest_ai_act_assessment": ai_act.model_dump(mode="json") if ai_act else None,
                "latest_dpia_full": dpia_full.model_dump(mode="json") if dpia_full else None,
                "latest_lia": lia.model_dump(mode="json") if lia else None,
                "toms_record": toms.model_dump(mode="json") if toms else None,
                "toms_signals": [s.model_dump(mode="json") for s in toms_signals],
                "uses_legitimate_interest": uses_legitimate_interest(act),
            }
        )
    return results


@router.get("/controls")
def list_controls():
    return build_audit_json_payload("rat_grc", RULES_VERSION, TECHNICAL_CONTROLS_CATALOG)


@router.get("/activities")
def list_activities(
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
):
    risk_repo = SQLiteRATRiskRepository(database_url=manager.get_active_database_url())
    return build_audit_json_payload(
        "rat_grc", RULES_VERSION, _build_evaluated_entries(repo, risk_repo)
    )


@router.post("/activities")
def upsert_activity(
    activity: TreatmentActivity,
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    repo.upsert(activity)
    findings = evaluate_treatment_compliance(activity)
    record_ledger_event(
        ledger_repo,
        module="rat",
        action="rat.saved",
        entity_id=activity.id,
        actor="dpo",
        payload_summary={
            "department": activity.department,
            "has_special_categories": activity.has_special_categories,
            "findings_count": len(findings),
            "dpo_validated": activity.dpo_validated,
        },
    )
    return {
        "status": "saved",
        "activity_id": activity.id,
        "findings": [f.model_dump(mode="json") for f in findings],
    }


@router.get("/activities/{activity_id}/audit")
def audit_single_activity(
    activity_id: str,
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    activity = repo.get_by_id(activity_id)
    if not activity:
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    findings = evaluate_treatment_compliance(activity)
    reviews = repo.list_reviews(activity_id)
    dpia_screenings = repo.list_dpia_screenings(activity_id)
    ai_act_assessments = repo.list_ai_act_assessments(activity_id)
    return build_audit_json_payload(
        "rat_grc",
        RULES_VERSION,
        {
            "activity": activity.model_dump(mode="json"),
            "findings": [f.model_dump(mode="json") for f in findings],
            "reviews": [r.model_dump(mode="json") for r in reviews],
            "dpia_screenings": [s.model_dump(mode="json") for s in dpia_screenings],
            "ai_act_assessments": [a.model_dump(mode="json") for a in ai_act_assessments],
        },
    )


@router.delete("/activities/{activity_id}")
def delete_activity(
    activity_id: str,
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if not repo.delete(activity_id):
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    record_ledger_event(
        ledger_repo,
        module="rat",
        action="rat.deleted",
        entity_id=activity_id,
        actor="dpo",
        payload_summary={"deleted": True},
    )
    return {"status": "deleted", "activity_id": activity_id}


@router.get("/activities/{activity_id}/reviews")
def list_activity_reviews(
    activity_id: str,
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    if not repo.get_by_id(activity_id):
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    reviews = repo.list_reviews(activity_id)
    return build_audit_json_payload(
        "rat_grc",
        RULES_VERSION,
        [r.model_dump(mode="json") for r in reviews],
    )


@router.post("/activities/{activity_id}/reviews", status_code=201)
def add_activity_review(
    activity_id: str,
    review: DPOReviewRecord,
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if not repo.get_by_id(activity_id):
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    if review.activity_id != activity_id:
        raise HTTPException(
            status_code=422,
            detail="El activity_id de la revisión no coincide con la ruta",
        )
    repo.add_review(review)
    record_ledger_event(
        ledger_repo,
        module="rat",
        action="rat.review_recorded",
        entity_id=activity_id,
        actor=review.reviewer,
        payload_summary={"review_id": review.review_id, "decision": review.decision},
    )
    return {"status": "recorded", "review": review.model_dump(mode="json")}


@router.post("/activities/{activity_id}/dpia-screening", status_code=201)
def run_activity_dpia_screening(
    activity_id: str,
    screening_input: DPIAScreeningInput,
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    activity = repo.get_by_id(activity_id)
    if not activity:
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    result = evaluate_dpia_screening(activity, screening_input)
    repo.add_dpia_screening(result)
    record_ledger_event(
        ledger_repo,
        module="dpia",
        action="dpia.screened",
        entity_id=activity_id,
        actor="dpo",
        payload_summary={
            "screening_id": result.screening_id,
            "outcome": result.outcome,
            "criteria_count": result.criteria_count,
        },
    )
    return {"status": "recorded", "screening": result.model_dump(mode="json")}


@router.get("/activities/{activity_id}/dpia-screenings")
def list_activity_dpia_screenings(
    activity_id: str,
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    if not repo.get_by_id(activity_id):
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    screenings = repo.list_dpia_screenings(activity_id)
    return build_audit_json_payload(
        "rat_grc",
        RULES_VERSION,
        [s.model_dump(mode="json") for s in screenings],
    )


@router.post("/activities/{activity_id}/dpia-screenings/{screening_id}/decision")
def decide_activity_dpia_screening(
    activity_id: str,
    screening_id: str,
    decision: DPIADecisionRequest,
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if not repo.get_by_id(activity_id):
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    existing = repo.get_dpia_screening_by_id(screening_id)
    if not existing or existing.activity_id != activity_id:
        raise HTTPException(status_code=404, detail="Cribado EIPD no encontrado")
    updated = existing.model_copy(
        update={
            "dpo_decision": decision.dpo_decision,
            "dpo_rationale": decision.dpo_rationale.strip() or None,
            "decided_by": decision.decided_by.strip(),
            "decided_at_utc": datetime.now(UTC),
        }
    )
    repo.update_dpia_decision(updated)
    record_ledger_event(
        ledger_repo,
        module="dpia",
        action="dpia.decision_recorded",
        entity_id=activity_id,
        actor=decision.decided_by.strip(),
        payload_summary={
            "screening_id": screening_id,
            "dpo_decision": decision.dpo_decision,
        },
    )
    return {"status": "updated", "screening": updated.model_dump(mode="json")}


@router.post("/activities/{activity_id}/ai-act", status_code=201)
def run_activity_ai_act_assessment(
    activity_id: str,
    ai_input: AIActAssessmentInput,
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    activity = repo.get_by_id(activity_id)
    if not activity:
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    screenings = repo.list_dpia_screenings(activity_id)
    latest_dpia = screenings[0] if screenings else None
    result = evaluate_ai_act_assessment(activity, ai_input, latest_dpia=latest_dpia)
    repo.add_ai_act_assessment(result)
    record_ledger_event(
        ledger_repo,
        module="ai_act",
        action="ai_act.assessed",
        entity_id=activity_id,
        actor="dpo",
        payload_summary={
            "assessment_id": result.assessment_id,
            "risk_tier": result.risk_tier,
            "fria_required": result.fria_required,
        },
    )
    return {"status": "recorded", "assessment": result.model_dump(mode="json")}


@router.get("/activities/{activity_id}/ai-act")
def list_activity_ai_act_assessments(
    activity_id: str,
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    if not repo.get_by_id(activity_id):
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    assessments = repo.list_ai_act_assessments(activity_id)
    return build_audit_json_payload(
        "rat_grc",
        AI_ACT_RULES_VERSION,
        [a.model_dump(mode="json") for a in assessments],
    )


@router.post("/activities/{activity_id}/ai-act/{assessment_id}/decision")
def decide_activity_ai_act_assessment(
    activity_id: str,
    assessment_id: str,
    decision: AIActDecisionRequest,
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    if not repo.get_by_id(activity_id):
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    existing = repo.get_ai_act_assessment_by_id(assessment_id)
    if not existing or existing.activity_id != activity_id:
        raise HTTPException(status_code=404, detail="Evaluación EU AI Act no encontrada")
    updated = existing.model_copy(
        update={
            "dpo_decision": decision.dpo_decision,
            "dpo_rationale": decision.dpo_rationale.strip() or None,
            "decided_by": decision.decided_by.strip(),
            "decided_at_utc": datetime.now(UTC),
        }
    )
    repo.update_ai_act_decision(updated)
    record_ledger_event(
        ledger_repo,
        module="ai_act",
        action="ai_act.decision_recorded",
        entity_id=activity_id,
        actor=decision.decided_by.strip(),
        payload_summary={
            "assessment_id": assessment_id,
            "dpo_decision": decision.dpo_decision,
        },
    )
    return {"status": "updated", "assessment": updated.model_dump(mode="json")}


@router.get("/export")
def export_rat(
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["csv", "markdown", "json", "pdf"], Query(alias="format")] = "markdown",
) -> Response:
    risk_repo = SQLiteRATRiskRepository(database_url=manager.get_active_database_url())
    evaluated_entries = _build_evaluated_entries(repo, risk_repo)

    if export_format == "pdf":
        pdf_bytes = build_rat_pdf(evaluated_entries, manager.get_active_workspace(), RULES_VERSION)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="rat_art30_export.pdf"'},
        )

    if export_format == "csv":
        content = export_rat_to_csv(evaluated_entries, RULES_VERSION)
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="rat_art30_export.csv"'},
        )

    if export_format == "json":
        content = export_to_json_str("rat_grc", RULES_VERSION, evaluated_entries)
        return Response(
            content=content,
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="rat_art30_export.json"'},
        )

    content = export_rat_to_markdown(evaluated_entries, RULES_VERSION)
    return Response(
        content=content,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="rat_art30_export.md"'},
    )
