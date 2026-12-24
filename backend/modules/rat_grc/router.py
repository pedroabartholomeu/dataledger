from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.exporters import (
    build_audit_json_payload,
    export_rat_to_csv,
    export_rat_to_markdown,
    export_to_json_str,
)
from backend.core.legal_catalog import TECHNICAL_CONTROLS_CATALOG
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.rat_grc.models import DPOReviewRecord, TreatmentActivity
from backend.modules.rat_grc.repository import RATRepository, SQLiteRATRepository
from backend.modules.rat_grc.rules import RULES_VERSION, evaluate_treatment_compliance

router = APIRouter(prefix="/api/v1/rat", tags=["RAT & Controles Art. 32"])


def get_rat_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> RATRepository:
    repo = SQLiteRATRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


def _build_evaluated_entries(repo: RATRepository) -> list[dict[str, Any]]:
    activities = repo.list_all()
    results: list[dict[str, Any]] = []
    for act in activities:
        findings = evaluate_treatment_compliance(act)
        results.append(
            {
                "activity": act.model_dump(mode="json"),
                "findings_count": len(findings),
                "findings": [f.model_dump(mode="json") for f in findings],
            }
        )
    return results


@router.get("/controls")
def list_controls():
    return build_audit_json_payload("rat_grc", RULES_VERSION, TECHNICAL_CONTROLS_CATALOG)


@router.get("/activities")
def list_activities(repo: Annotated[RATRepository, Depends(get_rat_repository)]):
    return build_audit_json_payload("rat_grc", RULES_VERSION, _build_evaluated_entries(repo))


@router.post("/activities")
def upsert_activity(
    activity: TreatmentActivity,
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    repo.upsert(activity)
    findings = evaluate_treatment_compliance(activity)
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
    return build_audit_json_payload(
        "rat_grc",
        RULES_VERSION,
        {
            "activity": activity.model_dump(mode="json"),
            "findings": [f.model_dump(mode="json") for f in findings],
            "reviews": [r.model_dump(mode="json") for r in reviews],
        },
    )


@router.delete("/activities/{activity_id}")
def delete_activity(
    activity_id: str,
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
):
    if not repo.delete(activity_id):
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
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
):
    if not repo.get_by_id(activity_id):
        raise HTTPException(status_code=404, detail="Actividad de tratamiento no encontrada")
    if review.activity_id != activity_id:
        raise HTTPException(
            status_code=422,
            detail="El activity_id de la revisión no coincide con la ruta",
        )
    repo.add_review(review)
    return {"status": "recorded", "review": review.model_dump(mode="json")}


@router.get("/export")
def export_rat(
    repo: Annotated[RATRepository, Depends(get_rat_repository)],
    export_format: Annotated[Literal["csv", "markdown", "json"], Query(alias="format")] = "markdown",
) -> Response:
    evaluated_entries = _build_evaluated_entries(repo)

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
