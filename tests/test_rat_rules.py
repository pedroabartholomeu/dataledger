from datetime import date

from backend.core.logging_config import sanitize_log_text
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.rules import evaluate_treatment_compliance


def test_compliant_health_treatment_has_no_findings(compliant_health_treatment):
    findings = evaluate_treatment_compliance(
        compliant_health_treatment, reference_date=date(2026, 12, 22)
    )
    assert findings == []


def test_special_category_missing_art9_basis_and_controls():
    activity = TreatmentActivity(
        id="TEST-HEALTH-GAP",
        name="Triaje Pacientes",
        department="Médico",
        purpose="Valoración inicial",
        legal_basis="Art. 6.1.b RGPD",
        special_category_basis=None,
        has_special_categories=True,
        retention_period="5 años (Ley 41/2002)",
        review_cycle_months=6,
        last_reviewed_at=date(2026, 11, 1),
        implemented_controls=["CTRL-RBAC", "CTRL-BACKUP"],
    )
    findings = evaluate_treatment_compliance(activity, reference_date=date(2026, 12, 22))
    rules = {f.rule_triggered for f in findings}
    assert "R-RAT-01" in rules
    assert "R-RAT-03" in rules
    assert all(f.requires_human_review for f in findings)


def test_vague_retention_and_outdated_review_trigger_medium_findings():
    activity = TreatmentActivity(
        id="TEST-MKT-GAP",
        name="Newsletter",
        department="Marketing",
        purpose="Envío comercial",
        legal_basis="Art. 6.1.a RGPD",
        retention_period="El tiempo necesario",
        review_cycle_months=12,
        last_reviewed_at=date(2025, 1, 10),
        implemented_controls=["CTRL-RBAC", "CTRL-BACKUP"],
    )
    findings = evaluate_treatment_compliance(activity, reference_date=date(2026, 12, 22))
    rules = {f.rule_triggered for f in findings}
    assert "R-RAT-05" in rules
    assert "R-RAT-06" in rules


def test_log_sanitizer_redacts_spanish_pii():
    raw = "Error procesando DNI 12345678Z de usuario ana.perez@ejemplo.es con IBAN ES9121000418450200051332"
    clean = sanitize_log_text(raw)
    assert "12345678Z" not in clean
    assert "ana.perez@ejemplo.es" not in clean
    assert "ES9121000418450200051332" not in clean
    assert "[REDACTED_DNI]" in clean
    assert "[REDACTED_EMAIL]" in clean
    assert "[REDACTED_IBAN]" in clean
