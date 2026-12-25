from datetime import UTC, datetime

from backend.core.audit_ledger import LedgerVerificationResult
from backend.modules.capa.models import CAPAAction
from backend.modules.crosswalk.models import (
    CrosswalkControlResult,
    CrosswalkMatrixResult,
    FrameworkId,
    FrameworkScoreSummary,
)
from backend.modules.crosswalk.ops_controls import evaluate_ops_controls
from backend.modules.crosswalk.ops_controls import make_control as _make_control
from backend.modules.dsar_ops.models import DSARRequest
from backend.modules.incidents.models import SecurityIncidentTicket
from backend.modules.privacy_gate.models import PrivacyGateAssessment
from backend.modules.rat_grc.ai_act import AIActAssessmentResult
from backend.modules.rat_grc.dpia import DPIAScreeningResult
from backend.modules.rat_grc.dpia_full import DPIAFullResult
from backend.modules.rat_grc.lia import LIAAssessmentResult
from backend.modules.rat_grc.lia_rules import uses_legitimate_interest
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.toms import TOMSControlsRecord
from backend.modules.rat_grc.toms_rules import evaluate_toms_controls
from backend.modules.retention.models import RetentionScheduleRecord
from backend.modules.retention.rules import evaluate_retention_schedule
from backend.modules.shadow_data.models import ShadowDataScanRecord
from backend.modules.training.models import TrainingSessionRecord
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.security_posture import VendorSecurityPostureRecord
from backend.modules.vendors.tia import TIAAssessmentResult

CROSSWALK_RULES_VERSION = "1.0.0"

FRAMEWORK_LABELS: dict[FrameworkId, str] = {
    "RGPD": "RGPD (UE 2016/679)",
    "LOPDGDD": "LOPDGDD (LO 3/2018)",
    "NIS2": "NIS2 (UE 2022/2555)",
    "ENS": "ENS (RD 311/2022)",
    "EU_AI_ACT": "EU AI Act (UE 2024/1689)",
}


def evaluate_compliance_crosswalk(
    *,
    rat_activities: list[TreatmentActivity],
    shadow_scans: list[ShadowDataScanRecord],
    incident_tickets: list[SecurityIncidentTicket],
    dsar_requests: list[DSARRequest],
    vendors: list[VendorProcessor],
    dpia_by_activity: dict[str, DPIAScreeningResult] | None = None,
    dpia_full_by_activity: dict[str, DPIAFullResult] | None = None,
    lia_by_activity: dict[str, LIAAssessmentResult] | None = None,
    toms_by_activity: dict[str, TOMSControlsRecord] | None = None,
    ai_act_by_activity: dict[str, AIActAssessmentResult] | None = None,
    tia_by_vendor: dict[str, TIAAssessmentResult] | None = None,
    vendor_security_by_vendor: dict[str, VendorSecurityPostureRecord] | None = None,
    retention_by_activity: dict[str, RetentionScheduleRecord] | None = None,
    training_sessions: list[TrainingSessionRecord] | None = None,
    capa_actions: list[CAPAAction] | None = None,
    privacy_gate_assessments: list[PrivacyGateAssessment] | None = None,
    ledger_verification: LedgerVerificationResult | None = None,
) -> CrosswalkMatrixResult:
    """Evalua en vivo 16 controles multinormativos de solo lectura."""
    dpia_map = dpia_by_activity or {}
    dpia_full_map = dpia_full_by_activity or {}
    lia_map = lia_by_activity or {}
    toms_map = toms_by_activity or {}
    ai_map = ai_act_by_activity or {}
    tia_map = tia_by_vendor or {}
    vsec_map = vendor_security_by_vendor or {}
    ret_map = retention_by_activity or {}
    trn_list = training_sessions or []
    capas = capa_actions or []
    pg_list = privacy_gate_assessments or []

    n_rat = len(rat_activities)
    controls: list[CrosswalkControlResult] = []

    # CW-01: Inventario RAT
    controls.append(
        _make_control(
            control_id="CW-01",
            domain="Gobierno",
            title="Inventario de Actividades de Tratamiento (RAT)",
            pct=100.0 if n_rat > 0 else 0.0,
            applicable=True,
            evidence_count=n_rat,
            open_gaps_summary=(
                "Sin tratamientos registrados en el RAT." if n_rat == 0 else f"{n_rat} actividades activas."
            ),
            mapped_frameworks=[("RGPD", "Art. 30"), ("LOPDGDD", "Art. 31")],
            target_route="rat",
            capa_severity="high",
        )
    )

    # CW-02: Validacion DPO del RAT
    validated_rat = sum(1 for a in rat_activities if a.dpo_validated)
    cw02_pct = (validated_rat / n_rat * 100.0) if n_rat > 0 else 0.0
    controls.append(
        _make_control(
            control_id="CW-02",
            domain="Gobierno",
            title="Validación DPO y revisión periódica del RAT",
            pct=cw02_pct,
            applicable=n_rat > 0,
            evidence_count=validated_rat,
            open_gaps_summary=f"{n_rat - validated_rat} tratamientos pendientes de validación DPO.",
            mapped_frameworks=[("RGPD", "Arts. 24, 39.1.b"), ("LOPDGDD", "Art. 34")],
            target_route="rat",
            capa_severity="medium",
        )
    )

    # CW-03: Shadow Data
    pending_scans = sum(1 for s in shadow_scans if s.dpo_disposition == "pending")
    if not shadow_scans:
        cw03_pct, cw03_gap = 0.0, "No se han ejecutado escaneos de descubrimiento Shadow Data."
    else:
        resolved = len(shadow_scans) - pending_scans
        cw03_pct = resolved / len(shadow_scans) * 100.0
        cw03_gap = f"{pending_scans} escaneos pendientes de disposición DPO."
    controls.append(
        _make_control(
            control_id="CW-03",
            domain="Inventario",
            title="Descubrimiento de Shadow Data y minimización",
            pct=cw03_pct,
            applicable=True,
            evidence_count=len(shadow_scans),
            open_gaps_summary=cw03_gap,
            mapped_frameworks=[("RGPD", "Art. 5.1.c"), ("ENS", "mp.info.1")],
            target_route="shadow",
            capa_severity="medium",
        )
    )

    # CW-04: Cribado y EIPD
    screened = sum(1 for a in rat_activities if a.id in dpia_map)
    art36_pending = sum(
        1
        for a in rat_activities
        if a.id in dpia_full_map and dpia_full_map[a.id].prior_consultation_art36_required
    )
    cw04_pct = (screened / n_rat * 100.0) if n_rat > 0 else 0.0
    if art36_pending > 0:
        cw04_pct = max(0.0, cw04_pct - 25.0)
    controls.append(
        _make_control(
            control_id="CW-04",
            domain="Riesgo",
            title="Cribado y Evaluación de Impacto (EIPD / Art. 36)",
            pct=cw04_pct,
            applicable=n_rat > 0,
            evidence_count=screened + len(dpia_full_map),
            open_gaps_summary=(
                f"{n_rat - screened} sin cribado EIPD · {art36_pending} con consulta previa Art. 36."
            ),
            mapped_frameworks=[("RGPD", "Arts. 35, 36"), ("LOPDGDD", "Art. 28")],
            target_route="rat",
            capa_severity="high",
        )
    )

    # CW-05: LIA Art. 6.1.f
    li_rats = [a for a in rat_activities if uses_legitimate_interest(a)]
    lia_ok = sum(
        1
        for a in li_rats
        if a.id in lia_map and lia_map[a.id].outcome != "lia_failed_rely_on_other_basis"
    )
    cw05_pct = (lia_ok / len(li_rats) * 100.0) if li_rats else 0.0
    controls.append(
        _make_control(
            control_id="CW-05",
            domain="Riesgo",
            title="Ponderación de Interés Legítimo (LIA)",
            pct=cw05_pct,
            applicable=bool(li_rats),
            evidence_count=lia_ok,
            open_gaps_summary=(
                "Sin tratamientos basados en interés legítimo."
                if not li_rats
                else f"{len(li_rats) - lia_ok} tratamientos Art. 6.1.f sin LIA aprobada."
            ),
            mapped_frameworks=[("RGPD", "Art. 6.1.f")],
            target_route="rat",
            capa_severity="high",
        )
    )

    # CW-06: TOMs Art. 32 / ENS
    toms_clean = sum(
        1
        for a in rat_activities
        if a.id in toms_map and not any(s.severity == "critical" for s in evaluate_toms_controls(a, toms_map.get(a.id)))
    )
    cw06_pct = (toms_clean / n_rat * 100.0) if n_rat > 0 else 0.0
    controls.append(
        _make_control(
            control_id="CW-06",
            domain="Seguridad",
            title="Medidas Técnicas y Organizativas (TOMs / ENS)",
            pct=cw06_pct,
            applicable=n_rat > 0,
            evidence_count=len(toms_map),
            open_gaps_summary=f"{n_rat - toms_clean} tratamientos sin TOMs completos o con brechas críticas.",
            mapped_frameworks=[("RGPD", "Art. 32"), ("ENS", "Marco Operacional"), ("NIS2", "Art. 21.2")],
            target_route="rat",
            capa_severity="high",
        )
    )

    # CW-07: Retencion y Bloqueo Art. 32 LOPDGDD
    ret_ok = 0
    ret_overdue = 0
    for act in rat_activities:
        sched = ret_map.get(act.id)
        if sched is not None:
            ev = evaluate_retention_schedule(sched)
            if ev.alert_status in {"block_overdue", "deletion_overdue"}:
                ret_overdue += 1
            else:
                ret_ok += 1
    cw07_pct = (ret_ok / n_rat * 100.0) if n_rat > 0 else 0.0
    controls.append(
        _make_control(
            control_id="CW-07",
            domain="Ciclo de vida",
            title="Retención, conservación y bloqueo (Art. 32 LOPDGDD)",
            pct=cw07_pct,
            applicable=n_rat > 0,
            evidence_count=len(ret_map),
            open_gaps_summary=(
                f"{n_rat - len(ret_map)} sin calendario · {ret_overdue} hitos vencidos."
            ),
            mapped_frameworks=[("RGPD", "Art. 5.1.e"), ("LOPDGDD", "Art. 32")],
            target_route="retention",
            capa_severity="medium",
        )
    )

    # CW-08: Informacion por capas Art. 11/13/14
    notice_ready = sum(
        1 for a in rat_activities if (a.purpose or a.purpose_bases) and (a.legal_basis or a.purpose_bases)
    )
    cw08_pct = (notice_ready / n_rat * 100.0) if n_rat > 0 else 0.0
    controls.append(
        _make_control(
            control_id="CW-08",
            domain="Transparencia",
            title="Deber de información por capas (DocGen Art. 11)",
            pct=cw08_pct,
            applicable=n_rat > 0,
            evidence_count=notice_ready,
            open_gaps_summary=(
                f"{n_rat - notice_ready} tratamientos sin finalidad/base suficientes para cláusula."
            ),
            mapped_frameworks=[("RGPD", "Arts. 13-14"), ("LOPDGDD", "Art. 11")],
            target_route="rat",
            capa_severity="medium",
        )
    )

    controls.extend(
        evaluate_ops_controls(
            rat_activities=rat_activities,
            vendors=vendors,
            vsec_map=vsec_map,
            tia_map=tia_map,
            ai_map=ai_map,
            dsar_requests=dsar_requests,
            incident_tickets=incident_tickets,
            trn_list=trn_list,
            capas=capas,
            pg_list=pg_list,
            ledger_verification=ledger_verification,
        )
    )

    # Agregacion por marco
    framework_scores: list[FrameworkScoreSummary] = []
    for fw_id in ("RGPD", "LOPDGDD", "NIS2", "ENS", "EU_AI_ACT"):
        fw_controls = [
            c for c in controls if any(m.framework == fw_id for m in c.mapped_frameworks)
        ]
        applicable = [c for c in fw_controls if c.status != "not_applicable"]
        avg_pct = (
            round(sum(c.coverage_pct for c in applicable) / len(applicable), 1)
            if applicable
            else 0.0
        )
        framework_scores.append(
            FrameworkScoreSummary(
                framework=fw_id,
                label=FRAMEWORK_LABELS[fw_id],
                coverage_pct=avg_pct,
                covered_count=sum(1 for c in applicable if c.status == "covered"),
                partial_count=sum(1 for c in applicable if c.status == "partial"),
                gap_count=sum(1 for c in applicable if c.status == "gap"),
                not_applicable_count=sum(1 for c in fw_controls if c.status == "not_applicable"),
                applicable_total=len(applicable),
            )
        )

    all_applicable = [c for c in controls if c.status != "not_applicable"]
    overall = (
        round(sum(c.coverage_pct for c in all_applicable) / len(all_applicable), 1)
        if all_applicable
        else 0.0
    )

    return CrosswalkMatrixResult(
        rules_version=CROSSWALK_RULES_VERSION,
        evaluated_at_utc=datetime.now(UTC).isoformat(),
        overall_coverage_pct=overall,
        framework_scores=framework_scores,
        controls=controls,
        requires_human_review=True,
    )
