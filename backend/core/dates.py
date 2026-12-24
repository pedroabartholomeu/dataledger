import calendar
from datetime import date


def add_calendar_months(start: date, months: int) -> date:
    """Suma meses naturales exactos ajustando al último día válido del mes destino."""
    total_months = (start.month - 1) + months
    target_year = start.year + total_months // 12
    target_month = (total_months % 12) + 1
    last_day = calendar.monthrange(target_year, target_month)[1]
    return date(target_year, target_month, min(start.day, last_day))
