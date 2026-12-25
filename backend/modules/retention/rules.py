from datetime import UTC, date, datetime

from backend.modules.retention.models import RetentionEvaluation, RetentionScheduleRecord

RETENTION_RULES_VERSION = "1.0.0"
DUE_SOON_DAYS = 30


def _parse_date(raw: str | None) -> date | None:
    if not raw:
        return None
    text = raw.strip()
    try:
        return datetime.fromisoformat(text).date() if "T" in text else date.fromisoformat(text[:10])
    except ValueError:
        return None


def evaluate_retention_schedule(
    schedule: RetentionScheduleRecord,
    *,
    reference_date: date | None = None,
) -> RetentionEvaluation:
    """Evalua deterministamente los hitos de bloqueo Art. 32 LOPDGDD y supresion."""
    today = reference_date or datetime.now(UTC).date()

    if schedule.lifecycle_state == "active":
        block_date = _parse_date(schedule.next_block_review_utc)
        if block_date is not None:
            delta = (block_date - today).days
            if delta < 0:
                return RetentionEvaluation(
                    alert_status="block_overdue",
                    rule_triggered="R-RET-01",
                    severity="critical",
                    days_to_milestone=delta,
                    explanation=(
                        f"Revision de bloqueo Art. 32 LOPDGDD vencida hace {abs(delta)} dia(s)."
                    ),
                )
            if delta <= DUE_SOON_DAYS:
                return RetentionEvaluation(
                    alert_status="block_due_soon",
                    rule_triggered="R-RET-02",
                    severity="medium",
                    days_to_milestone=delta,
                    explanation=f"Hito de bloqueo Art. 32 LOPDGDD en {delta} dia(s).",
                )
        return RetentionEvaluation(
            alert_status="on_track",
            severity="ok",
            explanation="Tratamiento activo dentro del plazo de conservacion declarado.",
        )

    if schedule.lifecycle_state == "blocked_art32":
        del_date = _parse_date(schedule.scheduled_deletion_utc)
        if del_date is not None:
            delta = (del_date - today).days
            if delta < 0:
                return RetentionEvaluation(
                    alert_status="deletion_overdue",
                    rule_triggered="R-RET-03",
                    severity="critical",
                    days_to_milestone=delta,
                    explanation=(
                        f"Plazo de supresion definitiva tras bloqueo vencido hace {abs(delta)} dia(s)."
                    ),
                )
            if delta <= DUE_SOON_DAYS:
                return RetentionEvaluation(
                    alert_status="deletion_due_soon",
                    rule_triggered="R-RET-04",
                    severity="medium",
                    days_to_milestone=delta,
                    explanation=f"Supresion definitiva programada en {delta} dia(s).",
                )
        return RetentionEvaluation(
            alert_status="on_track",
            severity="ok",
            explanation="Datos bloqueados conforme al Art. 32 LOPDGDD dentro del plazo de prescripcion.",
        )

    return RetentionEvaluation(
        alert_status="on_track",
        severity="ok",
        explanation="Tratamiento suprimido y archivado con evidencia.",
    )
