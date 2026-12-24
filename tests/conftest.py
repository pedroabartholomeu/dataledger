from datetime import date

import pytest

from backend.modules.rat_grc.models import TreatmentActivity


@pytest.fixture
def compliant_health_treatment() -> TreatmentActivity:
    return TreatmentActivity(
        id="TEST-HEALTH-OK",
        name="Historiales Clínicos",
        department="Médico",
        purpose="Asistencia sanitaria",
        legal_basis="Art. 6.1.b RGPD",
        special_category_basis="Art. 9.2.h RGPD",
        has_special_categories=True,
        retention_period="5 años desde el alta asistencial (Ley 41/2002)",
        review_cycle_months=6,
        last_reviewed_at=date(2026, 11, 1),
        implemented_controls=[
            "CTRL-RBAC",
            "CTRL-BACKUP",
            "CTRL-ENC-REST",
            "CTRL-ENC-TRANSIT",
            "CTRL-MFA",
            "CTRL-AUDIT-LOG",
        ],
    )
