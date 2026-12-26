import hashlib
import io
import json
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from backend.core.audit_ledger import (
    LEDGER_RULES_VERSION,
    SQLiteAuditLedgerRepository,
    record_ledger_event,
)
from backend.core.exporters import export_rat_to_csv, export_to_json_str
from backend.core.pdf_governance_reports import build_capa_pdf, build_ledger_pdf
from backend.core.pdf_reports import (
    build_executive_analytics_pdf,
    build_rat_pdf,
    build_vendors_pdf,
)
from backend.modules.annual_report.snapshots import (
    SQLiteAuditSnapshotRepository,
    capture_workspace_metrics,
)
from backend.modules.capa.exporters import export_capa_to_csv
from backend.modules.capa.repository import SQLiteCAPARepository
from backend.modules.capa.rules import CAPA_RULES_VERSION
from backend.modules.crosswalk.exporters import build_crosswalk_pdf, export_crosswalk_to_csv
from backend.modules.crosswalk.rules import evaluate_compliance_crosswalk
from backend.modules.dpo_opinions.exporters import (
    build_opinion_pdf,
    build_opinions_summary_pdf,
    export_opinions_to_csv,
)
from backend.modules.dpo_opinions.repository import SQLiteDPOOpinionRepository
from backend.modules.dsar_ops.analytics import compute_privacy_ops_kpis
from backend.modules.dsar_ops.repository import DSARRepository
from backend.modules.dsar_ops.rules import DSAR_RULES_VERSION
from backend.modules.evidence_vault.repository import SQLiteEvidenceVaultRepository
from backend.modules.evidence_vault.storage import read_evidence_file, verify_evidence_on_disk
from backend.modules.incidents.repository import IncidentRepository
from backend.modules.privacy_gate.repository import SQLitePrivacyGateRepository
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.risk_repository import SQLiteRATRiskRepository
from backend.modules.rat_grc.rules import RULES_VERSION, evaluate_treatment_compliance
from backend.modules.rat_grc.toms_rules import evaluate_toms_controls
from backend.modules.retention.exporters import (
    build_retention_schedule_pdf,
    export_retention_to_csv,
)
from backend.modules.retention.repository import SQLiteRetentionRepository
from backend.modules.retention.rules import RETENTION_RULES_VERSION, evaluate_retention_schedule
from backend.modules.shadow_data.repository import ShadowDataRepository
from backend.modules.training.exporters import build_training_pdf, export_training_to_csv
from backend.modules.training.repository import SQLiteTrainingRepository
from backend.modules.training.rules import TRAINING_RULES_VERSION, evaluate_training_session
from backend.modules.vendors.exporters import export_vendors_to_csv
from backend.modules.vendors.repository import VendorRepository
from backend.modules.vendors.rules import VENDOR_RULES_VERSION, evaluate_vendor_compliance
from backend.modules.vendors.security_rules import evaluate_vendor_security_posture

DATALEDGER_VERSION = "8.0.0"


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_aepd_dossier_zip(
    *,
    workspace_name: str,
    rat_repo: RATRepository,
    shadow_repo: ShadowDataRepository,
    inc_repo: IncidentRepository,
    dsar_repo: DSARRepository,
    vendor_repo: VendorRepository,
    capa_repo: SQLiteCAPARepository,
    ledger_repo: SQLiteAuditLedgerRepository,
    risk_repo: SQLiteRATRiskRepository | None = None,
    ret_repo: SQLiteRetentionRepository | None = None,
    trn_repo: SQLiteTrainingRepository | None = None,
    pg_repo: SQLitePrivacyGateRepository | None = None,
    opinion_repo: SQLiteDPOOpinionRepository | None = None,
    evidence_repo: SQLiteEvidenceVaultRepository | None = None,
    evidences_dir: Path | None = None,
    snapshot_repo: SQLiteAuditSnapshotRepository | None = None,
    database_url: str | None = None,
) -> tuple[str, bytes, dict[str, Any]]:
    """Genera un Dossier de Inspeccion AEPD en memoria (.zip) con manifest SHA-256."""
    now_utc = datetime.now(UTC)
    stamp = now_utc.strftime("%Y%m%d")
    filename = f"DataLedger_Dossier_{workspace_name}_{stamp}.zip"

    rat_activities = rat_repo.list_all()
    dpia_map = rat_repo.list_latest_dpia_by_activity()
    ai_act_map = rat_repo.list_latest_ai_act_by_activity()
    vendors = vendor_repo.list_all()
    tia_map = vendor_repo.list_latest_tia_by_vendor()
    capa_actions = capa_repo.list_actions()
    dsar_requests = dsar_repo.list_all()
    shadow_scans = shadow_repo.list_all()
    incident_tickets = inc_repo.list_all()
    dpia_full_map = risk_repo.list_latest_dpia_full_by_activity() if risk_repo else {}
    lia_map = risk_repo.list_latest_lia_by_activity() if risk_repo else {}
    toms_map = risk_repo.list_toms_by_activity() if risk_repo else {}
    ret_map = ret_repo.list_schedules() if ret_repo else {}
    trn_list = trn_repo.list_all() if trn_repo else []
    pg_list = pg_repo.list_all() if pg_repo else []
    opinions_list = opinion_repo.list_all() if opinion_repo else []
    evidence_items = evidence_repo.list_items() if evidence_repo else []
    vendor_sec_map = vendor_repo.list_security_postures()

    # Sella primero la exportacion para que conste en el propio audit_ledger.json
    sealed_event = record_ledger_event(
        ledger_repo,
        module="dossier",
        action="dossier.exported",
        entity_id=filename,
        actor="dpo",
        payload_summary={
            "workspace": workspace_name,
            "rat_count": len(rat_activities),
            "vendors_count": len(vendors),
            "capa_count": len(capa_actions),
        },
    )

    kpis = compute_privacy_ops_kpis(
        dsar_requests=dsar_requests,
        rat_activities=rat_activities,
        shadow_scans=shadow_scans,
        incident_tickets=incident_tickets,
        vendors=vendors,
        dpia_screenings_by_activity=dpia_map,
        tia_assessments_by_vendor=tia_map,
        ai_act_by_activity=ai_act_map,
        capa_actions=capa_actions,
        dpia_full_by_activity=dpia_full_map,
        lia_by_activity=lia_map,
        toms_by_activity=toms_map,
        vendor_security_by_vendor=vendor_sec_map,
        retention_by_activity=ret_map,
        training_sessions=trn_list,
        privacy_gate_assessments=pg_list,
        dpo_opinions=opinions_list,
    ).model_dump(mode="json")

    crosswalk_matrix = evaluate_compliance_crosswalk(
        rat_activities=rat_activities,
        shadow_scans=shadow_scans,
        incident_tickets=incident_tickets,
        dsar_requests=dsar_requests,
        vendors=vendors,
        dpia_by_activity=dpia_map,
        dpia_full_by_activity=dpia_full_map,
        lia_by_activity=lia_map,
        toms_by_activity=toms_map,
        ai_act_by_activity=ai_act_map,
        tia_by_vendor=tia_map,
        vendor_security_by_vendor=vendor_sec_map,
        retention_by_activity=ret_map,
        training_sessions=trn_list,
        capa_actions=capa_actions,
        privacy_gate_assessments=pg_list,
        ledger_verification=ledger_repo.verify_chain(),
    )
    kpis["framework_scores"] = [
        s.model_dump(mode="json") for s in crosswalk_matrix.framework_scores
    ]

    rat_entries = [
        {
            "activity": act.model_dump(mode="json"),
            "findings": [f.model_dump(mode="json") for f in evaluate_treatment_compliance(act)],
            "latest_dpia_screening": (
                dpia_map[act.id].model_dump(mode="json") if act.id in dpia_map else None
            ),
            "latest_ai_act_assessment": (
                ai_act_map[act.id].model_dump(mode="json") if act.id in ai_act_map else None
            ),
        }
        for act in rat_activities
    ]

    vendor_entries = [
        {
            "vendor": v.model_dump(mode="json"),
            "signals": [
                s.model_dump(mode="json") for s in evaluate_vendor_compliance(v, rat_activities)
            ],
            "latest_tia": tia_map[v.id].model_dump(mode="json") if v.id in tia_map else None,
        }
        for v in vendors
    ]

    capa_dicts = [a.model_dump(mode="json") for a in capa_actions]
    ledger_events = [ev.model_dump(mode="json") for ev in ledger_repo.list_all_ordered()]
    ledger_verification = ledger_repo.verify_chain().model_dump(mode="json")

    risk_snapshot = {
        "dpia_full_latest": {
            aid: res.model_dump(mode="json") for aid, res in dpia_full_map.items()
        },
        "lia_latest": {aid: res.model_dump(mode="json") for aid, res in lia_map.items()},
        "toms_controls": {
            aid: {
                "record": rec.model_dump(mode="json"),
                "signals": [
                    s.model_dump(mode="json")
                    for s in evaluate_toms_controls(act, rec)
                ],
            }
            for act in rat_activities
            if (rec := toms_map.get(act.id)) is not None
            for aid in (act.id,)
        },
        "vendor_security_posture": {
            v.id: {
                "posture": posture.model_dump(mode="json"),
                "signals": [
                    s.model_dump(mode="json")
                    for s in evaluate_vendor_security_posture(v, rat_activities, posture)
                ],
            }
            for v in vendors
            if (posture := vendor_sec_map.get(v.id)) is not None
        },
    }

    files: dict[str, bytes] = {
        "01_Resumen_Ejecutivo/resumen_ejecutivo.pdf": build_executive_analytics_pdf(
            kpis, workspace_name, DSAR_RULES_VERSION
        ),
        "02_RAT_y_EIPD_AI_Act/rat_oficial.pdf": build_rat_pdf(
            rat_entries, workspace_name, RULES_VERSION
        ),
        "02_RAT_y_EIPD_AI_Act/rat_datos.csv": export_rat_to_csv(
            rat_entries, RULES_VERSION
        ).encode("utf-8"),
        "02_RAT_y_EIPD_AI_Act/riesgos_dpia_lia_toms.json": json.dumps(
            risk_snapshot, indent=2, ensure_ascii=False, sort_keys=True
        ).encode("utf-8"),
        "03_Proveedores_y_TIA/proveedores_tia.pdf": build_vendors_pdf(
            vendor_entries, workspace_name, VENDOR_RULES_VERSION
        ),
        "03_Proveedores_y_TIA/proveedores.csv": export_vendors_to_csv(vendor_entries).encode(
            "utf-8"
        ),
        "04_Planes_CAPA/planes_accion_capa.pdf": build_capa_pdf(
            capa_dicts, workspace_name, CAPA_RULES_VERSION
        ),
        "04_Planes_CAPA/capa.csv": export_capa_to_csv(capa_actions).encode("utf-8"),
        "05_Libro_Mayor_SHA256/audit_ledger.pdf": build_ledger_pdf(
            ledger_events, ledger_verification, workspace_name, LEDGER_RULES_VERSION
        ),
        "05_Libro_Mayor_SHA256/audit_ledger.json": export_to_json_str(
            "audit_ledger",
            LEDGER_RULES_VERSION,
            {"verification": ledger_verification, "events": ledger_events},
        ).encode("utf-8"),
        "06_Retencion_y_Bloqueo/calendario_retencion.pdf": build_retention_schedule_pdf(
            [
                {
                    "activity_id": act.id,
                    "activity_name": act.name,
                    "schedule": ret_map[act.id].model_dump(mode="json") if act.id in ret_map else None,
                    "evaluation": (
                        evaluate_retention_schedule(ret_map[act.id]).model_dump(mode="json")
                        if act.id in ret_map
                        else None
                    ),
                    "certificates_count": len(ret_repo.list_certificates(act.id)) if ret_repo else 0,
                }
                for act in rat_activities
            ],
            workspace_name,
            RETENTION_RULES_VERSION,
        ),
        "06_Retencion_y_Bloqueo/retencion.csv": export_retention_to_csv(
            [
                {
                    "activity_id": act.id,
                    "activity_name": act.name,
                    "schedule": ret_map[act.id].model_dump(mode="json") if act.id in ret_map else None,
                    "evaluation": (
                        evaluate_retention_schedule(ret_map[act.id]).model_dump(mode="json")
                        if act.id in ret_map
                        else None
                    ),
                    "certificates_count": len(ret_repo.list_certificates(act.id)) if ret_repo else 0,
                }
                for act in rat_activities
            ]
        ).encode("utf-8"),
        "07_Formacion_Art39/formacion_concienciacion.pdf": build_training_pdf(
            [
                {
                    "session": s.model_dump(mode="json"),
                    "evaluation": evaluate_training_session(s).model_dump(mode="json"),
                }
                for s in trn_list
            ],
            workspace_name,
            TRAINING_RULES_VERSION,
        ),
        "07_Formacion_Art39/formacion.csv": export_training_to_csv(
            [
                {
                    "session": s.model_dump(mode="json"),
                    "evaluation": evaluate_training_session(s).model_dump(mode="json"),
                }
                for s in trn_list
            ]
        ).encode("utf-8"),
        "08_Matriz_Multinormativa/crosswalk_multinormativo.pdf": build_crosswalk_pdf(
            crosswalk_matrix,
            workspace_name,
        ),
        "08_Matriz_Multinormativa/crosswalk.csv": export_crosswalk_to_csv(
            crosswalk_matrix
        ).encode("utf-8"),
        "08_Dictamenes_DPO/dictamenes_dpo.pdf": build_opinions_summary_pdf(
            opinions_list,
            workspace_name,
        ),
        "08_Dictamenes_DPO/dictamenes_dpo.csv": export_opinions_to_csv(
            opinions_list
        ).encode("utf-8"),
    }

    for opinion in opinions_list:
        files[f"08_Dictamenes_DPO/{opinion.opinion_id}.pdf"] = build_opinion_pdf(
            opinion, workspace_name
        )

    evidence_inventory: list[dict[str, Any]] = []
    for ev in evidence_items:
        ver_status = "unverified"
        if evidences_dir is not None:
            ver = verify_evidence_on_disk(evidences_dir, ev)
            ver_status = ver.status
            if ver.status in {"verified", "tampered"}:
                try:
                    raw_ev = read_evidence_file(evidences_dir, ev.stored_filename)
                    files[f"09_Boveda_Evidencias/{ev.stored_filename}"] = raw_ev
                except FileNotFoundError:
                    ver_status = "missing"
        evidence_inventory.append(
            {
                "evidence_id": ev.evidence_id,
                "entity_type": ev.entity_type,
                "entity_id": ev.entity_id,
                "original_filename": ev.original_filename,
                "stored_filename": ev.stored_filename,
                "size_bytes": ev.size_bytes,
                "sha256_hash": ev.sha256_hash,
                "uploaded_at_utc": ev.uploaded_at_utc,
                "integrity_status": ver_status,
            }
        )
    files["09_Boveda_Evidencias/inventario_evidencias.json"] = json.dumps(
        {
            "workspace": workspace_name,
            "count": len(evidence_inventory),
            "items": evidence_inventory,
        },
        indent=2,
        ensure_ascii=False,
        sort_keys=True,
    ).encode("utf-8")

    if snapshot_repo is not None and database_url:
        snap_metrics, snap_head = capture_workspace_metrics(database_url)
        snapshot_repo.save_snapshot(
            source_type="dossier_zip",
            ledger_head_hash=snap_head,
            metrics=snap_metrics,
        )

    manifest: dict[str, Any] = {
        "product": "DataLedger",
        "version": DATALEDGER_VERSION,
        "workspace": workspace_name,
        "generated_at_utc": now_utc.isoformat(),
        "ledger_sealed_seq_id": sealed_event.seq_id,
        "ledger_head_hash": ledger_verification["head_hash"],
        "ledger_verification_status": ledger_verification["status"],
        "requires_human_review": True,
        "files": [
            {
                "path": path,
                "size_bytes": len(content),
                "sha256": _sha256_hex(content),
            }
            for path, content in files.items()
        ],
    }

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path, content in files.items():
            zf.writestr(path, content)
        zf.writestr(
            "manifest.json",
            json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True).encode("utf-8"),
        )

    return filename, zip_buf.getvalue(), manifest
