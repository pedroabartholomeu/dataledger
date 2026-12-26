from collections import defaultdict
from datetime import date
from typing import Any

from backend.modules.capa.models import CAPAAction
from backend.modules.capa.rules import count_capa_metrics
from backend.modules.dsar_ops.models import (
    DepartmentBottleneckMetric,
    DSARRequest,
    DSARStatus,
    PrivacyOpsExecutiveKPIs,
)
from backend.modules.dsar_ops.rules import CLOSED_STATUSES, evaluate_dsar_request
from backend.modules.incidents.models import SecurityIncidentTicket
from backend.modules.incidents.risk import compute_enisa_risk
from backend.modules.incidents.rules import evaluate_regulatory_deadlines
from backend.modules.rat_grc.ai_act import AIActAssessmentResult
from backend.modules.rat_grc.dpia import DPIAScreeningResult
from backend.modules.rat_grc.dpia_full import DPIAFullResult
from backend.modules.rat_grc.lia import LIAAssessmentResult
from backend.modules.rat_grc.lia_rules import uses_legitimate_interest
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.rules import evaluate_treatment_compliance
from backend.modules.rat_grc.toms import TOMSControlsRecord
from backend.modules.rat_grc.toms_rules import evaluate_toms_controls
from backend.modules.retention.models import RetentionScheduleRecord
from backend.modules.retention.rules import evaluate_retention_schedule
from backend.modules.shadow_data.models import ShadowDataScanRecord
from backend.modules.training.models import TrainingSessionRecord
from backend.modules.training.rules import evaluate_training_session
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.rules import evaluate_vendor_compliance
from backend.modules.vendors.security_posture import VendorSecurityPostureRecord
from backend.modules.vendors.security_rules import evaluate_vendor_security_posture
from backend.modules.vendors.tia import TIAAssessmentResult


def compute_privacy_ops_kpis(
    dsar_requests: list[DSARRequest],
    rat_activities: list[TreatmentActivity],
    shadow_scans: list[ShadowDataScanRecord],
    incident_tickets: list[SecurityIncidentTicket],
    reference_date: date | None = None,
    vendors: list[VendorProcessor] | None = None,
    dpia_screenings_by_activity: dict[str, DPIAScreeningResult] | None = None,
    tia_assessments_by_vendor: dict[str, TIAAssessmentResult] | None = None,
    ai_act_by_activity: dict[str, AIActAssessmentResult] | None = None,
    capa_actions: list[CAPAAction] | None = None,
    dpia_full_by_activity: dict[str, DPIAFullResult] | None = None,
    lia_by_activity: dict[str, LIAAssessmentResult] | None = None,
    toms_by_activity: dict[str, TOMSControlsRecord] | None = None,
    vendor_security_by_vendor: dict[str, VendorSecurityPostureRecord] | None = None,
    retention_by_activity: dict[str, RetentionScheduleRecord] | None = None,
    training_sessions: list[TrainingSessionRecord] | None = None,
    privacy_gate_assessments: list[Any] | None = None,
    dpo_opinions: list[Any] | None = None,
    framework_scores: list[dict[str, Any]] | None = None,
) -> PrivacyOpsExecutiveKPIs:
    """Agrega KPIs deterministas transversales de los 5 pilares + cuellos de botella por departamento."""
    today = reference_date or date.today()

    # Fase 1: RAT Vivo (+ EIPD Art. 35)
    rat_critical = 0
    rat_validated = 0
    rat_dpia_required = 0
    rat_dpia_pending = 0
    rat_dpia_art36 = 0
    rat_lia_gaps = 0
    rat_toms_critical = 0
    rat_ai_act_prohibited = 0
    rat_ai_act_high_risk = 0
    rat_ai_act_fria_pending = 0
    dpia_map = dpia_screenings_by_activity or {}
    ai_act_map = ai_act_by_activity or {}
    dpia_full_map = dpia_full_by_activity or {}
    lia_map = lia_by_activity or {}
    toms_map = toms_by_activity or {}
    for act in rat_activities:
        if act.dpo_validated:
            rat_validated += 1
        findings = evaluate_treatment_compliance(act, reference_date=today)
        rat_critical += sum(1 for f in findings if f.severity == "critical")
        latest_dpia = dpia_map.get(act.id)
        if latest_dpia is not None:
            if (
                latest_dpia.outcome == "dpia_required"
                and latest_dpia.dpo_decision != "exempted_with_rationale"
            ):
                rat_dpia_required += 1
            if (
                latest_dpia.outcome in {"dpia_required", "dpia_recommended"}
                and latest_dpia.dpo_decision == "pending"
            ):
                rat_dpia_pending += 1
        latest_dpia_full = dpia_full_map.get(act.id)
        if latest_dpia_full is not None and latest_dpia_full.prior_consultation_art36_required:
            rat_dpia_art36 += 1
        if uses_legitimate_interest(act):
            latest_lia = lia_map.get(act.id)
            if latest_lia is None or latest_lia.outcome == "lia_failed_rely_on_other_basis":
                rat_lia_gaps += 1
        toms_sigs = evaluate_toms_controls(act, toms_map.get(act.id))
        if any(s.severity == "critical" for s in toms_sigs):
            rat_toms_critical += 1
        latest_ai = ai_act_map.get(act.id)
        if latest_ai is not None:
            if latest_ai.risk_tier == "prohibited":
                rat_ai_act_prohibited += 1
            elif latest_ai.risk_tier == "high_risk":
                rat_ai_act_high_risk += 1
            if latest_ai.fria_required and not latest_ai.input_snapshot.fria_completed:
                rat_ai_act_fria_pending += 1
    rat_validated_pct = round((rat_validated / len(rat_activities)) * 100, 1) if rat_activities else 0.0

    # Fase 2: Shadow Data
    shadow_critical = sum(
        1
        for scan in shadow_scans
        for f in scan.shadow_findings
        if f.severity == "critical"
    )
    shadow_pending = sum(1 for scan in shadow_scans if scan.dpo_disposition == "pending")

    # Fase 3: SOC ↔ DPO
    inc_high_risk = 0
    inc_urgent_clocks = 0
    for ticket in incident_tickets:
        risk = compute_enisa_risk(ticket)
        if risk.risk_level in {"high", "very_high"}:
            inc_high_risk += 1
        clocks = evaluate_regulatory_deadlines(ticket, risk)
        inc_urgent_clocks += sum(
            1 for c in clocks if c.applies and c.status in {"due_soon", "overdue"}
        )

    # Fase 4: DSAR + cuellos de botella por departamento
    open_count = 0
    overdue_count = 0
    extended_count = 0
    compliant_count = 0
    resolution_days_list: list[int] = []
    dept_buckets: dict[str, dict[str, object]] = defaultdict(
        lambda: {
            "total": 0,
            "open": 0,
            "overdue": 0,
            "extended": 0,
            "compliant": 0,
            "res_days": [],
        }
    )

    for req in dsar_requests:
        evaluation, _ = evaluate_dsar_request(req, rat_activities, reference_date=today)
        bucket = dept_buckets[req.department_assigned]
        bucket["total"] = int(bucket["total"]) + 1  # type: ignore[arg-type]

        is_closed = req.status in CLOSED_STATUSES
        if not is_closed:
            open_count += 1
            bucket["open"] = int(bucket["open"]) + 1  # type: ignore[arg-type]

        if evaluation.sla_status in {"overdue", "breached"}:
            overdue_count += 1
            bucket["overdue"] = int(bucket["overdue"]) + 1  # type: ignore[arg-type]
        else:
            compliant_count += 1
            bucket["compliant"] = int(bucket["compliant"]) + 1  # type: ignore[arg-type]

        if req.extended or req.status == DSARStatus.EXTENDED:
            extended_count += 1
            bucket["extended"] = int(bucket["extended"]) + 1  # type: ignore[arg-type]

        if is_closed and req.responded_at is not None:
            delta = max(0, (req.responded_at - req.received_at).days)
            resolution_days_list.append(delta)
            bucket["res_days"].append(delta)  # type: ignore[attr-defined]

    total_dsar = len(dsar_requests)
    sla_pct = round((compliant_count / total_dsar) * 100, 1) if total_dsar else 100.0
    ext_pct = round((extended_count / total_dsar) * 100, 1) if total_dsar else 0.0
    avg_res = (
        round(sum(resolution_days_list) / len(resolution_days_list), 1)
        if resolution_days_list
        else None
    )

    bottlenecks: list[DepartmentBottleneckMetric] = []
    for dept, data in dept_buckets.items():
        d_total = int(data["total"])  # type: ignore[arg-type]
        d_overdue = int(data["overdue"])  # type: ignore[arg-type]
        d_res: list[int] = data["res_days"]  # type: ignore[assignment]
        d_avg = round(sum(d_res) / len(d_res), 1) if d_res else None
        d_sla = round((int(data["compliant"]) / d_total) * 100, 1) if d_total else 100.0  # type: ignore[arg-type]
        is_bottleneck = d_overdue > 0 or (d_avg is not None and d_avg > 20.0)
        bottlenecks.append(
            DepartmentBottleneckMetric(
                department=dept,
                total_requests=d_total,
                open_requests=int(data["open"]),  # type: ignore[arg-type]
                overdue_count=d_overdue,
                extended_count=int(data["extended"]),  # type: ignore[arg-type]
                avg_resolution_days=d_avg,
                sla_compliance_pct=d_sla,
                is_bottleneck=is_bottleneck,
            )
        )

    bottlenecks.sort(
        key=lambda item: (
            0 if item.is_bottleneck else 1,
            -item.overdue_count,
            -(item.avg_resolution_days or 0.0),
            item.department,
        )
    )

    # Fase 5: Encargados del tratamiento (Art. 28 RGPD) + TIA Schrems II
    vendor_list = vendors or []
    tia_map = tia_assessments_by_vendor or {}
    vendors_dpa_gaps = sum(1 for v in vendor_list if v.dpa_status in {"missing", "expired"})
    vendors_critical_signals = 0
    vendors_tia_high_risk = 0
    vendors_tia_blocked = 0
    vendors_nis2_gaps = 0
    sec_map = vendor_security_by_vendor or {}
    impacted_rat_ids: set[str] = set()
    for vendor in vendor_list:
        v_signals = evaluate_vendor_compliance(vendor, rat_activities, reference_date=today)
        vendors_critical_signals += sum(1 for s in v_signals if s.severity == "critical")
        if v_signals:
            impacted_rat_ids.update(vendor.linked_rat_ids)
        sec_sigs = evaluate_vendor_security_posture(
            vendor, rat_activities, sec_map.get(vendor.id), reference_date=today
        )
        if any(s.severity in {"critical", "high"} for s in sec_sigs):
            vendors_nis2_gaps += 1
        latest_tia = tia_map.get(vendor.id)
        if latest_tia is not None:
            if (
                latest_tia.outcome == "transfer_blocked_unmitigated"
                or latest_tia.dpo_decision == "suspended"
            ):
                vendors_tia_blocked += 1
            elif (
                latest_tia.outcome == "transfer_high_risk_action_required"
                and latest_tia.dpo_decision != "approved"
            ):
                vendors_tia_high_risk += 1

    capa_open_count, capa_overdue_count = count_capa_metrics(capa_actions or [])
    ret_map = retention_by_activity or {}
    retention_overdue_count = sum(
        1
        for sch in ret_map.values()
        if evaluate_retention_schedule(sch, reference_date=today).alert_status
        in {"block_overdue", "deletion_overdue"}
    )
    trn_list = training_sessions or []
    training_expired_count = sum(
        1 for s in trn_list if evaluate_training_session(s, reference_date=today).status == "expired"
    )
    training_avg_completion_pct = (
        round(sum(s.completion_rate_pct for s in trn_list) / len(trn_list), 1) if trn_list else 0.0
    )

    pg_list = privacy_gate_assessments or []
    privacy_gate_total = len(pg_list)
    privacy_gate_pending = sum(1 for p in pg_list if getattr(p, "dpo_decision", None) == "pending")
    privacy_gate_hold = sum(
        1
        for p in pg_list
        if getattr(p, "gate_verdict", None) == "hold_mandatory_assessments_before_launch"
    )
    opinions_list = dpo_opinions or []
    opinions_total = len(opinions_list)
    opinions_risk_assumed_count = sum(
        1 for o in opinions_list if bool(getattr(o, "is_high_risk_assumed", False))
    )

    return PrivacyOpsExecutiveKPIs(
        generated_on=today,
        rat_total_activities=len(rat_activities),
        rat_critical_findings=rat_critical,
        rat_validated_pct=rat_validated_pct,
        rat_dpia_required=rat_dpia_required,
        rat_dpia_pending_decisions=rat_dpia_pending,
        rat_dpia_art36_required=rat_dpia_art36,
        rat_lia_missing_or_failed=rat_lia_gaps,
        rat_toms_critical_gaps=rat_toms_critical,
        rat_ai_act_prohibited=rat_ai_act_prohibited,
        rat_ai_act_high_risk=rat_ai_act_high_risk,
        rat_ai_act_fria_pending=rat_ai_act_fria_pending,
        shadow_total_scans=len(shadow_scans),
        shadow_critical_findings=shadow_critical,
        shadow_pending_dispositions=shadow_pending,
        incidents_total_tickets=len(incident_tickets),
        incidents_urgent_clocks=inc_urgent_clocks,
        incidents_high_risk=inc_high_risk,
        dsar_total_requests=total_dsar,
        dsar_open_requests=open_count,
        dsar_overdue_count=overdue_count,
        dsar_sla_compliance_pct=sla_pct,
        dsar_avg_resolution_days=avg_res,
        dsar_extension_rate_pct=ext_pct,
        vendors_total=len(vendor_list),
        vendors_dpa_gaps=vendors_dpa_gaps,
        vendors_critical_signals=vendors_critical_signals,
        vendors_rat_impacted=len(impacted_rat_ids),
        vendors_tia_high_risk=vendors_tia_high_risk,
        vendors_tia_blocked=vendors_tia_blocked,
        vendors_nis2_security_gaps=vendors_nis2_gaps,
        capa_open_count=capa_open_count,
        capa_overdue_count=capa_overdue_count,
        retention_overdue_count=retention_overdue_count,
        training_expired_count=training_expired_count,
        training_avg_completion_pct=training_avg_completion_pct,
        privacy_gate_total=privacy_gate_total,
        privacy_gate_pending=privacy_gate_pending,
        privacy_gate_hold=privacy_gate_hold,
        opinions_total=opinions_total,
        opinions_risk_assumed_count=opinions_risk_assumed_count,
        framework_scores=framework_scores or [],
        department_bottlenecks=bottlenecks,
    )
