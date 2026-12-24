from datetime import UTC, date, datetime, timedelta

from backend.modules.dsar_ops.analytics import compute_privacy_ops_kpis
from backend.modules.dsar_ops.models import DSARRequest, DSARRightType, DSARStatus, IdentityStatus
from backend.modules.incidents.models import CIABreachImpact, SecurityIncidentTicket
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.shadow_data.models import ShadowDataFinding, ShadowDataScanRecord


def test_analytics_empty_state_returns_safe_zeros_and_100_sla():
    kpis = compute_privacy_ops_kpis([], [], [], [], reference_date=date(2026, 12, 24))
    assert kpis.rat_total_activities == 0
    assert kpis.shadow_total_scans == 0
    assert kpis.incidents_total_tickets == 0
    assert kpis.dsar_total_requests == 0
    assert kpis.dsar_sla_compliance_pct == 100.0
    assert kpis.department_bottlenecks == []


def test_analytics_aggregates_all_4_phases_and_detects_department_bottlenecks():
    rats = [
        TreatmentActivity(
            id="RAT-001",
            name="Historiales",
            department="Dirección Médica",
            purpose="Salud",
            legal_basis="Art. 6.1.b RGPD",
            has_special_categories=True,
            retention_period="5 años",
            review_cycle_months=6,
            last_reviewed_at=date(2026, 10, 1),
            implemented_controls=["CTRL-RBAC", "CTRL-BACKUP"],
            dpo_validated=False,
        ),
        TreatmentActivity(
            id="RAT-002",
            name="Nóminas",
            department="Recursos Humanos",
            purpose="Laboral",
            legal_basis="Art. 6.1.b RGPD",
            involves_financial_data=True,
            retention_period="4 años",
            review_cycle_months=12,
            last_reviewed_at=date(2026, 10, 1),
            implemented_controls=["CTRL-RBAC", "CTRL-BACKUP", "CTRL-MFA", "CTRL-ENC-TRANSIT", "CTRL-AUDIT-LOG"],
            dpo_validated=True,
        ),
    ]
    scans = [
        ShadowDataScanRecord(
            scan_id="SHD-1",
            filename_sanitized="salud.csv",
            file_format="csv",
            file_size_bytes=512,
            file_sha256="a" * 64,
            rows_sampled=2,
            columns_analyzed=2,
            rules_version="1.0.0",
            column_findings=[],
            shadow_findings=[
                ShadowDataFinding(
                    finding_id="SHD-1-F001",
                    scan_id="SHD-1",
                    rule_triggered="R-SHD-01",
                    severity="critical",
                    inferred_category="Salud",
                    legal_ref="Art. 9",
                    explanation="Crítico",
                )
            ],
            dpo_disposition="pending",
        )
    ]
    detected = datetime.now(UTC) - timedelta(hours=30)
    incidents = [
        SecurityIncidentTicket(
            incident_id="INC-1",
            title="Ransomware",
            source_system="EDR",
            detected_at_utc=detected,
            controller_awareness_at_utc=detected + timedelta(hours=1),
            nis2_significant_awareness_at_utc=detected + timedelta(hours=1),
            entity_in_nis2_scope=True,
            is_significant_service_disruption=True,
            affects_personal_data=True,
            has_special_categories_art9=True,
            involves_minors=True,
            estimated_affected_subjects=1500,
            cia_impact=CIABreachImpact(confidentiality=True, integrity=True, availability=True),
            malicious_intent=True,
        )
    ]
    dsars = [
        DSARRequest(
            request_id="DSAR-1",
            requester_ref="TIT-1",
            right_type=DSARRightType.OBJECTION,
            department_assigned="Marketing",
            channel="email",
            received_at=date(2026, 11, 1),
            identity_status=IdentityStatus.VERIFIED,
            status=DSARStatus.IN_PROGRESS,
        ),
        DSARRequest(
            request_id="DSAR-2",
            requester_ref="TIT-2",
            right_type=DSARRightType.ACCESS,
            department_assigned="Dirección Médica",
            channel="web_form",
            received_at=date(2026, 12, 1),
            identity_status=IdentityStatus.VERIFIED,
            status=DSARStatus.RESPONDED,
            responded_at=date(2026, 12, 11),
        ),
        DSARRequest(
            request_id="DSAR-3",
            requester_ref="TIT-3",
            right_type=DSARRightType.PORTABILITY,
            department_assigned="Dirección Médica",
            channel="web_form",
            received_at=date(2026, 12, 5),
            identity_status=IdentityStatus.VERIFIED,
            status=DSARStatus.EXTENDED,
            extended=True,
            extension_notified_at=date(2026, 12, 15),
            extension_reason="Extracción técnica compleja desde múltiples sistemas.",
        ),
    ]

    kpis = compute_privacy_ops_kpis(dsars, rats, scans, incidents, reference_date=date(2026, 12, 24))
    assert kpis.rat_total_activities == 2
    assert kpis.rat_critical_findings >= 1
    assert kpis.rat_validated_pct == 50.0
    assert kpis.shadow_total_scans == 1
    assert kpis.shadow_critical_findings == 1
    assert kpis.shadow_pending_dispositions == 1
    assert kpis.incidents_total_tickets == 1
    assert kpis.incidents_high_risk == 1
    assert kpis.incidents_urgent_clocks >= 1
    assert kpis.dsar_total_requests == 3
    assert kpis.dsar_open_requests == 2
    assert kpis.dsar_overdue_count == 1
    assert kpis.dsar_avg_resolution_days == 10.0
    assert kpis.dsar_extension_rate_pct == 33.3
    assert kpis.department_bottlenecks[0].department == "Marketing"
    assert kpis.department_bottlenecks[0].is_bottleneck is True
    assert kpis.department_bottlenecks[1].department == "Dirección Médica"
    assert kpis.department_bottlenecks[1].is_bottleneck is False
