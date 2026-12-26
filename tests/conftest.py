from datetime import date

import pytest

from backend.core.config import settings
from backend.modules.rat_grc.models import TreatmentActivity


@pytest.fixture(autouse=True)
def _bypass_local_auth_for_legacy_tests(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch):
    """Mantiene auth_enabled=True en runtime real; solo lo omite fuera de test_local_auth.py."""
    if "test_local_auth" in request.node.nodeid or request.node.get_closest_marker("auth_strict"):
        return
    monkeypatch.setattr(settings, "auth_enabled", False)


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
