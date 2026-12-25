import calendar
from datetime import UTC, date, datetime

from backend.modules.training.models import (
    TrainingEvaluation,
    TrainingSessionRecord,
    TrainingStatus,
)

TRAINING_RULES_VERSION = "1.0.0"
RENEWAL_DUE_SOON_DAYS = 30
MIN_COMPLETION_PCT = 80.0


def _parse_date(raw: str | None) -> date | None:
    if not raw:
        return None
    text = raw.strip()
    try:
        return datetime.fromisoformat(text).date() if "T" in text else date.fromisoformat(text[:10])
    except ValueError:
        return None


def compute_completion_rate(attendee_count: int, target_headcount: int) -> float:
    if target_headcount <= 0:
        return 0.0
    return round(min(100.0, (attendee_count / target_headcount) * 100.0), 1)


def compute_next_renewal_iso(delivered_at_utc: str, months: int) -> str:
    base = _parse_date(delivered_at_utc) or datetime.now(UTC).date()
    total_months = (base.month - 1) + months
    year = base.year + total_months // 12
    month = (total_months % 12) + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(base.day, last_day)).isoformat()


def evaluate_training_session(
    record: TrainingSessionRecord,
    *,
    reference_date: date | None = None,
) -> TrainingEvaluation:
    """Evalua deterministamente vigencia y cobertura de formacion (Art. 39.1.b RGPD)."""
    today = reference_date or datetime.now(UTC).date()
    renewal_date = _parse_date(record.next_renewal_utc)
    status: TrainingStatus = "valid"
    days_to_renewal: int | None = None
    triggered: list[str] = []
    reasons: list[str] = []

    if renewal_date is not None:
        days_to_renewal = (renewal_date - today).days
        if days_to_renewal < 0:
            status = "expired"
            triggered.append("R-TRN-01")
            reasons.append(f"Renovacion vencida hace {abs(days_to_renewal)} dia(s).")
        elif days_to_renewal <= RENEWAL_DUE_SOON_DAYS:
            status = "renewal_due_soon"
            triggered.append("R-TRN-02")
            reasons.append(f"Renovacion prevista en {days_to_renewal} dia(s).")
        else:
            reasons.append(f"Formacion vigente ({days_to_renewal} dias para renovacion).")
    else:
        reasons.append("Sin fecha de renovacion definida.")

    low_completion = record.completion_rate_pct < MIN_COMPLETION_PCT
    if low_completion:
        triggered.append("R-TRN-03")
        reasons.append(
            f"Cobertura inferior al umbral del 80% ({record.completion_rate_pct:.1f}%)."
        )

    return TrainingEvaluation(
        status=status,
        low_completion_warning=low_completion,
        triggered_rules=triggered,
        days_to_renewal=days_to_renewal,
        explanation=" ".join(reasons),
        requires_human_review=True,
    )
