import calendar
from datetime import date

from backend.modules.dsar_ops.models import (
    DSARDeadlineEvaluation,
    DSARRequest,
    DSARRightType,
    DSARRuleAlert,
    DSARStatus,
    IdentityStatus,
    SLAStatus,
)
from backend.modules.rat_grc.models import TreatmentActivity

DSAR_RULES_VERSION = "1.0.0"

CLOSED_STATUSES = {DSARStatus.RESPONDED, DSARStatus.REFUSED, DSARStatus.CLOSED}


def add_calendar_months(start: date, months: int) -> date:
    """Suma meses naturales exactos ajustando al último día válido del mes destino."""
    total_months = (start.month - 1) + months
    target_year = start.year + total_months // 12
    target_month = (total_months % 12) + 1
    last_day = calendar.monthrange(target_year, target_month)[1]
    return date(target_year, target_month, min(start.day, last_day))


def evaluate_dsar_request(
    request: DSARRequest,
    rat_activities: list[TreatmentActivity],
    reference_date: date | None = None,
) -> tuple[DSARDeadlineEvaluation, list[DSARRuleAlert]]:
    """Motor determinista de plazos Art. 12.3 RGPD y reglas R-DSAR-01..05."""
    today = reference_date or date.today()
    alerts: list[DSARRuleAlert] = []
    base_due = add_calendar_months(request.received_at, 1)
    effective_due = base_due
    extension_valid: bool | None = None

    # R-DSAR-02: Prórroga Art. 12.3 RGPD (+2 meses adicionales solo si es válida)
    if request.extended:
        reason_ok = len((request.extension_reason or "").strip()) >= 15
        notified_ok = (
            request.extension_notified_at is not None
            and request.extension_notified_at <= base_due
        )
        if reason_ok and notified_ok:
            extension_valid = True
            effective_due = add_calendar_months(request.received_at, 3)
        else:
            extension_valid = False
            alerts.append(
                DSARRuleAlert(
                    rule_triggered="R-DSAR-02",
                    severity="high",
                    legal_ref="Art. 12.3 RGPD",
                    explanation=(
                        "Prórroga irregular: debe justificarse (>= 15 caracteres) y notificarse "
                        f"al solicitante dentro del primer mes (límite {base_due})."
                    ),
                )
            )

    is_closed = request.status in CLOSED_STATUSES
    days_elapsed = max(0, (today - request.received_at).days)

    # R-DSAR-01: Evaluación SLA
    if is_closed:
        closed_on = request.responded_at or today
        days_remaining = (effective_due - closed_on).days
        if closed_on <= effective_due:
            sla_status: SLAStatus = "met"
        else:
            sla_status = "breached"
            alerts.append(
                DSARRuleAlert(
                    rule_triggered="R-DSAR-01",
                    severity="high",
                    legal_ref="Art. 12.3 RGPD",
                    explanation=(
                        f"Solicitud cerrada fuera de plazo: respondida el {closed_on} "
                        f"frente a límite {effective_due}."
                    ),
                )
            )
    else:
        days_remaining = (effective_due - today).days
        if days_remaining < 0:
            sla_status = "overdue"
            alerts.append(
                DSARRuleAlert(
                    rule_triggered="R-DSAR-01",
                    severity="critical",
                    legal_ref="Art. 12.3 RGPD",
                    explanation=(
                        f"Plazo legal vencido hace {abs(days_remaining)} día(s) "
                        f"(límite efectivo {effective_due})."
                    ),
                )
            )
        elif days_remaining <= 5:
            sla_status = "due_soon"
            alerts.append(
                DSARRuleAlert(
                    rule_triggered="R-DSAR-01",
                    severity="high",
                    legal_ref="Art. 12.3 RGPD",
                    explanation=(
                        f"Plazo próximo a vencer: quedan {days_remaining} día(s) "
                        f"(límite efectivo {effective_due})."
                    ),
                )
            )
        else:
            sla_status = "on_track"

    # R-DSAR-03: Verificación de identidad estancada > 10 días (Art. 12.6 RGPD)
    if (
        not is_closed
        and request.identity_status == IdentityStatus.PENDING
        and days_elapsed > 10
    ):
        alerts.append(
            DSARRuleAlert(
                rule_triggered="R-DSAR-03",
                severity="medium",
                legal_ref="Art. 12.6 RGPD",
                explanation=(
                    f"Verificación de identidad pendiente durante {days_elapsed} días; "
                    "revise si se requiere requerimiento o cierre motivado."
                ),
            )
        )

    # R-DSAR-04: Denegación sin base legal motivada
    if request.status == DSARStatus.REFUSED and not (request.refusal_basis or "").strip():
        alerts.append(
            DSARRuleAlert(
                rule_triggered="R-DSAR-04",
                severity="high",
                legal_ref="Art. 12.4 / Art. 12.5 / Art. 17.3 RGPD",
                explanation=(
                    "La solicitud figura como denegada sin registrar la base legal habilitante."
                ),
            )
        )

    # R-DSAR-05: Cruce con RAT y advertencia de bloqueo Art. 32 LOPDGDD en supresiones
    rat_by_id = {act.id: act for act in rat_activities}
    for rat_id in request.linked_rat_ids:
        activity = rat_by_id.get(rat_id)
        if activity is None:
            alerts.append(
                DSARRuleAlert(
                    rule_triggered="R-DSAR-05",
                    severity="medium",
                    legal_ref="Art. 30 RGPD",
                    explanation=f"Tratamiento vinculado '{rat_id}' no existe en el RAT oficial.",
                )
            )
            continue

        if (
            request.right_type == DSARRightType.ERASURE
            and bool(activity.retention_period.strip())
            and not request.lodge_lock_art32_lopdgdd
        ):
            alerts.append(
                DSARRuleAlert(
                    rule_triggered="R-DSAR-05",
                    severity="high",
                    legal_ref="Art. 17.3 RGPD / Art. 32 LOPDGDD",
                    explanation=(
                        f"Supresión vinculada a {rat_id} con plazo legal de conservación definido; "
                        "evalúe aplicar bloqueo Art. 32 LOPDGDD en lugar de borrado destructivo."
                    ),
                )
            )

    legal_basis_note = (
        f"Prórroga Art. 12.3 RGPD aplicada (+2 meses hasta {effective_due})."
        if extension_valid is True
        else f"Plazo base de 1 mes natural (Art. 12.3 RGPD) hasta {effective_due}."
    )

    evaluation = DSARDeadlineEvaluation(
        base_due_date=base_due,
        effective_due_date=effective_due,
        days_elapsed=days_elapsed,
        days_remaining=days_remaining,
        sla_status=sla_status,
        extension_valid=extension_valid,
        legal_basis_note=legal_basis_note,
    )
    return evaluation, alerts


RIGHT_TYPE_LABELS_ES: dict[DSARRightType, str] = {
    DSARRightType.ACCESS: "acceso",
    DSARRightType.RECTIFICATION: "rectificación",
    DSARRightType.ERASURE: "supresión",
    DSARRightType.RESTRICTION: "limitación",
    DSARRightType.PORTABILITY: "portabilidad",
    DSARRightType.OBJECTION: "oposición",
    DSARRightType.AUTOMATED_DECISION: "decisiones automatizadas",
}

SLA_STATUS_LABELS_ES: dict[str, str] = {
    "on_track": "En plazo",
    "due_soon": "Próxima a vencer",
    "overdue": "Vencida",
    "met": "Cumplido",
    "breached": "Fuera de plazo",
}

SEVERITY_LABELS_ES: dict[str, str] = {
    "critical": "crítica",
    "high": "alta",
    "medium": "media",
}


def build_deterministic_dsar_draft(
    request: DSARRequest,
    evaluation: DSARDeadlineEvaluation,
    alerts: list[DSARRuleAlert],
) -> str:
    """Borrador estructurado determinista para contestación DSAR (fallback sin Ollama)."""
    right_label = RIGHT_TYPE_LABELS_ES.get(request.right_type, request.right_type.value)
    sla_label = SLA_STATUS_LABELS_ES.get(evaluation.sla_status, evaluation.sla_status)
    lock_note = (
        "Se aplicará el bloqueo de los datos conforme al Art. 32 LOPDGDD durante los plazos legales de conservación."
        if request.right_type == DSARRightType.ERASURE and request.lodge_lock_art32_lopdgdd
        else "La ejecución concreta del derecho queda sujeta a verificación interna del DPO."
    )
    alert_lines = [
        f"- {a.rule_triggered} ({SEVERITY_LABELS_ES.get(a.severity, a.severity)}): {a.explanation}"
        for a in alerts
    ]

    return "\n".join(
        [
            f"BORRADOR DE CONTESTACIÓN DSAR — {request.request_id} (Ref. {request.requester_ref})",
            f"Derecho ejercido: {right_label.capitalize()} | Departamento: {request.department_assigned}",
            f"Plazo efectivo (Art. 12.3 RGPD): {evaluation.effective_due_date} (estado SLA: {sla_label})",
            "",
            "Cuerpo sugerido:",
            (
                f"En respuesta a su solicitud de ejercicio del derecho de {right_label} "
                f"registrada el {request.received_at} bajo referencia {request.requester_ref}, "
                "le informamos de que la Oficina de Protección de Datos ha completado el análisis preliminar."
            ),
            lock_note,
            "",
            "Alertas internas previas a la firma (no incluir en el envío al interesado):",
            *(alert_lines or ["- Sin alertas abiertas."]),
            "",
            "Nota: Borrador generado por motor determinista local. Requiere revisión y firma humana del DPO.",
        ]
    )
