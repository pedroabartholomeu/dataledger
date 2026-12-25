from backend.core.audit_ledger import LedgerVerificationResult
from backend.modules.capa.models import CAPAAction
from backend.modules.crosswalk.models import (
    CAPASeverity,
    ControlStatus,
    CrosswalkControlResult,
    FrameworkId,
    FrameworkMapping,
)
from backend.modules.dsar_ops.models import DSARRequest
from backend.modules.dsar_ops.rules import evaluate_dsar_request
from backend.modules.incidents.models import SecurityIncidentTicket
from backend.modules.incidents.risk import compute_enisa_risk
from backend.modules.incidents.rules import evaluate_regulatory_deadlines
from backend.modules.privacy_gate.models import PrivacyGateAssessment
from backend.modules.rat_grc.ai_act import AIActAssessmentResult
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.training.models import TrainingSessionRecord
from backend.modules.training.rules import evaluate_training_session
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.security_posture import VendorSecurityPostureRecord
from backend.modules.vendors.security_rules import evaluate_vendor_security_posture
from backend.modules.vendors.tia import TIAAssessmentResult


def status_from_pct(pct: float, *, applicable: bool = True) -> ControlStatus:
    if not applicable:
        return "not_applicable"
    if pct >= 85.0:
        return "covered"
    if pct >= 40.0:
        return "partial"
    return "gap"


def make_control(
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
    status = status_from_pct(norm_pct, applicable=applicable)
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


def evaluate_ops_controls(
    *,
    rat_activities: list[TreatmentActivity],
    vendors: list[VendorProcessor],
    vsec_map: dict[str, VendorSecurityPostureRecord],
    tia_map: dict[str, TIAAssessmentResult],
    ai_map: dict[str, AIActAssessmentResult],
    dsar_requests: list[DSARRequest],
    incident_tickets: list[SecurityIncidentTicket],
    trn_list: list[TrainingSessionRecord],
    capas: list[CAPAAction],
    pg_list: list[PrivacyGateAssessment],
    ledger_verification: LedgerVerificationResult | None,
) -> list[CrosswalkControlResult]:
    """Evalua controles CW-09..CW-16 (terceros, IA, derechos, incidentes, formacion y ledger)."""
    controls: list[CrosswalkControlResult] = []
    n_vnd = len(vendors)

    # CW-09: Encargados Art. 28
    dpa_signed = sum(1 for v in vendors if v.dpa_status == "signed")
    cw09_pct = (dpa_signed / n_vnd * 100.0) if n_vnd > 0 else 100.0
    controls.append(
        make_control(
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
        make_control(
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
        make_control(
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
        make_control(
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
        make_control(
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
        make_control(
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
        make_control(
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
        make_control(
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

    return controls
