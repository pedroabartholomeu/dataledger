from datetime import UTC, datetime

from backend.core.audit_ledger import LedgerVerificationResult
from backend.modules.capa.models import CAPAAction
from backend.modules.crosswalk.models import (
    CAPASeverity,
    ControlStatus,
    CrosswalkControlResult,
    CrosswalkMatrixResult,
    FrameworkId,
    FrameworkMapping,
    FrameworkScoreSummary,
)
from backend.modules.dsar_ops.models import DSARRequest
from backend.modules.dsar_ops.rules import evaluate_dsar_request
from backend.modules.incidents.models import SecurityIncidentTicket
from backend.modules.incidents.risk import compute_enisa_risk
from backend.modules.incidents.rules import evaluate_regulatory_deadlines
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
from backend.modules.training.rules import evaluate_training_session
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.security_posture import VendorSecurityPostureRecord
from backend.modules.vendors.security_rules import evaluate_vendor_security_posture
from backend.modules.vendors.tia import TIAAssessmentResult

CROSSWALK_RULES_VERSION = "1.0.0"

FRAMEWORK_LABELS: dict[FrameworkId, str] = {
    "RGPD": "RGPD (UE 2016/679)",
    "LOPDGDD": "LOPDGDD (LO 3/2018)",
    "NIS2": "NIS2 (UE 2022/2555)",
    "ENS": "ENS (RD 311/2022)",
    "EU_AI_ACT": "EU AI Act (UE 2024/1689)",
}


def _status_from_pct(pct: float, *, applicable: bool = True) -> ControlStatus:
    if not applicable:
        return "not_applicable"
    if pct >= 85.0:
        return "covered"
    if pct >= 40.0:
        return "partial"
    return "gap"


def _make_control(
    *,
    control_id: str,
    domain: str,
    title: str,
    pct: float,
    applicable: bool,
    evidence_count: int,
    open_gaps_summary: str,
    mapped_frameworks: list[tuple[FrameworkId, str]],
    target_route: str,
    capa_title: str = "",
    capa_severity: CAPASeverity = "medium",
) -> CrosswalkControlResult:
    norm_pct = round(max(0.0, min(100.0, pct)), 1) if applicable else 0.0
    status = _status_from_pct(norm_pct, applicable=applicable)
    return CrosswalkControlResult(
        control_id=control_id,
        domain=domain,
        title=title,
        status=status,
        coverage_pct=norm_pct,
        evidence_count=evidence_count,
        open_gaps_summary=open_gaps_summary,
        mapped_frameworks=[
            FrameworkMapping(framework=fw, reference=ref) for fw, ref in mapped_frameworks
        ],
        target_route=target_route,
        can_create_capa=status in {"partial", "gap"},
        suggested_capa_title=capa_title or f"Cerrar brecha {control_id}: {title}",
        suggested_capa_severity=capa_severity,
    )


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

    # CW-09: Encargados Art. 28
    n_vnd = len(vendors)
    dpa_signed = sum(1 for v in vendors if v.dpa_status == "signed")
    cw09_pct = (dpa_signed / n_vnd * 100.0) if n_vnd > 0 else 100.0
    controls.append(
        _make_control(
            control_id="CW-09",
            domain="Terceros",
            title="Contratos de encargados del tratamiento (DPA Art. 28)",
            pct=cw09_pct,
            applicable=n_vnd > 0,
            evidence_count=dpa_signed,
            open_gaps_summary=(
                "Sin proveedores registrados."
                if n_vnd == 0
                else f"{n_vnd - dpa_signed} encargados sin DPA firmado."
            ),
            mapped_frameworks=[("RGPD", "Art. 28"), ("LOPDGDD", "Art. 33")],
            target_route="vendors",
            capa_severity="critical",
        )
    )

    # CW-10: Seguridad cadena suministro NIS2
    sec_ok = sum(
        1
        for v in vendors
        if v.id in vsec_map
        and not any(
            s.severity in {"critical", "high"}
            for s in evaluate_vendor_security_posture(v, rat_activities, vsec_map.get(v.id))
        )
    )
    cw10_pct = (sec_ok / n_vnd * 100.0) if n_vnd > 0 else 0.0
    controls.append(
        _make_control(
            control_id="CW-10",
            domain="Terceros",
            title="Seguridad en la cadena de suministro (NIS2 / ENS)",
            pct=cw10_pct,
            applicable=n_vnd > 0,
            evidence_count=len(vsec_map),
            open_gaps_summary=f"{n_vnd - sec_ok} proveedores sin postura NIS2 evaluada o con brechas.",
            mapped_frameworks=[("NIS2", "Art. 21.2.d"), ("ENS", "op.ext.1"), ("RGPD", "Art. 28.1")],
            target_route="vendors",
            capa_severity="high",
        )
    )

    # CW-11: Transferencias internacionales y TIA
    intl_vendors = [v for v in vendors if v.international_transfer]
    tia_ok = sum(
        1
        for v in intl_vendors
        if v.id in tia_map
        and tia_map[v.id].outcome in {"transfer_allowed_adequate", "transfer_allowed_with_measures"}
    )
    cw11_pct = (tia_ok / len(intl_vendors) * 100.0) if intl_vendors else 0.0
    controls.append(
        _make_control(
            control_id="CW-11",
            domain="Transferencias",
            title="Transferencias internacionales y TIA (Schrems II)",
            pct=cw11_pct,
            applicable=bool(intl_vendors),
            evidence_count=tia_ok,
            open_gaps_summary=(
                "Sin transferencias internacionales declaradas."
                if not intl_vendors
                else f"{len(intl_vendors) - tia_ok} transferencias sin TIA conforme."
            ),
            mapped_frameworks=[("RGPD", "Arts. 44-49"), ("LOPDGDD", "Arts. 40-43")],
            target_route="vendors",
            capa_severity="critical",
        )
    )

    # CW-12: EU AI Act y FRIA
    ai_records = [r for r in ai_map.values() if r.risk_tier != "not_applicable"]
    ai_ok = sum(
        1
        for r in ai_records
        if r.risk_tier != "prohibited" and (not r.fria_required or r.input_snapshot.fria_completed)
    )
    cw12_pct = (ai_ok / len(ai_records) * 100.0) if ai_records else 0.0
    controls.append(
        _make_control(
            control_id="CW-12",
            domain="IA",
            title="Clasificación de riesgo EU AI Act y FRIA",
            pct=cw12_pct,
            applicable=bool(ai_records),
            evidence_count=len(ai_records),
            open_gaps_summary=(
                "Sin sistemas de IA registrados."
                if not ai_records
                else f"{len(ai_records) - ai_ok} sistemas IA prohibidos o con FRIA pendiente."
            ),
            mapped_frameworks=[("EU_AI_ACT", "Arts. 5, 6, 27, 50"), ("RGPD", "Art. 22")],
            target_route="rat",
            capa_severity="critical",
        )
    )

    # CW-13: DSAR / ARSOPOL
    overdue_dsar = 0
    for req in dsar_requests:
        ev, _ = evaluate_dsar_request(req, rat_activities)
        if ev.sla_status == "overdue":
            overdue_dsar += 1
    if not dsar_requests:
        cw13_pct, cw13_gap = 100.0, "Sin solicitudes DSAR registradas (canal operativo)."
    else:
        cw13_pct = (len(dsar_requests) - overdue_dsar) / len(dsar_requests) * 100.0
        cw13_gap = f"{overdue_dsar} solicitudes ARSOPOL fuera de plazo (Art. 12.3)."
    controls.append(
        _make_control(
            control_id="CW-13",
            domain="Derechos",
            title="Gestión de derechos ARSOPOL y SLA 1 mes",
            pct=cw13_pct,
            applicable=True,
            evidence_count=len(dsar_requests),
            open_gaps_summary=cw13_gap,
            mapped_frameworks=[("RGPD", "Arts. 12-22"), ("LOPDGDD", "Arts. 12-18")],
            target_route="dsar",
            capa_severity="high",
        )
    )

    # CW-14: Brechas 24h/72h
    overdue_clocks = 0
    for inc in incident_tickets:
        clocks = evaluate_regulatory_deadlines(inc, compute_enisa_risk(inc))
        if any(c.applies and c.status == "overdue" for c in clocks):
            overdue_clocks += 1
    if not incident_tickets:
        cw14_pct, cw14_gap = 100.0, "Sin brechas registradas (procedimiento listo)."
    else:
        cw14_pct = (len(incident_tickets) - overdue_clocks) / len(incident_tickets) * 100.0
        cw14_gap = f"{overdue_clocks} incidentes con reloj regulatorio vencido."
    controls.append(
        _make_control(
            control_id="CW-14",
            domain="Incidentes",
            title="Notificación de brechas 24h/72h y Art. 34.3.a",
            pct=cw14_pct,
            applicable=True,
            evidence_count=len(incident_tickets),
            open_gaps_summary=cw14_gap,
            mapped_frameworks=[("RGPD", "Arts. 33-34"), ("NIS2", "Art. 23"), ("ENS", "op.exp.7")],
            target_route="incidents",
            capa_severity="critical",
        )
    )

    # CW-15: Formacion Art. 39.1.b
    valid_trn = sum(1 for s in trn_list if evaluate_training_session(s).status == "valid")
    cw15_pct = (valid_trn / len(trn_list) * 100.0) if trn_list else 0.0
    controls.append(
        _make_control(
            control_id="CW-15",
            domain="Cultura",
            title="Formación y concienciación periódica",
            pct=cw15_pct,
            applicable=True,
            evidence_count=len(trn_list),
            open_gaps_summary=(
                "Sin sesiones de formación registradas."
                if not trn_list
                else f"{len(trn_list) - valid_trn} sesiones próximas a renovar o vencidas."
            ),
            mapped_frameworks=[
                ("RGPD", "Art. 39.1.b"),
                ("NIS2", "Art. 21.2.g"),
                ("ENS", "mp.per.4"),
                ("EU_AI_ACT", "Art. 4"),
            ],
            target_route="training",
            capa_severity="medium",
        )
    )

    # CW-16: Ledger SHA-256 + Privacy Gate + CAPA
    ledger_ok = ledger_verification is not None and ledger_verification.status in {"valid", "empty"}
    cw16_score = 0.0
    if ledger_ok:
        cw16_score += 50.0
    if pg_list:
        cw16_score += 25.0
    if capas:
        cw16_score += 25.0
    controls.append(
        _make_control(
            control_id="CW-16",
            domain="Auditoría",
            title="Trazabilidad SHA-256, Privacy Gate y CAPA",
            pct=cw16_score,
            applicable=True,
            evidence_count=(ledger_verification.total_events if ledger_verification else 0) + len(pg_list) + len(capas),
            open_gaps_summary=(
                "Cadena de evidencias íntegra y operativa."
                if cw16_score >= 75.0
                else "Falta activar Privacy Gate, planes CAPA o verificar integridad del Ledger."
            ),
            mapped_frameworks=[("RGPD", "Arts. 5.2, 25"), ("ENS", "op.exp.8"), ("NIS2", "Art. 21.2.a")],
            target_route="ledger",
            capa_severity="high",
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
