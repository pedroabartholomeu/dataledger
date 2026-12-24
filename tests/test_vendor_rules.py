from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.vendors.models import (
    Art28Checklist,
    SubprocessorItem,
    VendorAssessmentEvent,
    VendorProcessor,
)
from backend.modules.vendors.rules import evaluate_vendor_compliance


def _make_rat(rat_id: str, has_special: bool = False, minors: bool = False) -> TreatmentActivity:
    return TreatmentActivity(
        id=rat_id,
        name=f"Tratamiento {rat_id}",
        department="Operaciones",
        purpose="Finalidad de prueba",
        legal_basis="Art. 6.1.b RGPD",
        special_category_basis="Art. 9.2.h RGPD" if has_special else None,
        data_categories=["Identificativos", "Salud"] if has_special else ["Identificativos"],
        has_special_categories=has_special,
        involves_minors=minors,
        retention_period="5 años",
        review_cycle_months=12,
        last_reviewed_at=date(2026, 9, 1),
    )


def _full_checklist(**overrides) -> Art28Checklist:
    data = {
        "documented_instructions": True,
        "confidentiality_commitment": True,
        "security_art32": True,
        "subprocessor_authorization": True,
        "dsar_and_breach_assistance": True,
        "breach_notification_hours": 24,
        "deletion_or_return_on_exit": True,
        "audit_rights": True,
    }
    data.update(overrides)
    return Art28Checklist(**data)


def _make_vendor(**overrides) -> VendorProcessor:
    data = {
        "id": "VND-TEST-01",
        "name": "Proveedor Europeo S.L.",
        "service_category": "Cloud Hosting",
        "country": "ES",
        "processing_locations": ["ES", "IE"],
        "linked_rat_ids": ["RAT-002"],
        "dpa_status": "signed",
        "dpa_signed_at": date(2026, 1, 15),
        "dpa_review_cycle_months": 12,
        "last_assessed_at": date(2026, 10, 1),
        "subprocessors": [],
        "art28_clauses_checklist": _full_checklist(),
        "international_transfer": False,
        "transfer_safeguard": None,
        "transfer_documentation_ref": None,
        "criticality": "medium",
    }
    data.update(overrides)
    return VendorProcessor(**data)


def test_compliant_vendor_emits_zero_signals():
    vendor = _make_vendor()
    signals = evaluate_vendor_compliance(
        vendor, [_make_rat("RAT-002")], reference_date=date(2026, 12, 24)
    )
    assert signals == []


def test_vendor_model_validations():
    tomorrow = date.today() + timedelta(days=1)
    with pytest.raises(ValidationError):
        _make_vendor(last_assessed_at=tomorrow)
    with pytest.raises(ValidationError):
        _make_vendor(dpa_signed_at=tomorrow)
    with pytest.raises(ValidationError):
        _make_vendor(dpa_review_cycle_months=0)
    with pytest.raises(ValidationError):
        _make_vendor(dpa_review_cycle_months=48)
    with pytest.raises(ValidationError):
        Art28Checklist(breach_notification_hours=200)
    with pytest.raises(ValidationError):
        VendorAssessmentEvent(
            event_id="EV-1",
            vendor_id="VND-1",
            actor="DPO",
            event_type="review",
            notes="corto",
        )


def test_r_vnd_01_missing_or_expired_dpa_with_linked_rat_is_critical():
    for status in ("missing", "expired"):
        vendor = _make_vendor(dpa_status=status, dpa_signed_at=None)
        signals = evaluate_vendor_compliance(
            vendor, [_make_rat("RAT-002")], reference_date=date(2026, 12, 24)
        )
        assert any(
            s.rule_triggered == "R-VND-01" and s.severity == "critical" and s.requires_human_review
            for s in signals
        )


def test_r_vnd_02_missing_art28_clause_or_breach_window_over_48h():
    v_clause = _make_vendor(art28_clauses_checklist=_full_checklist(security_art32=False))
    sigs_clause = evaluate_vendor_compliance(
        v_clause, [_make_rat("RAT-002")], reference_date=date(2026, 12, 24)
    )
    assert any(s.rule_triggered == "R-VND-02" and s.severity == "high" for s in sigs_clause)

    v_hours = _make_vendor(art28_clauses_checklist=_full_checklist(breach_notification_hours=72))
    sigs_hours = evaluate_vendor_compliance(
        v_hours, [_make_rat("RAT-002")], reference_date=date(2026, 12, 24)
    )
    assert any(s.rule_triggered == "R-VND-02" and "72" in s.explanation for s in sigs_hours)

    v_none = _make_vendor(art28_clauses_checklist=_full_checklist(breach_notification_hours=None))
    sigs_none = evaluate_vendor_compliance(
        v_none, [_make_rat("RAT-002")], reference_date=date(2026, 12, 24)
    )
    assert any(s.rule_triggered == "R-VND-02" for s in sigs_none)


def test_r_vnd_03_non_eea_country_or_subprocessor_requires_safeguard_and_tia():
    v_us = _make_vendor(
        country="US",
        processing_locations=["US"],
        international_transfer=True,
        transfer_safeguard=None,
        transfer_documentation_ref=None,
    )
    sigs_us = evaluate_vendor_compliance(
        v_us, [_make_rat("RAT-002")], reference_date=date(2026, 12, 24)
    )
    assert any(s.rule_triggered == "R-VND-03" and s.severity == "high" for s in sigs_us)

    v_sub_us = _make_vendor(
        country="ES",
        processing_locations=["ES"],
        subprocessors=[SubprocessorItem(name="Sub US", country="US", purpose="Analítica")],
        international_transfer=False,
        transfer_safeguard=None,
        transfer_documentation_ref=None,
    )
    sigs_sub = evaluate_vendor_compliance(
        v_sub_us, [_make_rat("RAT-002")], reference_date=date(2026, 12, 24)
    )
    assert any(s.rule_triggered == "R-VND-03" and "US" in s.explanation for s in sigs_sub)

    v_ok = _make_vendor(
        country="US",
        processing_locations=["US"],
        international_transfer=True,
        transfer_safeguard="SCC 2021/914",
        transfer_documentation_ref="TIA-2026-001",
    )
    sigs_ok = evaluate_vendor_compliance(
        v_ok, [_make_rat("RAT-002")], reference_date=date(2026, 12, 24)
    )
    assert not any(s.rule_triggered == "R-VND-03" for s in sigs_ok)


def test_r_vnd_04_overdue_periodic_review_uses_calendar_months():
    vendor = _make_vendor(last_assessed_at=date(2025, 11, 30), dpa_review_cycle_months=12)
    signals = evaluate_vendor_compliance(
        vendor, [_make_rat("RAT-002")], reference_date=date(2026, 12, 24)
    )
    assert any(s.rule_triggered == "R-VND-04" and s.severity == "medium" for s in signals)


def test_r_vnd_05_cascade_impact_on_art9_or_minors_rat_and_missing_rat():
    vendor = _make_vendor(
        linked_rat_ids=["RAT-001", "RAT-NO-EXISTE"],
        criticality="high",
        art28_clauses_checklist=_full_checklist(breach_notification_hours=72),
    )
    signals = evaluate_vendor_compliance(
        vendor,
        [_make_rat("RAT-001", has_special=True)],
        reference_date=date(2026, 12, 24),
    )
    assert any(
        s.rule_triggered == "R-VND-05"
        and s.severity == "high"
        and "RAT-001" in s.affected_rat_ids
        for s in signals
    )
    assert any(
        s.rule_triggered == "R-VND-05"
        and s.severity == "medium"
        and "RAT-NO-EXISTE" in s.explanation
        for s in signals
    )


def test_r_vnd_06_subprocessors_without_art28_2_authorization():
    vendor = _make_vendor(
        subprocessors=[SubprocessorItem(name="Sub EU", country="DE", purpose="Soporte")],
        art28_clauses_checklist=_full_checklist(subprocessor_authorization=False),
    )
    signals = evaluate_vendor_compliance(
        vendor, [_make_rat("RAT-002")], reference_date=date(2026, 12, 24)
    )
    assert any(s.rule_triggered == "R-VND-06" and s.severity == "medium" for s in signals)
