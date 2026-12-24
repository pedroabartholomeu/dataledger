from datetime import date

import pytest
from pydantic import ValidationError

from backend.modules.dsar_ops.models import (
    DSAREventRecord,
    DSARRequest,
    DSARRightType,
    DSARStatus,
    IdentityStatus,
)
from backend.modules.dsar_ops.rules import (
    add_calendar_months,
    build_deterministic_dsar_draft,
    evaluate_dsar_request,
)
from backend.modules.rat_grc.models import TreatmentActivity


def _make_request(**overrides) -> DSARRequest:
    payload = {
        "request_id": "DSAR-TEST-01",
        "requester_ref": "TIT-2026-0001",
        "right_type": DSARRightType.ACCESS,
        "department_assigned": "Dirección Médica",
        "channel": "web_form",
        "received_at": date(2026, 12, 1),
        "identity_status": IdentityStatus.VERIFIED,
        "identity_verified_at": date(2026, 12, 2),
        "status": DSARStatus.IN_PROGRESS,
        "extended": False,
        "linked_rat_ids": ["RAT-002"],
        "lodge_lock_art32_lopdgdd": False,
        "summary_note": "Solicitud de acceso sin PII directa.",
    }
    payload.update(overrides)
    return DSARRequest(**payload)


def _rat_payroll() -> TreatmentActivity:
    return TreatmentActivity(
        id="RAT-002",
        name="Nóminas y Gestión de Personal",
        department="Recursos Humanos",
        purpose="Gestión laboral y nóminas",
        legal_basis="Art. 6.1.b RGPD",
        data_categories=["Identificativos", "Financieros"],
        involves_financial_data=True,
        retention_period="4 años obligaciones fiscales (LGT)",
        review_cycle_months=12,
        last_reviewed_at=date(2026, 9, 1),
    )


def test_calendar_month_clamping_for_jan31_and_leap_year():
    assert add_calendar_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert add_calendar_months(date(2024, 1, 31), 1) == date(2024, 2, 29)
    assert add_calendar_months(date(2026, 12, 15), 3) == date(2027, 3, 15)


def test_rejects_chronology_violations_in_dsar_request():
    with pytest.raises(ValidationError):
        _make_request(received_at=date(2026, 12, 10), responded_at=date(2026, 12, 9))
    with pytest.raises(ValidationError):
        _make_request(received_at=date(2026, 12, 10), extension_notified_at=date(2026, 12, 5))
    with pytest.raises(ValidationError):
        _make_request(received_at=date(2026, 12, 10), identity_verified_at=date(2026, 12, 8))
    with pytest.raises(ValidationError):
        DSAREventRecord(
            event_id="EV-1",
            request_id="DSAR-1",
            actor="DPO",
            action="note",
            note="corto",
        )


def test_r_dsar_01_sla_on_track_due_soon_overdue_met_and_breached():
    req = _make_request(received_at=date(2026, 12, 1))
    on_track, _ = evaluate_dsar_request(req, [_rat_payroll()], reference_date=date(2026, 12, 15))
    assert on_track.sla_status == "on_track"

    due_soon, alerts_soon = evaluate_dsar_request(req, [_rat_payroll()], reference_date=date(2026, 12, 28))
    assert due_soon.sla_status == "due_soon"
    assert any(a.rule_triggered == "R-DSAR-01" and a.severity == "high" for a in alerts_soon)

    overdue, alerts_over = evaluate_dsar_request(req, [_rat_payroll()], reference_date=date(2027, 1, 5))
    assert overdue.sla_status == "overdue"
    assert any(a.rule_triggered == "R-DSAR-01" and a.severity == "critical" for a in alerts_over)

    met_req = _make_request(
        received_at=date(2026, 12, 1),
        status=DSARStatus.RESPONDED,
        responded_at=date(2026, 12, 20),
    )
    met_eval, _ = evaluate_dsar_request(met_req, [_rat_payroll()], reference_date=date(2027, 1, 10))
    assert met_eval.sla_status == "met"

    breached_req = _make_request(
        received_at=date(2026, 12, 1),
        status=DSARStatus.RESPONDED,
        responded_at=date(2027, 1, 10),
    )
    breached_eval, alerts_b = evaluate_dsar_request(breached_req, [_rat_payroll()], reference_date=date(2027, 1, 15))
    assert breached_eval.sla_status == "breached"
    assert any(a.rule_triggered == "R-DSAR-01" and a.severity == "high" for a in alerts_b)


def test_r_dsar_02_valid_vs_irregular_art12_3_extension():
    valid_ext = _make_request(
        received_at=date(2026, 12, 1),
        status=DSARStatus.EXTENDED,
        extended=True,
        extension_notified_at=date(2026, 12, 20),
        extension_reason="Complejidad técnica por extracción de históricos en múltiples sistemas.",
    )
    ev_valid, alerts_valid = evaluate_dsar_request(valid_ext, [_rat_payroll()], reference_date=date(2026, 12, 25))
    assert ev_valid.extension_valid is True
    assert ev_valid.effective_due_date == date(2027, 3, 1)
    assert not any(a.rule_triggered == "R-DSAR-02" for a in alerts_valid)

    late_ext = _make_request(
        received_at=date(2026, 12, 1),
        status=DSARStatus.EXTENDED,
        extended=True,
        extension_notified_at=date(2027, 1, 5),
        extension_reason="Se solicita prórroga tras revisar los archivos.",
    )
    ev_late, alerts_late = evaluate_dsar_request(late_ext, [_rat_payroll()], reference_date=date(2027, 1, 6))
    assert ev_late.extension_valid is False
    assert ev_late.effective_due_date == date(2027, 1, 1)
    assert any(a.rule_triggered == "R-DSAR-02" and a.severity == "high" for a in alerts_late)


def test_r_dsar_03_identity_pending_over_10_days_triggers_medium():
    req = _make_request(
        received_at=date(2026, 12, 1),
        identity_status=IdentityStatus.PENDING,
        identity_verified_at=None,
        status=DSARStatus.IDENTITY_CHECK,
    )
    _, alerts = evaluate_dsar_request(req, [_rat_payroll()], reference_date=date(2026, 12, 15))
    assert any(a.rule_triggered == "R-DSAR-03" and a.severity == "medium" for a in alerts)


def test_r_dsar_04_refusal_without_legal_basis_triggers_high():
    req = _make_request(status=DSARStatus.REFUSED, refusal_basis=None)
    _, alerts = evaluate_dsar_request(req, [_rat_payroll()], reference_date=date(2026, 12, 10))
    assert any(a.rule_triggered == "R-DSAR-04" and a.severity == "high" for a in alerts)


def test_r_dsar_05_erasure_on_rat_with_retention_requires_art32_lopdgdd_lock_and_flags_missing_rat():
    erasure_no_lock = _make_request(
        right_type=DSARRightType.ERASURE,
        linked_rat_ids=["RAT-002", "RAT-NO-EXISTE"],
        lodge_lock_art32_lopdgdd=False,
    )
    _, alerts = evaluate_dsar_request(erasure_no_lock, [_rat_payroll()], reference_date=date(2026, 12, 10))
    assert any(a.rule_triggered == "R-DSAR-05" and a.severity == "high" and "LOPDGDD" in a.legal_ref for a in alerts)
    assert any(a.rule_triggered == "R-DSAR-05" and a.severity == "medium" and "RAT-NO-EXISTE" in a.explanation for a in alerts)

    erasure_locked = _make_request(
        right_type=DSARRightType.ERASURE,
        linked_rat_ids=["RAT-002"],
        lodge_lock_art32_lopdgdd=True,
    )
    _, alerts_ok = evaluate_dsar_request(erasure_locked, [_rat_payroll()], reference_date=date(2026, 12, 10))
    assert not any(a.rule_triggered == "R-DSAR-05" for a in alerts_ok)


def test_deterministic_dsar_draft_uses_spanish_labels_for_right_and_sla():
    access_req = _make_request(
        right_type=DSARRightType.ACCESS,
        received_at=date(2026, 12, 1),
    )
    ev_access, alerts_access = evaluate_dsar_request(
        access_req, [_rat_payroll()], reference_date=date(2026, 12, 10)
    )
    draft_access = build_deterministic_dsar_draft(access_req, ev_access, alerts_access)
    assert "Derecho ejercido: Acceso" in draft_access
    assert "derecho de acceso" in draft_access
    assert "estado SLA: En plazo" in draft_access
    assert "derecho de access" not in draft_access
    assert "on_track" not in draft_access

    erasure_req = _make_request(
        right_type=DSARRightType.ERASURE,
        received_at=date(2026, 11, 1),
        lodge_lock_art32_lopdgdd=False,
    )
    ev_erasure, alerts_erasure = evaluate_dsar_request(
        erasure_req, [_rat_payroll()], reference_date=date(2026, 12, 20)
    )
    draft_erasure = build_deterministic_dsar_draft(erasure_req, ev_erasure, alerts_erasure)
    assert "derecho de supresión" in draft_erasure
    assert "estado SLA: Vencida" in draft_erasure
