from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from backend.modules.incidents.models import SecurityIncidentTicket

ART34_EXEMPTION_RULES_VERSION = "1.0.0"

EncryptionStrength = Literal["none", "weak_or_deprecated", "strong_aes256_or_equivalent"]
Art34Outcome = Literal[
    "exempt_art34_3_a_encryption",
    "exempt_art34_3_b_subsequent_measures",
    "communication_required_art34",
]
Art34Decision = Literal["pending", "confirmed_exempt", "notify_subjects"]


class Art34ExemptionInput(BaseModel):
    data_encrypted: bool = False
    encryption_strength: EncryptionStrength = "none"
    keys_or_credentials_compromised: bool = False
    plaintext_exfiltration_possible: bool = False
    ransomware_clean_backup_available: bool = False
    subsequent_measures_eliminate_high_risk: bool = False
    technical_evidence_note: str = Field(default="", max_length=2000)


class Art34ExemptionResult(BaseModel):
    eval_id: str
    incident_id: str
    rules_version: str = ART34_EXEMPTION_RULES_VERSION
    evaluated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    outcome: Art34Outcome
    availability_impact_warning: bool = False
    triggered_rules: list[str] = Field(default_factory=list)
    explanation: str
    dpo_decision: Art34Decision = "pending"
    dpo_rationale: str | None = None
    decided_by: str | None = None
    decided_at_utc: datetime | None = None
    input_snapshot: Art34ExemptionInput
    requires_human_review: bool = True


class Art34DecisionRequest(BaseModel):
    dpo_decision: Art34Decision
    dpo_rationale: str = Field(default="", max_length=2000)
    decided_by: str = Field(..., min_length=2, max_length=120)


def evaluate_art34_exemption(
    ticket: SecurityIncidentTicket,
    data: Art34ExemptionInput,
    *,
    eval_id: str | None = None,
) -> Art34ExemptionResult:
    """Evalua deterministamente la exencion de comunicacion a interesados (Art. 34.3 RGPD)."""
    triggered: list[str] = []
    reasons: list[str] = []

    if (
        data.data_encrypted
        and data.encryption_strength == "strong_aes256_or_equivalent"
        and not data.keys_or_credentials_compromised
        and not data.plaintext_exfiltration_possible
    ):
        outcome: Art34Outcome = "exempt_art34_3_a_encryption"
        triggered.append("R-EX34-01")
        reasons.append(
            "Los datos estaban protegidos con cifrado robusto (AES-256 o equivalente), "
            "sin compromiso de claves ni exfiltracion en claro: resulta aplicable la exencion "
            "del Art. 34.3.a RGPD (sin perjuicio de la evaluacion Art. 33 ante la AEPD)."
        )
    elif data.subsequent_measures_eliminate_high_risk:
        outcome = "exempt_art34_3_b_subsequent_measures"
        triggered.append("R-EX34-03")
        reasons.append(
            "No concurren todos los requisitos del Art. 34.3.a, pero se declaran medidas "
            "ulteriores que eliminan el alto riesgo (Art. 34.3.b RGPD)."
        )
    else:
        outcome = "communication_required_art34"
        triggered.append("R-EX34-04")
        reasons.append(
            "No se acredita exencion por cifrado ni medidas ulteriores suficientes: "
            "se requiere valorar la comunicacion directa a interesados (Art. 34 RGPD)."
        )

    avail_warning = (
        ticket.cia_impact.availability or data.data_encrypted
    ) and not data.ransomware_clean_backup_available
    if avail_warning:
        triggered.append("R-EX34-02")
        reasons.append(
            "Advertencia de disponibilidad: la ausencia de copia limpia verificada puede "
            "mantener la obligacion de notificacion Art. 33 por impacto operativo."
        )

    return Art34ExemptionResult(
        eval_id=eval_id or f"EX34-{uuid4().hex[:8].upper()}",
        incident_id=ticket.incident_id,
        outcome=outcome,
        availability_impact_warning=avail_warning,
        triggered_rules=triggered,
        explanation=" ".join(reasons),
        input_snapshot=data,
        requires_human_review=True,
    )
