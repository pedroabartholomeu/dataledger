from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
)
from backend.core.exporters import build_audit_json_payload
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.capa.repository import SQLiteCAPARepository
from backend.modules.capa.router import get_capa_repository
from backend.modules.crosswalk.exporters import build_crosswalk_pdf, export_crosswalk_to_csv
from backend.modules.crosswalk.rules import (
    CROSSWALK_RULES_VERSION,
    evaluate_compliance_crosswalk,
)
from backend.modules.dsar_ops.repository import DSARRepository
from backend.modules.dsar_ops.router import get_dsar_repository
from backend.modules.incidents.repository import IncidentRepository
from backend.modules.incidents.router import get_incident_repository
from backend.modules.privacy_gate.repository import SQLitePrivacyGateRepository
from backend.modules.privacy_gate.router import get_privacy_gate_repository
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.risk_repository import SQLiteRATRiskRepository
from backend.modules.rat_grc.risk_router import get_rat_risk_repository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.retention.repository import SQLiteRetentionRepository
from backend.modules.retention.router import get_retention_repository
from backend.modules.shadow_data.repository import ShadowDataRepository
from backend.modules.shadow_data.router import get_shadow_repository
from backend.modules.training.repository import SQLiteTrainingRepository
from backend.modules.training.router import get_training_repository
from backend.modules.vendors.repository import VendorRepository
from backend.modules.vendors.router import get_vendor_repository

router = APIRouter(prefix="/api/v1/crosswalk", tags=["Matriz de Cobertura Multinormativa"])


def _compute_matrix(
    rat_repo: RATRepository,
    shadow_repo: ShadowDataRepository,
    inc_repo: IncidentRepository,
    dsar_repo: DSARRepository,
    vendor_repo: VendorRepository,
    risk_repo: SQLiteRATRiskRepository,
    ret_repo: SQLiteRetentionRepository,
    trn_repo: SQLiteTrainingRepository,
    capa_repo: SQLiteCAPARepository,
    pg_repo: SQLitePrivacyGateRepository,
    ledger_repo: SQLiteAuditLedgerRepository,
):
    return evaluate_compliance_crosswalk(
        rat_activities=rat_repo.list_all(),
        shadow_scans=shadow_repo.list_all(),
        incident_tickets=inc_repo.list_all(),
        dsar_requests=dsar_repo.list_all(),
        vendors=vendor_repo.list_all(),
        dpia_by_activity=rat_repo.list_latest_dpia_by_activity(),
        dpia_full_by_activity=risk_repo.list_latest_dpia_full_by_activity(),
        lia_by_activity=risk_repo.list_latest_lia_by_activity(),
        toms_by_activity=risk_repo.list_toms_by_activity(),
        ai_act_by_activity=rat_repo.list_latest_ai_act_by_activity(),
        tia_by_vendor=vendor_repo.list_latest_tia_by_vendor(),
        vendor_security_by_vendor=vendor_repo.list_security_postures(),
        retention_by_activity=ret_repo.list_schedules(),
        training_sessions=trn_repo.list_all(),
        capa_actions=capa_repo.list_actions(),
        privacy_gate_assessments=pg_repo.list_all(),
        ledger_verification=ledger_repo.verify_chain(),
    )


@router.get("/matrix")
def get_crosswalk_matrix(
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    shadow_repo: Annotated[ShadowDataRepository, Depends(get_shadow_repository)],
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    trn_repo: Annotated[SQLiteTrainingRepository, Depends(get_training_repository)],
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    pg_repo: Annotated[SQLitePrivacyGateRepository, Depends(get_privacy_gate_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    matrix = _compute_matrix(
        rat_repo,
        shadow_repo,
        inc_repo,
        dsar_repo,
        vendor_repo,
        risk_repo,
        ret_repo,
        trn_repo,
        capa_repo,
        pg_repo,
        ledger_repo,
    )
    return build_audit_json_payload("crosswalk", CROSSWALK_RULES_VERSION, matrix.model_dump(mode="json"))


@router.get("/export")
def export_crosswalk_matrix(
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    shadow_repo: Annotated[ShadowDataRepository, Depends(get_shadow_repository)],
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    trn_repo: Annotated[SQLiteTrainingRepository, Depends(get_training_repository)],
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    pg_repo: Annotated[SQLitePrivacyGateRepository, Depends(get_privacy_gate_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["csv", "pdf"], Query(alias="format")] = "pdf",
) -> Response:
    matrix = _compute_matrix(
        rat_repo,
        shadow_repo,
        inc_repo,
        dsar_repo,
        vendor_repo,
        risk_repo,
        ret_repo,
        trn_repo,
        capa_repo,
        pg_repo,
        ledger_repo,
    )
    if export_format == "csv":
        return Response(
            content=export_crosswalk_to_csv(matrix).encode("utf-8"),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="crosswalk_multinormativo.csv"'},
        )
    pdf_bytes = build_crosswalk_pdf(matrix, manager.get_active_workspace())
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="crosswalk_multinormativo.pdf"'},
    )
