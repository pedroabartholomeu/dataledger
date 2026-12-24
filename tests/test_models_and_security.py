from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from backend.core.ai_client import validate_loopback_url
from backend.core.database import resolve_sqlite_target
from backend.core.logging_config import sanitize_log_text
from backend.modules.rat_grc.models import (
    ControlAssessment,
    LegalBasisArt6,
    PurposeLegalBasis,
    TreatmentActivity,
)


def _base_payload(**overrides):
    data = {
        "id": "RAT-SEC-01",
        "name": "Tratamiento Base",
        "department": "IT",
        "controller_name": "Demo S.L.",
        "controller_contact": "privacidad@demo.invalid",
        "purpose_bases": [
            PurposeLegalBasis(
                purpose="Gestión interna de soporte técnico",
                legal_basis_code=LegalBasisArt6.LEGITIMATE_INTEREST,
            )
        ],
        "data_subjects": ["Empleados"],
        "data_categories": ["Identificativos"],
        "review_cycle_months": 12,
        "last_reviewed_at": date(2026, 11, 1),
    }
    data.update(overrides)
    return data


def test_rejects_unknown_control_id():
    with pytest.raises(ValidationError):
        ControlAssessment(control_id="CTRL-INVENTADO", status="implemented")


def test_rejects_not_applicable_without_justification():
    with pytest.raises(ValidationError):
        ControlAssessment(control_id="CTRL-MFA", status="not_applicable", justification="corto")


def test_rejects_contradictory_sensitive_category():
    with pytest.raises(ValidationError):
        TreatmentActivity(**_base_payload(data_categories=["Salud"], has_special_categories=False))


def test_rejects_future_review_date_and_invalid_cycle():
    with pytest.raises(ValidationError):
        TreatmentActivity(**_base_payload(last_reviewed_at=date.today() + timedelta(days=5)))
    with pytest.raises(ValidationError):
        TreatmentActivity(**_base_payload(review_cycle_months=0))


def test_rejects_international_transfer_without_destination_or_safeguard():
    with pytest.raises(ValidationError):
        TreatmentActivity(**_base_payload(international_transfers=True))


def test_ai_client_blocks_remote_hosts():
    assert validate_loopback_url("http://127.0.0.1:11434") == "http://127.0.0.1:11434"
    assert validate_loopback_url("http://localhost:11434/") == "http://localhost:11434"
    with pytest.raises(ValueError):
        validate_loopback_url("https://api.remota-externa.example.com")


def test_database_url_rejects_non_sqlite():
    assert resolve_sqlite_target("sqlite:///:memory:") == ":memory:"
    with pytest.raises(ValueError):
        resolve_sqlite_target("postgresql://user:pass@localhost/db")


def test_log_sanitizer_redacts_spanish_pii():
    raw = "DNI 12345678Z NIE X1234567L email test@demo.es tel +34 612 345 678 IBAN ES9121000418450200051332"
    clean = sanitize_log_text(raw)
    for secret in ["12345678Z", "X1234567L", "test@demo.es", "612 345 678", "ES9121000418450200051332"]:
        assert secret not in clean


def test_dsar_draft_response_uses_local_ollama_when_enabled_and_falls_back(monkeypatch, tmp_path):
    import httpx
    from fastapi.testclient import TestClient

    from backend.core.ai_client import LocalAIClient
    from backend.core.config import settings
    from backend.core.workspaces import WorkspaceManager, get_workspace_manager
    from backend.main import app

    manager = WorkspaceManager(base_dir=tmp_path / "ws", legacy_demo_db=tmp_path / "none.db")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    try:
        with TestClient(app) as client:
            payload = {
                "request_id": "DSAR-LLM-1",
                "requester_ref": "TIT-2026-0999",
                "right_type": "access",
                "department_assigned": "IT",
                "channel": "web_form",
                "received_at": "2026-12-01",
                "identity_status": "verified",
                "identity_verified_at": "2026-12-02",
                "status": "in_progress",
                "extended": False,
                "linked_rat_ids": [],
                "lodge_lock_art32_lopdgdd": False,
                "summary_note": "Prueba fallback Ollama local.",
            }
            assert client.post("/api/v1/dsar/requests", json=payload).status_code == 200

            monkeypatch.setattr(settings, "ollama_enabled", True)

            async def _ok_avail(self):
                return True

            async def _ok_gen(self, system_prompt: str, user_prompt: str) -> str:
                return "BORRADOR OLLAMA LOCAL VERIFICADO"

            monkeypatch.setattr(LocalAIClient, "is_available", _ok_avail)
            monkeypatch.setattr(LocalAIClient, "generate_draft", _ok_gen)
            ok_resp = client.post("/api/v1/dsar/requests/DSAR-LLM-1/draft-response")
            assert ok_resp.status_code == 200
            assert ok_resp.json()["source"] == "local_ollama"
            assert "OLLAMA LOCAL" in ok_resp.json()["draft"]

            async def _fail_gen(self, system_prompt: str, user_prompt: str) -> str:
                raise httpx.ConnectError("offline")

            monkeypatch.setattr(LocalAIClient, "generate_draft", _fail_gen)
            fb_resp = client.post("/api/v1/dsar/requests/DSAR-LLM-1/draft-response")
            assert fb_resp.status_code == 200
            assert fb_resp.json()["source"] == "deterministic_fallback"
    finally:
        app.dependency_overrides.clear()
