from typing import Literal

from backend.modules.incidents.models import ENISARiskBreakdown, SecurityIncidentTicket


def compute_enisa_risk(ticket: SecurityIncidentTicket) -> ENISARiskBreakdown:
    """
    Cálculo determinista y explicable ENISA / AEPD:
        Score = round(DPC * EI + CB, 2)
    """
    explanations: list[str] = []

    if not ticket.affects_personal_data:
        return ENISARiskBreakdown(
            dpc_score=1.0,
            ei_score=0.25,
            cb_score=0.0,
            total_score=0.25,
            risk_level="low",
            factor_explanations=[
                "El ticket indica que no afecta a datos personales; riesgo RGPD base mínimo (0.25)."
            ],
        )

    # DPC (Data Processing Context): 1.0 - 4.0
    if ticket.has_special_categories_art9 and (
        ticket.involves_minors
        or ticket.involves_financial_data
        or ticket.estimated_affected_subjects >= 1000
    ):
        dpc = 4.0
        explanations.append(
            "DPC = 4.0: categorías especiales (Art. 9) combinadas con menores, datos financieros o >= 1.000 afectados."
        )
    elif ticket.has_special_categories_art9 or ticket.involves_minors:
        dpc = 3.0
        explanations.append(
            "DPC = 3.0: afecta a categorías especiales (Art. 9) o a menores de edad."
        )
    elif ticket.involves_financial_data or ticket.estimated_affected_subjects >= 10_000:
        dpc = 2.0
        explanations.append(
            "DPC = 2.0: involucra datos financieros o un volumen elevado (>= 10.000 afectados)."
        )
    else:
        dpc = 1.0
        explanations.append("DPC = 1.0: datos identificativos o de contacto de sensibilidad base.")

    # EI (Ease of Identification): 0.25 - 1.0
    cia = ticket.cia_impact
    confidentiality_only_encrypted = (
        cia.encryption_at_rest_intact
        and cia.confidentiality
        and not cia.integrity
        and not cia.availability
    )
    if confidentiality_only_encrypted:
        ei = 0.25
        explanations.append(
            "EI = 0.25: brecha limitada a confidencialidad con cifrado en reposo íntegro (clave no comprometida)."
        )
    elif ticket.estimated_affected_subjects == 0:
        ei = 0.50
        explanations.append(
            "EI = 0.50: volumen de afectados aún no cuantificado; se aplica prudencia intermedia."
        )
    elif ticket.estimated_affected_subjects < 500 and not (
        ticket.has_special_categories_art9 and not cia.encryption_at_rest_intact
    ):
        ei = 0.75
        explanations.append(
            f"EI = 0.75: {ticket.estimated_affected_subjects} afectados estimados (< 500) con identificabilidad media-alta."
        )
    else:
        ei = 1.00
        explanations.append(
            "EI = 1.00: alta facilidad de identificación (>= 500 afectados o datos Art. 9 sin cifrado íntegro)."
        )

    # CB (Circumstances of Breach): 0.0 - 1.5
    cb = 0.0
    cb_parts: list[str] = []
    if cia.confidentiality and not cia.encryption_at_rest_intact:
        cb += 0.50
        cb_parts.append("confidencialidad comprometida sin cifrado íntegro (+0.50)")
    if cia.integrity:
        cb += 0.35
        cb_parts.append("integridad alterada (+0.35)")
    if cia.availability:
        if cia.backup_recovery_verified:
            cb += 0.15
            cb_parts.append("disponibilidad afectada con copias verificadas (+0.15)")
        else:
            cb += 0.35
            cb_parts.append("disponibilidad afectada sin recuperación verificada (+0.35)")
    if ticket.malicious_intent:
        cb += 0.30
        cb_parts.append("intencionalidad maliciosa (+0.30)")

    cb = round(min(cb, 1.50), 2)
    explanations.append(
        f"CB = {cb:.2f}: " + (", ".join(cb_parts) if cb_parts else "sin factores agravantes adicionales.")
    )

    total_score = round(dpc * ei + cb, 2)
    risk_level: Literal["low", "medium", "high", "very_high"]
    if total_score < 2.0:
        risk_level = "low"
    elif total_score < 3.0:
        risk_level = "medium"
    elif total_score < 4.0:
        risk_level = "high"
    else:
        risk_level = "very_high"

    explanations.append(f"Score total = ({dpc:.2f} × {ei:.2f}) + {cb:.2f} = {total_score:.2f} -> {risk_level}.")

    return ENISARiskBreakdown(
        dpc_score=dpc,
        ei_score=ei,
        cb_score=cb,
        total_score=total_score,
        risk_level=risk_level,
        factor_explanations=explanations,
    )
