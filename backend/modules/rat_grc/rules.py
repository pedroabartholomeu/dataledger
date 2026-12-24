from datetime import date

from backend.core.legal_catalog import TECHNICAL_CONTROLS_CATALOG, VAGUE_RETENTION_TERMS
from backend.modules.rat_grc.models import ControlGapFinding, TreatmentActivity

RULES_VERSION = "1.0.0"

UNIVERSAL_CONTROLS = ["CTRL-RBAC", "CTRL-BACKUP"]
SPECIAL_CATEGORY_CONTROLS = ["CTRL-ENC-REST", "CTRL-ENC-TRANSIT", "CTRL-MFA", "CTRL-AUDIT-LOG"]
FINANCIAL_DATA_CONTROLS = ["CTRL-MFA", "CTRL-ENC-TRANSIT", "CTRL-AUDIT-LOG"]


def _months_elapsed(start: date, end: date) -> int:
    return (end.year - start.year) * 12 + (end.month - start.month) - (1 if end.day < start.day else 0)


def evaluate_treatment_compliance(
    treatment: TreatmentActivity,
    reference_date: date | None = None,
) -> list[ControlGapFinding]:
    """
    Motor determinista de auditoría del RAT (Art. 30 y Art. 32 RGPD).
    Devuelve una lista explicable de hallazgos que requieren validación del DPO.
    """
    today = reference_date or date.today()
    findings: list[ControlGapFinding] = []
    implemented = treatment.effective_implemented_controls()

    # R-RAT-01: Excepción Art. 9 obligatoria si hay categorías especiales
    if treatment.has_special_categories and not (treatment.special_category_basis or "").strip():
        findings.append(
            ControlGapFinding(
                treatment_id=treatment.id,
                rule_triggered="R-RAT-01",
                severity="critical",
                legal_ref="Art. 9.2 RGPD",
                explanation=(
                    "El tratamiento incluye categorías especiales de datos pero no registra "
                    "una excepción habilitante del artículo 9.2 del RGPD."
                ),
            )
        )

    # R-RAT-02: Controles técnicos mínimos universales
    for ctrl_id in UNIVERSAL_CONTROLS:
        if ctrl_id not in implemented:
            ctrl = TECHNICAL_CONTROLS_CATALOG[ctrl_id]
            findings.append(
                ControlGapFinding(
                    treatment_id=treatment.id,
                    rule_triggered="R-RAT-02",
                    severity="high",
                    control_id=ctrl_id,
                    legal_ref=f"{ctrl['gdpr_ref']} | ISO {ctrl['iso27001_ref']} | ENS {ctrl['ens_ref']}",
                    explanation=f"Falta el control mínimo universal: {ctrl['name']}.",
                )
            )

    # R-RAT-03: Blindaje obligatorio para categorías especiales (Art. 9)
    if treatment.has_special_categories:
        for ctrl_id in SPECIAL_CATEGORY_CONTROLS:
            if ctrl_id not in implemented:
                ctrl = TECHNICAL_CONTROLS_CATALOG[ctrl_id]
                findings.append(
                    ControlGapFinding(
                        treatment_id=treatment.id,
                        rule_triggered="R-RAT-03",
                        severity="critical",
                        control_id=ctrl_id,
                        legal_ref=f"{ctrl['gdpr_ref']} | ISO {ctrl['iso27001_ref']} | ENS {ctrl['ens_ref']}",
                        explanation=(
                            f"Tratamiento con datos Art. 9 sin control técnico crítico: {ctrl['name']}."
                        ),
                    )
                )

    # R-RAT-04: Controles exigibles para datos financieros
    if treatment.involves_financial_data:
        for ctrl_id in FINANCIAL_DATA_CONTROLS:
            if ctrl_id not in implemented:
                # Evitar duplicar si ya se marcó como crítico por R-RAT-03
                already_flagged = any(f.control_id == ctrl_id for f in findings)
                if not already_flagged:
                    ctrl = TECHNICAL_CONTROLS_CATALOG[ctrl_id]
                    findings.append(
                        ControlGapFinding(
                            treatment_id=treatment.id,
                            rule_triggered="R-RAT-04",
                            severity="high",
                            control_id=ctrl_id,
                            legal_ref=f"{ctrl['gdpr_ref']} | ISO {ctrl['iso27001_ref']} | ENS {ctrl['ens_ref']}",
                            explanation=(
                                f"Tratamiento con datos financieros sin control requerido: {ctrl['name']}."
                            ),
                        )
                    )

    # R-RAT-05: Vigencia del RAT
    if _months_elapsed(treatment.last_reviewed_at, today) >= treatment.review_cycle_months:
        findings.append(
            ControlGapFinding(
                treatment_id=treatment.id,
                rule_triggered="R-RAT-05",
                severity="medium",
                legal_ref="Art. 30 RGPD / Principio de responsabilidad proactiva",
                explanation=(
                    f"Tratamiento desactualizado: última revisión el {treatment.last_reviewed_at} "
                    f"(ciclo configurado de {treatment.review_cycle_months} meses)."
                ),
            )
        )

    # R-RAT-06: Plazo de conservación ausente o vago
    retention_clean = treatment.retention_period.strip().lower()
    if not retention_clean or any(term in retention_clean for term in VAGUE_RETENTION_TERMS):
        findings.append(
            ControlGapFinding(
                treatment_id=treatment.id,
                rule_triggered="R-RAT-06",
                severity="medium",
                legal_ref="Art. 5.1.e RGPD / Art. 32 LOPDGDD",
                explanation=(
                    "El plazo de conservación está vacío o utiliza una fórmula vaga; "
                    "debe definirse un plazo concreto o criterio objetivo y periodo de bloqueo."
                ),
            )
        )

    return findings
