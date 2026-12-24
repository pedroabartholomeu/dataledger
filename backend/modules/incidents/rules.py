from datetime import UTC, datetime, timedelta

from backend.modules.incidents.models import (
    DeadlineStatus,
    ENISARiskBreakdown,
    RATControlCrossCheck,
    RegulatoryDeadline,
    SecurityIncidentTicket,
)
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.rules import evaluate_treatment_compliance

INCIDENT_RULES_VERSION = "1.0.0"


def _compute_clock_status(
    trigger_ts: datetime | None,
    hours_limit: int,
    due_soon_threshold_hours: float,
    now_utc: datetime,
) -> tuple[datetime | None, float | None, DeadlineStatus]:
    if trigger_ts is None:
        return None, None, "pending_awareness"
    due_at = trigger_ts + timedelta(hours=hours_limit)
    remaining = round((due_at - now_utc).total_seconds() / 3600.0, 2)
    if remaining < 0:
        return due_at, remaining, "overdue"
    if remaining <= due_soon_threshold_hours:
        return due_at, remaining, "due_soon"
    return due_at, remaining, "active"


def evaluate_regulatory_deadlines(
    ticket: SecurityIncidentTicket,
    risk: ENISARiskBreakdown,
    reference_now_utc: datetime | None = None,
) -> list[RegulatoryDeadline]:
    """Evalúa de forma determinista los relojes condicionales NIS2 (24h/72h) y RGPD (72h/Art.34/Art.33.5)."""
    now = reference_now_utc or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    else:
        now = now.astimezone(UTC)

    deadlines: list[RegulatoryDeadline] = []

    # R-INC-01 / R-INC-02: NIS2 CSIRT (24h alerta temprana / 72h notificación)
    nis2_applies = ticket.entity_in_nis2_scope and ticket.is_significant_service_disruption
    if nis2_applies:
        due_24, rem_24, st_24 = _compute_clock_status(
            ticket.nis2_significant_awareness_at_utc, 24, 6.0, now
        )
        deadlines.append(
            RegulatoryDeadline(
                clock_id="NIS2-24H",
                regime="NIS2",
                obligation_name="Alerta temprana CSIRT (24h)",
                applies=True,
                applicability_reason="R-INC-01: Entidad en ámbito NIS2 con impacto significativo en el servicio.",
                trigger_event="Constancia formal de incidente significativo NIS2",
                trigger_timestamp_utc=ticket.nis2_significant_awareness_at_utc,
                due_at_utc=due_24,
                remaining_hours=rem_24,
                status=st_24,
                extension_or_exception_note=(
                    "Pendiente de constancia formal: no se usa detected_at_utc como sustituto."
                    if st_24 == "pending_awareness"
                    else None
                ),
            )
        )
        due_72, rem_72, st_72 = _compute_clock_status(
            ticket.nis2_significant_awareness_at_utc, 72, 12.0, now
        )
        deadlines.append(
            RegulatoryDeadline(
                clock_id="NIS2-72H",
                regime="NIS2",
                obligation_name="Notificación de incidente CSIRT (72h)",
                applies=True,
                applicability_reason="R-INC-02: Entidad en ámbito NIS2 con impacto significativo en el servicio.",
                trigger_event="Constancia formal de incidente significativo NIS2",
                trigger_timestamp_utc=ticket.nis2_significant_awareness_at_utc,
                due_at_utc=due_72,
                remaining_hours=rem_72,
                status=st_72,
                extension_or_exception_note=(
                    "Pendiente de constancia formal: no se usa detected_at_utc como sustituto."
                    if st_72 == "pending_awareness"
                    else None
                ),
            )
        )
    else:
        reason_na = "R-INC-01/02: No concurren ámbito NIS2 e impacto significativo en el servicio."
        deadlines.append(
            RegulatoryDeadline(
                clock_id="NIS2-24H",
                regime="NIS2",
                obligation_name="Alerta temprana CSIRT (24h)",
                applies=False,
                applicability_reason=reason_na,
                trigger_event="No aplicable",
                status="not_applicable",
            )
        )
        deadlines.append(
            RegulatoryDeadline(
                clock_id="NIS2-72H",
                regime="NIS2",
                obligation_name="Notificación de incidente CSIRT (72h)",
                applies=False,
                applicability_reason=reason_na,
                trigger_event="No aplicable",
                status="not_applicable",
            )
        )

    # R-INC-03: RGPD Art. 33 (72h AEPD)
    rgpd_72_applies = ticket.affects_personal_data and risk.risk_level != "low"
    if rgpd_72_applies:
        due_aepd, rem_aepd, st_aepd = _compute_clock_status(
            ticket.controller_awareness_at_utc, 72, 12.0, now
        )
        deadlines.append(
            RegulatoryDeadline(
                clock_id="RGPD-72H",
                regime="RGPD",
                obligation_name="Notificación AEPD (Art. 33 RGPD — 72h)",
                applies=True,
                applicability_reason=(
                    f"R-INC-03: Afecta a datos personales con riesgo ENISA '{risk.risk_level}'."
                ),
                trigger_event="Constancia formal del responsable del tratamiento (Art. 33.1 RGPD)",
                trigger_timestamp_utc=ticket.controller_awareness_at_utc,
                due_at_utc=due_aepd,
                remaining_hours=rem_aepd,
                status=st_aepd,
                extension_or_exception_note=(
                    "Pendiente de constancia formal: el plazo de 72h no se inicia con la mera detección técnica."
                    if st_aepd == "pending_awareness"
                    else "Admite entrega escalonada/por fases justificada (Art. 33.4 RGPD)."
                ),
            )
        )
    else:
        deadlines.append(
            RegulatoryDeadline(
                clock_id="RGPD-72H",
                regime="RGPD",
                obligation_name="Notificación AEPD (Art. 33 RGPD — 72h)",
                applies=False,
                applicability_reason=(
                    "R-INC-03: Riesgo 'low' o sin afectación a datos personales; no requiere notificación salvo cambio de evidencia."
                ),
                trigger_event="No aplicable en el estado actual",
                status="not_applicable",
            )
        )

    # R-INC-04: RGPD Art. 34 (Comunicación a interesados)
    art34_applies = ticket.affects_personal_data and risk.risk_level in {"high", "very_high"}
    if art34_applies:
        cia = ticket.cia_impact
        exemption_candidate = (
            cia.confidentiality
            and not cia.integrity
            and not cia.availability
            and cia.encryption_at_rest_intact
        )
        deadlines.append(
            RegulatoryDeadline(
                clock_id="RGPD-ART34",
                regime="RGPD",
                obligation_name="Comunicación a afectados (Art. 34 RGPD)",
                applies=True,
                applicability_reason=(
                    f"R-INC-04: Riesgo '{risk.risk_level}' para los derechos y libertades de los interesados."
                ),
                trigger_event="Confirmación de alto riesgo por el DPO / responsable",
                trigger_timestamp_utc=ticket.controller_awareness_at_utc,
                status="exempted" if exemption_candidate else "active",
                extension_or_exception_note=(
                    "Exención candidata Art. 34.3.a RGPD (cifrado en reposo íntegro en brecha de confidencialidad). Requiere validación humana."
                    if exemption_candidate
                    else "Comunicación sin dilación indebida si el DPO confirma alto riesgo."
                ),
            )
        )
    else:
        deadlines.append(
            RegulatoryDeadline(
                clock_id="RGPD-ART34",
                regime="RGPD",
                obligation_name="Comunicación a afectados (Art. 34 RGPD)",
                applies=False,
                applicability_reason=(
                    f"R-INC-04: Riesgo '{risk.risk_level}' por debajo del umbral de alto riesgo (Art. 34)."
                ),
                trigger_event="No aplicable en el estado actual",
                status="not_applicable",
            )
        )

    # R-INC-06: Registro interno obligatorio Art. 33.5 RGPD
    if ticket.affects_personal_data:
        deadlines.append(
            RegulatoryDeadline(
                clock_id="RGPD-ART33-5",
                regime="RGPD",
                obligation_name="Documentación interna de la brecha (Art. 33.5 RGPD)",
                applies=True,
                applicability_reason=(
                    "R-INC-06: Obligatoria para toda violación de datos personales, incluso si no se notifica a la AEPD."
                ),
                trigger_event="Apertura del expediente de incidente de datos personales",
                trigger_timestamp_utc=ticket.detected_at_utc,
                status="active",
            )
        )
    else:
        deadlines.append(
            RegulatoryDeadline(
                clock_id="RGPD-ART33-5",
                regime="RGPD",
                obligation_name="Documentación interna de la brecha (Art. 33.5 RGPD)",
                applies=False,
                applicability_reason="R-INC-06: No afecta a datos personales.",
                trigger_event="No aplicable",
                status="not_applicable",
            )
        )

    return deadlines


def evaluate_rat_cross_checks(
    ticket: SecurityIncidentTicket,
    rat_activities: list[TreatmentActivity],
) -> list[RATControlCrossCheck]:
    """R-INC-05: cruza los RAT vinculados frente a controles Art. 32 abiertos (R-RAT-03 / R-RAT-04)."""
    by_id = {act.id: act for act in rat_activities}
    checks: list[RATControlCrossCheck] = []

    for rat_id in ticket.linked_rat_ids:
        activity = by_id.get(rat_id)
        if activity is None:
            checks.append(
                RATControlCrossCheck(
                    rat_id=rat_id,
                    rat_found=False,
                    note="ID de tratamiento no encontrado en el RAT oficial.",
                )
            )
            continue

        findings = evaluate_treatment_compliance(activity)
        relevant = [f for f in findings if f.rule_triggered in {"R-RAT-03", "R-RAT-04"}]
        missing_controls = sorted({f.control_id for f in relevant if f.control_id})
        triggered_rules = sorted({f.rule_triggered for f in relevant})
        checks.append(
            RATControlCrossCheck(
                rat_id=rat_id,
                rat_found=True,
                rat_name=activity.name,
                missing_controls=missing_controls,
                triggered_rat_rules=triggered_rules,
                note=(
                    f"Controles Art. 32 ausentes detectados en {rat_id}."
                    if missing_controls
                    else "Sin brechas críticas Art. 32 (R-RAT-03/04) abiertas en el RAT."
                ),
            )
        )

    return checks


def build_deterministic_executive_draft(
    ticket: SecurityIncidentTicket,
    risk: ENISARiskBreakdown,
    deadlines: list[RegulatoryDeadline],
    rat_checks: list[RATControlCrossCheck],
) -> str:
    """Genera borrador ejecutivo determinista (fallback cuando Ollama local está desactivado)."""
    applicable_clocks = [d for d in deadlines if d.applies]
    clock_lines = [
        f"- {d.obligation_name}: estado={d.status}"
        + (f" ({d.remaining_hours:.1f}h restantes)" if d.remaining_hours is not None else "")
        for d in applicable_clocks
    ]
    rat_lines = [
        f"- {c.rat_id}: "
        + (
            "NO ENCONTRADO en RAT"
            if not c.rat_found
            else f"controles ausentes={', '.join(c.missing_controls) or 'ninguno'}"
        )
        for c in rat_checks
    ]

    return "\n".join(
        [
            f"BORRADOR EJECUTIVO SOC ↔ DPO — {ticket.incident_id}: {ticket.title}",
            f"Nivel de riesgo ENISA/AEPD: {risk.risk_level} (score={risk.total_score:.2f})",
            f"Estado de contención: {ticket.containment_status} | Afectados estimados: {ticket.estimated_affected_subjects}",
            "",
            "Relojes normativos aplicables:",
            *(clock_lines or ["- Ninguno aplicable."]),
            "",
            "Cruce Art. 32 con el RAT:",
            *(rat_lines or ["- Sin tratamientos RAT vinculados."]),
            "",
            "Nota: Este borrador ha sido generado por el motor determinista local y requiere validación humana del DPO/CISO.",
        ]
    )
