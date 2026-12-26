from typing import Annotated

from fastapi import APIRouter, Depends, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
)
from backend.core.dossier_exporter import build_aepd_dossier_zip
from backend.core.logging_config import get_logger
from backend.core.pre_inspection import evaluate_pre_inspection
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.annual_report.router import get_audit_snapshot_repository
from backend.modules.annual_report.snapshots import SQLiteAuditSnapshotRepository
from backend.modules.capa.repository import SQLiteCAPARepository
from backend.modules.capa.router import get_capa_repository
from backend.modules.dpo_opinions.repository import SQLiteDPOOpinionRepository
from backend.modules.dpo_opinions.router import get_dpo_opinion_repository
from backend.modules.dsar_ops.repository import DSARRepository
from backend.modules.dsar_ops.router import get_dsar_repository
from backend.modules.evidence_vault.repository import SQLiteEvidenceVaultRepository
from backend.modules.evidence_vault.router import get_evidence_vault_repository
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

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/dossier", tags=["Dossier de Inspeccion AEPD"])


@router.get("/pre-inspection")
def get_pre_inspection_status(
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    result = evaluate_pre_inspection(
        ledger_verification=ledger_repo.verify_chain(),
        dsar_requests=dsar_repo.list_all(),
        rat_activities=rat_repo.list_all(),
        incident_tickets=inc_repo.list_all(),
        inc_repo=inc_repo,
        vendors=vendor_repo.list_all(),
    )
    return {"data": result}


@router.post("/export")
def export_aepd_dossier(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    shadow_repo: Annotated[ShadowDataRepository, Depends(get_shadow_repository)],
    inc_repo: Annotated[IncidentRepository, Depends(get_incident_repository)],
    dsar_repo: Annotated[DSARRepository, Depends(get_dsar_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
    risk_repo: Annotated[SQLiteRATRiskRepository, Depends(get_rat_risk_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    trn_repo: Annotated[SQLiteTrainingRepository, Depends(get_training_repository)],
    pg_repo: Annotated[SQLitePrivacyGateRepository, Depends(get_privacy_gate_repository)],
    opinion_repo: Annotated[SQLiteDPOOpinionRepository, Depends(get_dpo_opinion_repository)],
    evidence_repo: Annotated[
        SQLiteEvidenceVaultRepository, Depends(get_evidence_vault_repository)
    ],
    snapshot_repo: Annotated[
        SQLiteAuditSnapshotRepository, Depends(get_audit_snapshot_repository)
    ],
) -> Response:
    workspace_name = manager.get_active_workspace()
    filename, zip_bytes, manifest = build_aepd_dossier_zip(
        workspace_name=workspace_name,
        rat_repo=rat_repo,
        shadow_repo=shadow_repo,
        inc_repo=inc_repo,
        dsar_repo=dsar_repo,
        vendor_repo=vendor_repo,
        capa_repo=capa_repo,
        ledger_repo=ledger_repo,
        risk_repo=risk_repo,
        ret_repo=ret_repo,
        trn_repo=trn_repo,
        pg_repo=pg_repo,
        opinion_repo=opinion_repo,
        evidence_repo=evidence_repo,
        evidences_dir=manager.get_workspace_evidences_dir(workspace_name),
        snapshot_repo=snapshot_repo,
        database_url=manager.get_active_database_url(),
    )
    logger.info(
        "dossier_exported workspace=%s bytes=%d files=%d",
        workspace_name,
        len(zip_bytes),
        len(manifest["files"]),
    )
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
