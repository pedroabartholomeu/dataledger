import json
import sqlite3
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from backend.core.audit_ledger import SQLiteAuditLedgerRepository
from backend.core.database import resolve_sqlite_target
from backend.modules.capa.repository import SQLiteCAPARepository
from backend.modules.crosswalk.rules import evaluate_compliance_crosswalk
from backend.modules.dpo_opinions.repository import SQLiteDPOOpinionRepository
from backend.modules.dsar_ops.analytics import compute_privacy_ops_kpis
from backend.modules.dsar_ops.repository import SQLiteDSARRepository
from backend.modules.evidence_vault.repository import SQLiteEvidenceVaultRepository
from backend.modules.incidents.repository import SQLiteIncidentRepository
from backend.modules.privacy_gate.repository import SQLitePrivacyGateRepository
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.rat_grc.risk_repository import SQLiteRATRiskRepository
from backend.modules.retention.repository import SQLiteRetentionRepository
from backend.modules.shadow_data.repository import SQLiteShadowDataRepository
from backend.modules.training.repository import SQLiteTrainingRepository
from backend.modules.vendors.repository import SQLiteVendorRepository

SnapshotSourceType = Literal["dossier_zip", "annual_report"]


class AuditSnapshotRecord(BaseModel):
    snapshot_id: str
    source_type: SnapshotSourceType
    created_at_utc: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    ledger_head_hash: str
    metrics: dict[str, Any]


class AuditSnapshotDiff(BaseModel):
    baseline_snapshot_id: str
    baseline_source_type: SnapshotSourceType
    baseline_created_at_utc: str
    baseline_ledger_head_hash: str
    current_ledger_head_hash: str
    compared_at_utc: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    rat_added_ids: list[str]
    rat_removed_ids: list[str]
    rat_delta: int
    vendors_regularized_delta: int
    capa_closed_delta: int
    crosswalk_gaps_delta: int
    crosswalk_score_delta: float
    opinions_risk_assumed_delta: int
    evidences_delta: int
    baseline_metrics: dict[str, Any]
    current_metrics: dict[str, Any]
    requires_human_review: bool = True


class SQLiteAuditSnapshotRepository:
    """Repositorio SQLite de instantáneas ligeras de auditoría sin PII."""

    def __init__(self, database_url: str) -> None:
        self._db_target = resolve_sqlite_target(database_url)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_target)
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_snapshots (
                    snapshot_id TEXT PRIMARY KEY,
                    source_type TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    ledger_head_hash TEXT NOT NULL,
                    metrics_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _row_to_model(self, row: sqlite3.Row) -> AuditSnapshotRecord:
        return AuditSnapshotRecord(
            snapshot_id=str(row["snapshot_id"]),
            source_type=row["source_type"],
            created_at_utc=str(row["created_at_utc"]),
            ledger_head_hash=str(row["ledger_head_hash"]),
            metrics=json.loads(str(row["metrics_json"] or "{}")),
        )

    def _next_snapshot_id(self, conn: sqlite3.Connection) -> str:
        rows = conn.execute("SELECT snapshot_id FROM audit_snapshots").fetchall()
        max_num = 0
        for r in rows:
            raw = str(r["snapshot_id"])
            if raw.startswith("SNAP-"):
                suffix = raw.split("-", 1)[1]
                if suffix.isdigit():
                    max_num = max(max_num, int(suffix))
        return f"SNAP-{max_num + 1:03d}"

    def save_snapshot(
        self,
        *,
        source_type: SnapshotSourceType,
        ledger_head_hash: str,
        metrics: dict[str, Any],
        snapshot_id: str | None = None,
        created_at_utc: str | None = None,
    ) -> AuditSnapshotRecord:
        self.init_schema()
        ts = created_at_utc or datetime.now(UTC).isoformat()
        with self._connect() as conn:
            assigned_id = snapshot_id or self._next_snapshot_id(conn)
            conn.execute(
                """
                INSERT INTO audit_snapshots (
                    snapshot_id, source_type, created_at_utc, ledger_head_hash, metrics_json
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    assigned_id,
                    source_type,
                    ts,
                    ledger_head_hash,
                    json.dumps(metrics, sort_keys=True, ensure_ascii=False),
                ),
            )
            conn.commit()
        rec = self.get(assigned_id)
        if rec is None:
            raise RuntimeError(f"No se pudo recuperar el snapshot {assigned_id}")
        return rec

    def list_snapshots(self) -> list[AuditSnapshotRecord]:
        self.init_schema()
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_snapshots ORDER BY created_at_utc DESC, snapshot_id DESC"
            ).fetchall()
        return [self._row_to_model(r) for r in rows]

    def get(self, snapshot_id: str) -> AuditSnapshotRecord | None:
        self.init_schema()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM audit_snapshots WHERE snapshot_id = ?",
                (snapshot_id,),
            ).fetchone()
        return self._row_to_model(row) if row else None

    def get_latest_by_source(self, source_type: SnapshotSourceType) -> AuditSnapshotRecord | None:
        self.init_schema()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM audit_snapshots WHERE source_type = ? ORDER BY created_at_utc DESC, snapshot_id DESC LIMIT 1",
                (source_type,),
            ).fetchone()
        return self._row_to_model(row) if row else None


def capture_workspace_metrics(database_url: str) -> tuple[dict[str, Any], str]:
    """Captura métricas deterministas agregadas (sin PII) y el head_hash del ledger."""
    rat_repo = SQLiteRATRepository(database_url=database_url)
    risk_repo = SQLiteRATRiskRepository(database_url=database_url)
    shadow_repo = SQLiteShadowDataRepository(database_url=database_url)
    inc_repo = SQLiteIncidentRepository(database_url=database_url)
    dsar_repo = SQLiteDSARRepository(database_url=database_url)
    vendor_repo = SQLiteVendorRepository(database_url=database_url)
    capa_repo = SQLiteCAPARepository(database_url=database_url)
    ret_repo = SQLiteRetentionRepository(database_url=database_url)
    trn_repo = SQLiteTrainingRepository(database_url=database_url)
    pg_repo = SQLitePrivacyGateRepository(database_url=database_url)
    opinion_repo = SQLiteDPOOpinionRepository(database_url=database_url)
    ev_repo = SQLiteEvidenceVaultRepository(database_url=database_url)
    ledger_repo = SQLiteAuditLedgerRepository(database_url=database_url)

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
        ev_repo,
        ledger_repo,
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
    opinions = opinion_repo.list_all()
    evidences = ev_repo.list_items()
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
        dpo_opinions=opinions,
        framework_scores=[s.model_dump(mode="json") for s in crosswalk.framework_scores],
    )

    gap_count = sum(1 for c in crosswalk.controls if c.status == "gap")
    capa_closed = sum(1 for a in capa_list if a.status == "verified_closed")
    vendors_signed = sum(1 for v in vendor_list if v.dpa_status == "signed")

    metrics: dict[str, Any] = {
        "rat_ids": sorted(a.id for a in rat_list),
        "rat_count": len(rat_list),
        "rat_validated_count": sum(1 for a in rat_list if a.dpo_validated),
        "vendors_count": len(vendor_list),
        "vendors_dpa_signed_count": vendors_signed,
        "capa_total": len(capa_list),
        "capa_closed_count": capa_closed,
        "crosswalk_overall_pct": crosswalk.overall_coverage_pct,
        "crosswalk_gap_count": gap_count,
        "dsar_total": kpis.dsar_total_requests,
        "dsar_overdue": kpis.dsar_overdue_count,
        "incidents_total": kpis.incidents_total_tickets,
        "opinions_total": len(opinions),
        "opinions_risk_assumed": sum(1 for o in opinions if o.is_high_risk_assumed),
        "evidences_count": len(evidences),
        "training_expired_count": kpis.training_expired_count,
        "retention_overdue_count": kpis.retention_overdue_count,
    }
    return metrics, ledger_ver.head_hash


def compute_snapshot_diff(
    baseline: AuditSnapshotRecord,
    current_metrics: dict[str, Any],
    current_head_hash: str,
) -> AuditSnapshotDiff:
    old = baseline.metrics
    old_rats = set(old.get("rat_ids", []))
    new_rats = set(current_metrics.get("rat_ids", []))
    return AuditSnapshotDiff(
        baseline_snapshot_id=baseline.snapshot_id,
        baseline_source_type=baseline.source_type,
        baseline_created_at_utc=baseline.created_at_utc,
        baseline_ledger_head_hash=baseline.ledger_head_hash,
        current_ledger_head_hash=current_head_hash,
        rat_added_ids=sorted(new_rats - old_rats),
        rat_removed_ids=sorted(old_rats - new_rats),
        rat_delta=int(current_metrics.get("rat_count", 0)) - int(old.get("rat_count", 0)),
        vendors_regularized_delta=(
            int(current_metrics.get("vendors_dpa_signed_count", 0))
            - int(old.get("vendors_dpa_signed_count", 0))
        ),
        capa_closed_delta=(
            int(current_metrics.get("capa_closed_count", 0))
            - int(old.get("capa_closed_count", 0))
        ),
        crosswalk_gaps_delta=(
            int(current_metrics.get("crosswalk_gap_count", 0))
            - int(old.get("crosswalk_gap_count", 0))
        ),
        crosswalk_score_delta=round(
            float(current_metrics.get("crosswalk_overall_pct", 0.0))
            - float(old.get("crosswalk_overall_pct", 0.0)),
            1,
        ),
        opinions_risk_assumed_delta=(
            int(current_metrics.get("opinions_risk_assumed", 0))
            - int(old.get("opinions_risk_assumed", 0))
        ),
        evidences_delta=(
            int(current_metrics.get("evidences_count", 0))
            - int(old.get("evidences_count", 0))
        ),
        baseline_metrics=old,
        current_metrics=current_metrics,
    )
