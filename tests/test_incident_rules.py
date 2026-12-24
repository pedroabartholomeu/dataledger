from datetime import UTC, date, datetime, timedelta

from backend.modules.incidents.models import CIABreachImpact, SecurityIncidentTicket
from backend.modules.incidents.risk import compute_enisa_risk
from backend.modules.incidents.rules import (
    evaluate_rat_cross_checks,
    evaluate_regulatory_deadlines,
)
from backend.modules.rat_grc.models import TreatmentActivity


def _ticket(**overrides) -> SecurityIncidentTicket:
    detected = datetime(2026, 12, 22, 10, 0, tzinfo=UTC)
    payload = {
        "incident_id": "INC-RULE-01",
        "title": "Prueba reglas",
        "source_system": "SOC-Ticket",
        "detected_at_utc": detected,
        "controller_awareness_at_utc": detected + timedelta(hours=2),
        "nis2_significant_awareness_at_utc": detected + timedelta(hours=2),
        "entity_in_nis2_scope": True,
        "is_significant_service_disruption": True,
        "affects_personal_data": True,
        "linked_rat_ids": ["RAT-001"],
        "affected_data_categories": ["Identificativos", "Salud"],
        "has_special_categories_art9": True,
        "involves_minors": False,
        "involves_financial_data": False,
        "estimated_affected_subjects": 600,
        "cia_impact": CIABreachImpact(
            confidentiality=True,
            integrity=False,
            availability=True,
            encryption_at_rest_intact=False,
            backup_recovery_verified=False,
        ),
        "malicious_intent": True,
        "containment_status": "investigating",
        "technical_summary": "Incidente técnico agregado.",
    }
    payload.update(overrides)
    return SecurityIncidentTicket(**payload)


def test_pending_awareness_never_uses_detected_at_as_clock_start():
    ticket = _ticket(
        controller_awareness_at_utc=None,
        nis2_significant_awareness_at_utc=None,
    )
    risk = compute_enisa_risk(ticket)
    now = ticket.detected_at_utc + timedelta(hours=48)
    clocks = {c.clock_id: c for c in evaluate_regulatory_deadlines(ticket, risk, reference_now_utc=now)}

    for clock_id in ("NIS2-24H", "NIS2-72H", "RGPD-72H"):
        assert clocks[clock_id].applies is True
        assert clocks[clock_id].status == "pending_awareness"
        assert clocks[clock_id].due_at_utc is None
        assert clocks[clock_id].remaining_hours is None


def test_nis2_24h_and_72h_statuses_active_due_soon_and_overdue():
    ticket = _ticket()
    risk = compute_enisa_risk(ticket)
    start = ticket.nis2_significant_awareness_at_utc
    assert start is not None

    active = {c.clock_id: c for c in evaluate_regulatory_deadlines(ticket, risk, reference_now_utc=start + timedelta(hours=10))}
    assert active["NIS2-24H"].status == "active"
    assert active["NIS2-72H"].status == "active"

    soon = {c.clock_id: c for c in evaluate_regulatory_deadlines(ticket, risk, reference_now_utc=start + timedelta(hours=20))}
    assert soon["NIS2-24H"].status == "due_soon"
    assert soon["NIS2-72H"].status == "active"

    overdue = {c.clock_id: c for c in evaluate_regulatory_deadlines(ticket, risk, reference_now_utc=start + timedelta(hours=75))}
    assert overdue["NIS2-24H"].status == "overdue"
    assert overdue["NIS2-72H"].status == "overdue"
    assert overdue["NIS2-24H"].remaining_hours is not None and overdue["NIS2-24H"].remaining_hours < 0

    out_of_scope = _ticket(entity_in_nis2_scope=False)
    na = {c.clock_id: c for c in evaluate_regulatory_deadlines(out_of_scope, risk, reference_now_utc=start + timedelta(hours=1))}
    assert na["NIS2-24H"].applies is False
    assert na["NIS2-24H"].status == "not_applicable"
    assert na["NIS2-72H"].applies is False


def test_rgpd_72h_applies_on_medium_high_and_not_applicable_on_low_while_art33_5_always_active():
    low_ticket = _ticket(
        has_special_categories_art9=False,
        estimated_affected_subjects=10,
        cia_impact=CIABreachImpact(
            confidentiality=True,
            integrity=False,
            availability=False,
            encryption_at_rest_intact=True,
            backup_recovery_verified=True,
        ),
        malicious_intent=False,
    )
    low_risk = compute_enisa_risk(low_ticket)
    assert low_risk.risk_level == "low"

    clocks = {
        c.clock_id: c
        for c in evaluate_regulatory_deadlines(
            low_ticket,
            low_risk,
            reference_now_utc=low_ticket.detected_at_utc + timedelta(hours=4),
        )
    }
    assert clocks["RGPD-72H"].applies is False
    assert clocks["RGPD-72H"].status == "not_applicable"
    assert clocks["RGPD-ART33-5"].applies is True
    assert clocks["RGPD-ART33-5"].status == "active"


def test_art34_exemption_candidate_when_encrypted_confidentiality_only():
    encrypted_high = _ticket(
        has_special_categories_art9=True,
        involves_minors=True,
        estimated_affected_subjects=500,
        cia_impact=CIABreachImpact(
            confidentiality=True,
            integrity=False,
            availability=False,
            encryption_at_rest_intact=True,
            backup_recovery_verified=True,
        ),
        malicious_intent=True,
    )
    risk = compute_enisa_risk(encrypted_high)
    # Fuerza evaluación sobre riesgo alto si fuera necesario para test de exención Art. 34.3
    risk_high = risk.model_copy(update={"risk_level": "high", "total_score": 3.2})
    clocks = {
        c.clock_id: c
        for c in evaluate_regulatory_deadlines(
            encrypted_high,
            risk_high,
            reference_now_utc=encrypted_high.detected_at_utc + timedelta(hours=4),
        )
    }
    art34 = clocks["RGPD-ART34"]
    assert art34.applies is True
    assert art34.status == "exempted"
    assert "Art. 34.3" in (art34.extension_or_exception_note or "")
    assert art34.requires_human_validation is True


def test_rat_cross_checks_flags_open_art32_gaps_and_missing_rat_ids():
    rat_001 = TreatmentActivity(
        id="RAT-001",
        name="Historiales Clínicos",
        department="Dirección Médica",
        purpose="Asistencia sanitaria",
        legal_basis="Art. 6.1.b RGPD",
        special_category_basis="Art. 9.2.h RGPD",
        data_categories=["Identificativos", "Salud"],
        has_special_categories=True,
        retention_period="5 años (Ley 41/2002)",
        review_cycle_months=6,
        last_reviewed_at=date(2026, 10, 15),
        implemented_controls=["CTRL-RBAC", "CTRL-BACKUP", "CTRL-ENC-TRANSIT", "CTRL-AUDIT-LOG"],
    )
    ticket = _ticket(linked_rat_ids=["RAT-001", "RAT-INEXISTENTE"])
    checks = {c.rat_id: c for c in evaluate_rat_cross_checks(ticket, [rat_001])}

    assert checks["RAT-001"].rat_found is True
    assert "CTRL-ENC-REST" in checks["RAT-001"].missing_controls
    assert "CTRL-MFA" in checks["RAT-001"].missing_controls
    assert "R-RAT-03" in checks["RAT-001"].triggered_rat_rules

    assert checks["RAT-INEXISTENTE"].rat_found is False
