from datetime import date

from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.shadow_data.models import ColumnFinding, PIIType
from backend.modules.shadow_data.rules import evaluate_shadow_data


def _rat_marketing() -> TreatmentActivity:
    return TreatmentActivity(
        id="RAT-003",
        name="Newsletter",
        department="Marketing",
        purpose="Comunicaciones comerciales",
        legal_basis="Art. 6.1.a RGPD",
        data_categories=["Identificativos", "Contacto"],
        has_special_categories=False,
        involves_minors=False,
        involves_financial_data=False,
        retention_period="2 años",
        review_cycle_months=12,
        last_reviewed_at=date(2026, 10, 1),
    )


def _rat_health() -> TreatmentActivity:
    return TreatmentActivity(
        id="RAT-001",
        name="Historiales Clínicos",
        department="Dirección Médica",
        purpose="Asistencia sanitaria",
        legal_basis="Art. 6.1.b RGPD",
        special_category_basis="Art. 9.2.h RGPD",
        data_categories=["Identificativos", "Salud", "Contacto"],
        has_special_categories=True,
        involves_minors=True,
        involves_financial_data=False,
        retention_period="5 años (Ley 41/2002)",
        review_cycle_months=6,
        last_reviewed_at=date(2026, 10, 1),
    )


def test_r_shd_01_art9_without_special_category_rat_triggers_critical():
    cols = [
        ColumnFinding(
            column_name="diagnostico",
            sheet_name="csv",
            detected_pii_types=[PIIType.HEALTH_INDICATOR],
            inferred_rat_category="Salud",
            detection_method="header_keyword",
            match_ratio=0.0,
            sample_hits_count=0,
            is_special_category_art9=True,
            confidence="medium",
        )
    ]
    findings = evaluate_shadow_data("SHD-1", cols, [_rat_marketing()], department_declared="Marketing")
    assert any(f.rule_triggered == "R-SHD-01" and f.severity == "critical" for f in findings)
    assert all(f.requires_human_review for f in findings)


def test_r_shd_02_unlinked_pii_without_department_coverage_triggers_high():
    cols = [
        ColumnFinding(
            column_name="dni",
            sheet_name="csv",
            detected_pii_types=[PIIType.DNI],
            inferred_rat_category="Identificativos",
            detection_method="both",
            match_ratio=1.0,
            sample_hits_count=5,
            is_special_category_art9=False,
            confidence="high",
        )
    ]
    findings = evaluate_shadow_data("SHD-2", cols, [_rat_marketing()], department_declared="Logística")
    assert any(f.rule_triggered == "R-SHD-02" and f.severity == "high" for f in findings)


def test_r_shd_03_scope_creep_on_linked_rat_triggers_high():
    cols = [
        ColumnFinding(
            column_name="iban",
            sheet_name="csv",
            detected_pii_types=[PIIType.IBAN],
            inferred_rat_category="Financieros",
            detection_method="both",
            match_ratio=1.0,
            sample_hits_count=3,
            is_special_category_art9=False,
            confidence="high",
        )
    ]
    findings = evaluate_shadow_data("SHD-3", cols, [_rat_marketing()], linked_rat_id="RAT-003")
    rules = {f.rule_triggered for f in findings}
    assert "R-SHD-03" in rules
    assert "R-SHD-04" in rules


def test_r_shd_04_financial_or_credentials_in_flat_file_triggers_high():
    cols = [
        ColumnFinding(
            column_name="password_hash",
            sheet_name="csv",
            detected_pii_types=[PIIType.CREDENTIALS],
            inferred_rat_category="Credenciales",
            detection_method="header_keyword",
            match_ratio=0.0,
            sample_hits_count=0,
            is_special_category_art9=False,
            confidence="medium",
        )
    ]
    findings = evaluate_shadow_data("SHD-4", cols, [_rat_marketing()], linked_rat_id="RAT-003")
    assert any(f.rule_triggered == "R-SHD-04" and f.severity == "high" for f in findings)


def test_r_shd_05_three_or_more_quasi_identifiers_trigger_medium():
    cols = [
        ColumnFinding(
            column_name=name,
            sheet_name="csv",
            detected_pii_types=[PIIType.QUASI_IDENTIFIER],
            inferred_rat_category="Identificativos",
            detection_method="header_keyword",
            match_ratio=0.0,
            sample_hits_count=0,
            is_special_category_art9=False,
            confidence="medium",
        )
        for name in ("codigo_postal", "fecha_nacimiento", "sexo")
    ]
    findings = evaluate_shadow_data("SHD-5", cols, [_rat_marketing()], linked_rat_id="RAT-003")
    assert any(f.rule_triggered == "R-SHD-05" and f.severity == "medium" for f in findings)


def test_r_shd_06_minors_detected_when_rat_has_involves_minors_false_triggers_high():
    cols = [
        ColumnFinding(
            column_name="edad",
            sheet_name="csv",
            detected_pii_types=[PIIType.MINOR_INDICATOR],
            inferred_rat_category="Menores",
            detection_method="both",
            match_ratio=0.5,
            sample_hits_count=2,
            is_special_category_art9=False,
            confidence="high",
        )
    ]
    findings = evaluate_shadow_data("SHD-6", cols, [_rat_marketing()], linked_rat_id="RAT-003")
    assert any(f.rule_triggered == "R-SHD-06" and f.severity == "high" for f in findings)


def test_compliant_file_covered_by_linked_rat_produces_zero_findings():
    cols = [
        ColumnFinding(
            column_name="email",
            sheet_name="csv",
            detected_pii_types=[PIIType.EMAIL],
            inferred_rat_category="Contacto",
            detection_method="both",
            match_ratio=1.0,
            sample_hits_count=4,
            is_special_category_art9=False,
            confidence="high",
        ),
        ColumnFinding(
            column_name="diagnostico",
            sheet_name="csv",
            detected_pii_types=[PIIType.HEALTH_INDICATOR],
            inferred_rat_category="Salud",
            detection_method="header_keyword",
            match_ratio=0.0,
            sample_hits_count=0,
            is_special_category_art9=True,
            confidence="medium",
        ),
    ]
    findings = evaluate_shadow_data("SHD-OK", cols, [_rat_health()], linked_rat_id="RAT-001")
    assert findings == []
