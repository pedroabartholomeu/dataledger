from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from backend.modules.incidents.models import (
    CIABreachImpact,
    IncidentDecisionRecord,
    SecurityIncidentTicket,
)
from backend.modules.incidents.risk import compute_enisa_risk


def _make_ticket(**overrides) -> SecurityIncidentTicket:
    detected = datetime(2026, 12, 24, 8, 0, tzinfo=UTC)
    payload = {
        "incident_id": "INC-TEST-01",
        "title": "Incidente de prueba",
        "source_system": "SIEM",
        "detected_at_utc": detected,
        "controller_awareness_at_utc": detected + timedelta(hours=1),
        "nis2_significant_awareness_at_utc": detected + timedelta(hours=1),
        "entity_in_nis2_scope": True,
        "is_significant_service_disruption": False,
        "affects_personal_data": True,
        "linked_rat_ids": ["RAT-001"],
        "affected_data_categories": ["Identificativos"],
        "has_special_categories_art9": False,
        "involves_minors": False,
        "involves_financial_data": False,
        "estimated_affected_subjects": 100,
        "cia_impact": CIABreachImpact(
            confidentiality=True,
            integrity=False,
            availability=False,
            encryption_at_rest_intact=False,
            backup_recovery_verified=True,
        ),
        "malicious_intent": False,
        "containment_status": "investigating",
        "technical_summary": "Resumen técnico sin PII individual.",
    }
    payload.update(overrides)
    return SecurityIncidentTicket(**payload)


def test_rejects_awareness_before_detection_and_invalid_counts():
    detected = datetime(2026, 12, 24, 10, 0, tzinfo=UTC)
    with pytest.raises(ValidationError):
        _make_ticket(
            detected_at_utc=detected,
            controller_awareness_at_utc=detected - timedelta(minutes=1),
        )
    with pytest.raises(ValidationError):
        _make_ticket(
            detected_at_utc=detected,
            nis2_significant_awareness_at_utc=detected - timedelta(minutes=1),
        )
    with pytest.raises(ValidationError):
        _make_ticket(estimated_affected_subjects=-1)
    with pytest.raises(ValidationError):
        IncidentDecisionRecord(
            decision_id="DEC-1",
            incident_id="INC-1",
            decided_by="DPO",
            role="DPO",
            notify_aepd=True,
            notify_csirt_nis2=False,
            notify_data_subjects=False,
            phased_delivery_art33_4=False,
            rationale="corto",
            rules_version="1.0.0",
        )


def test_enisa_risk_very_high_for_ransomware_art9_unencrypted():
    ticket = _make_ticket(
        has_special_categories_art9=True,
        involves_minors=True,
        estimated_affected_subjects=1500,
        cia_impact=CIABreachImpact(
            confidentiality=True,
            integrity=True,
            availability=True,
            encryption_at_rest_intact=False,
            backup_recovery_verified=False,
        ),
        malicious_intent=True,
    )
    risk = compute_enisa_risk(ticket)
    assert risk.risk_level == "very_high"
    assert risk.total_score >= 4.0
    assert len(risk.factor_explanations) >= 3


def test_enisa_risk_high_and_medium_levels():
    high_ticket = _make_ticket(
        has_special_categories_art9=True,
        estimated_affected_subjects=200,
        cia_impact=CIABreachImpact(
            confidentiality=True,
            integrity=False,
            availability=False,
            encryption_at_rest_intact=False,
            backup_recovery_verified=True,
        ),
        malicious_intent=False,
    )
    high_risk = compute_enisa_risk(high_ticket)
    assert high_risk.risk_level == "high"
    assert 3.0 <= high_risk.total_score < 4.0

    medium_ticket = _make_ticket(
        involves_financial_data=True,
        estimated_affected_subjects=100,
        cia_impact=CIABreachImpact(
            confidentiality=True,
            integrity=False,
            availability=False,
            encryption_at_rest_intact=False,
            backup_recovery_verified=True,
        ),
        malicious_intent=True,
    )
    medium_risk = compute_enisa_risk(medium_ticket)
    assert medium_risk.risk_level == "medium"
    assert 2.0 <= medium_risk.total_score < 3.0


def test_enisa_risk_low_for_encrypted_confidentiality_only_or_no_personal_data():
    encrypted_ticket = _make_ticket(
        involves_financial_data=True,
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
    enc_risk = compute_enisa_risk(encrypted_ticket)
    assert enc_risk.risk_level == "low"
    assert enc_risk.total_score < 2.0

    no_pd_ticket = _make_ticket(affects_personal_data=False)
    no_pd_risk = compute_enisa_risk(no_pd_ticket)
    assert no_pd_risk.risk_level == "low"
    assert no_pd_risk.total_score < 2.0
