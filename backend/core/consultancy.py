from typing import Any

from backend.core.audit_ledger import SQLiteAuditLedgerRepository
from backend.core.workspaces import WorkspaceManager
from backend.modules.annual_report.snapshots import SQLiteAuditSnapshotRepository
from backend.modules.capa.repository import SQLiteCAPARepository
from backend.modules.crosswalk.rules import evaluate_compliance_crosswalk
from backend.modules.dpo_opinions.repository import SQLiteDPOOpinionRepository
from backend.modules.dsar_ops.analytics import compute_privacy_ops_kpis
from backend.modules.dsar_ops.repository import SQLiteDSARRepository
from backend.modules.incidents.repository import SQLiteIncidentRepository
from backend.modules.privacy_gate.repository import SQLitePrivacyGateRepository
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.rat_grc.risk_repository import SQLiteRATRiskRepository
from backend.modules.retention.repository import SQLiteRetentionRepository
from backend.modules.shadow_data.repository import SQLiteShadowDataRepository
from backend.modules.training.repository import SQLiteTrainingRepository
from backend.modules.vendors.repository import SQLiteVendorRepository

CONSULTANCY_RULES_VERSION = "1.0.0"


def _evaluate_workspace_row(
    manager: WorkspaceManager,
    meta: dict[str, Any],
) -> dict[str, Any]:
    ws_name = str(meta["name"])
    db_url = manager.get_workspace_database_url(ws_name)

    rat_repo = SQLiteRATRepository(database_url=db_url)
    risk_repo = SQLiteRATRiskRepository(database_url=db_url)
    shadow_repo = SQLiteShadowDataRepository(database_url=db_url)
    inc_repo = SQLiteIncidentRepository(database_url=db_url)
    dsar_repo = SQLiteDSARRepository(database_url=db_url)
    vendor_repo = SQLiteVendorRepository(database_url=db_url)
    capa_repo = SQLiteCAPARepository(database_url=db_url)
    ret_repo = SQLiteRetentionRepository(database_url=db_url)
    trn_repo = SQLiteTrainingRepository(database_url=db_url)
    pg_repo = SQLitePrivacyGateRepository(database_url=db_url)
    opinion_repo = SQLiteDPOOpinionRepository(database_url=db_url)
    ledger_repo = SQLiteAuditLedgerRepository(database_url=db_url)
    snapshot_repo = SQLiteAuditSnapshotRepository(database_url=db_url)

    for repo in (
        rat_repo,
        risk_repo,
        shadow_repo,
        inc_repo,
        dsar_repo,
        vendor_repo,
        capa_repo,
        ret_repo,
        trn_repo,
        pg_repo,
        opinion_repo,
        ledger_repo,
        snapshot_repo,
    ):
        repo.init_schema()

    rat_list = rat_repo.list_all()
    shadow_list = shadow_repo.list_all()
    inc_list = inc_repo.list_all()
    dsar_list = dsar_repo.list_all()
    vendor_list = vendor_repo.list_all()
    dpia_map = rat_repo.list_latest_dpia_by_activity()
    ai_map = rat_repo.list_latest_ai_act_by_activity()
    tia_map = vendor_repo.list_latest_tia_by_vendor()
    capa_list = capa_repo.list_actions()
    dpia_full_map = risk_repo.list_latest_dpia_full_by_activity()
    lia_map = risk_repo.list_latest_lia_by_activity()
    toms_map = risk_repo.list_toms_by_activity()
    vsec_map = vendor_repo.list_security_postures()
    ret_map = ret_repo.list_schedules()
    trn_list = trn_repo.list_all()
    pg_list = pg_repo.list_all()
    opinions_list = opinion_repo.list_all()
    ledger_ver = ledger_repo.verify_chain()

    crosswalk = evaluate_compliance_crosswalk(
        rat_activities=rat_list,
        shadow_scans=shadow_list,
        incident_tickets=inc_list,
        dsar_requests=dsar_list,
        vendors=vendor_list,
        dpia_by_activity=dpia_map,
        dpia_full_by_activity=dpia_full_map,
        lia_by_activity=lia_map,
        toms_by_activity=toms_map,
        ai_act_by_activity=ai_map,
        tia_by_vendor=tia_map,
        vendor_security_by_vendor=vsec_map,
        retention_by_activity=ret_map,
        training_sessions=trn_list,
        capa_actions=capa_list,
        privacy_gate_assessments=pg_list,
        ledger_verification=ledger_ver,
    )
    kpis = compute_privacy_ops_kpis(
        dsar_requests=dsar_list,
        rat_activities=rat_list,
        shadow_scans=shadow_list,
        incident_tickets=inc_list,
        vendors=vendor_list,
        dpia_screenings_by_activity=dpia_map,
        tia_assessments_by_vendor=tia_map,
        ai_act_by_activity=ai_map,
        capa_actions=capa_list,
        dpia_full_by_activity=dpia_full_map,
        lia_by_activity=lia_map,
        toms_by_activity=toms_map,
        vendor_security_by_vendor=vsec_map,
        retention_by_activity=ret_map,
        training_sessions=trn_list,
        privacy_gate_assessments=pg_list,
        dpo_opinions=opinions_list,
    )

    vendors_dpa_critical = sum(
        1
        for v in vendor_list
        if v.dpa_status in {"missing", "expired"} and (v.criticality == "high" or bool(v.linked_rat_ids))
    )
    breakdown = {
        "dsar_overdue": kpis.dsar_overdue_count,
        "incidents_urgent": kpis.incidents_urgent_clocks,
        "vendors_dpa_critical": vendors_dpa_critical,
        "retention_overdue": kpis.retention_overdue_count,
        "opinions_risk_assumed": kpis.opinions_risk_assumed_count,
    }
    critical_alerts_count = sum(breakdown.values())

    last_dossier_snap = snapshot_repo.get_latest_by_source("dossier_zip")
    last_dossier_at = last_dossier_snap.created_at_utc if last_dossier_snap else None
    if last_dossier_at is None:
        dossier_events = [
            ev
            for ev in ledger_repo.list_all_ordered()
            if ev.module == "dossier" and ev.action == "dossier.exported"
        ]
        if dossier_events:
            last_dossier_at = dossier_events[-1].occurred_at_utc

    return {
        "name": ws_name,
        "is_demo": bool(meta["is_demo"]),
        "is_active": bool(meta["is_active"]),
        "size_bytes": int(meta["size_bytes"]),
        "updated_at_utc": str(meta["updated_at_utc"]),
        "overall_compliance_pct": crosswalk.overall_coverage_pct,
        "critical_alerts_count": critical_alerts_count,
        "alerts_breakdown": breakdown,
        "ledger_status": ledger_ver.status,
        "ledger_events_count": ledger_ver.total_events,
        "last_dossier_exported_at_utc": last_dossier_at,
        "rat_count": len(rat_list),
        "vendors_count": len(vendor_list),
    }


def build_multi_workspace_overview(manager: WorkspaceManager) -> dict[str, Any]:
    """Consolida métricas ejecutivas de todos los workspaces locales para DPO Externo."""
    workspaces = manager.list_workspaces()
    rows = [_evaluate_workspace_row(manager, meta) for meta in workspaces]
    client_rows = [r for r in rows if not r["is_demo"]]
    avg_compliance = (
        round(sum(r["overall_compliance_pct"] for r in client_rows) / len(client_rows), 1)
        if client_rows
        else (rows[0]["overall_compliance_pct"] if rows else 0.0)
    )
    return {
        "rules_version": CONSULTANCY_RULES_VERSION,
        "active_workspace": manager.get_active_workspace(),
        "total_workspaces": len(rows),
        "client_workspaces_count": len(client_rows),
        "total_critical_alerts": sum(r["critical_alerts_count"] for r in rows),
        "avg_client_compliance_pct": avg_compliance,
        "workspaces": rows,
        "requires_human_review": True,
    }
