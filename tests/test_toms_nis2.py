import hashlib
import io
import json
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.dossier_exporter import DATALEDGER_VERSION
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app


def _make_client(tmp_path: Path) -> TestClient:
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app)


def test_toms_nis2_rules_ledger_capa_kpis_and_dossier(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    try:
        client.post("/api/v1/workspaces", json={"name": "ws-toms-nis2", "template": "empty"})
        client.post("/api/v1/workspaces/ws-toms-nis2/activate")

        # Crear RAT sensible Art. 9 y proveedor high vinculado
        rat_payload = {
            "id": "RAT-SEC-1",
            "name": "Historia Clinica",
            "department": "Salud",
            "purpose": "Atencion sanitaria",
            "legal_basis": "Art. 6.1.b RGPD",
            "has_special_categories": True,
            "special_category_basis": "Art. 9.2.h RGPD",
            "data_subjects": ["Pacientes"],
            "data_categories": ["Salud"],
            "retention_period": "5 anos",
            "last_reviewed_at": "2026-10-01",
        }
        assert client.post("/api/v1/rat/activities", json=rat_payload).status_code == 200

        vnd_payload = {
            "id": "VND-SEC-1",
            "name": "CloudCritico S.L.",
            "service_category": "Hosting",
            "country": "ES",
            "linked_rat_ids": ["RAT-SEC-1"],
            "dpa_status": "signed",
            "dpa_signed_at": "2026-02-10",
            "dpa_review_cycle_months": 12,
            "last_assessed_at": "2026-08-20",
            "criticality": "high",
        }
        assert client.post("/api/v1/vendors/processors", json=vnd_payload).status_code == 201

        # TOMs con brechas criticas (R-TOM-01, R-TOM-02, R-TOM-03)
        toms_res = client.put(
            "/api/v1/rat/activities/RAT-SEC-1/toms",
            json={
                "encryption_at_rest": False,
                "encryption_in_transit": False,
                "mfa_enforced": False,
                "least_privilege_rbac": True,
                "immutable_backups": False,
                "access_logging": True,
                "restore_tested": False,
                "ens_category_reference": "alto",
            },
        )
        assert toms_res.status_code == 200
        rules = {s["rule_triggered"] for s in toms_res.json()["signals"]}
        assert rules == {"R-TOM-01", "R-TOM-02", "R-TOM-03"}

        # Postura NIS2 sin cert ni SSO/MFA -> R-VND-SEC-01 y R-VND-SEC-03
        sec_res = client.put(
            "/api/v1/vendors/processors/VND-SEC-1/security-posture",
            json={
                "iso_27001_certified": False,
                "ens_certified_level": "none",
                "soc2_type2_certified": False,
                "supports_sso_mfa": False,
                "pentest_last_12m": False,
            },
        )
        assert sec_res.status_code == 200
        v_rules = {s["rule_triggered"] for s in sec_res.json()["security_signals"]}
        assert "R-VND-SEC-01" in v_rules
        assert "R-VND-SEC-03" in v_rules

        # Certificacion caducada -> R-VND-SEC-02
        exp_res = client.put(
            "/api/v1/vendors/processors/VND-SEC-1/security-posture",
            json={
                "iso_27001_certified": True,
                "cert_expiry_utc": "2020-01-01",
                "supports_sso_mfa": True,
                "pentest_last_12m": True,
            },
        )
        assert exp_res.status_code == 200
        assert any(
            s["rule_triggered"] == "R-VND-SEC-02" for s in exp_res.json()["security_signals"]
        )

        # KPIs ejecutivos y sugerencias CAPA
        kpis = client.get("/api/v1/dsar/analytics").json()["data"]
        assert kpis["rat_toms_critical_gaps"] == 1
        assert kpis["vendors_nis2_security_gaps"] == 1

        sug = client.get("/api/v1/capa/suggested").json()["data"]
        reason_codes = {s["reason_code"] for s in sug}
        assert "TOMS_CRITICAL_GAP" in reason_codes
        assert "VENDOR_SECURITY_NIS2_GAP" in reason_codes

        # Dossier AEPD ZIP incluye riesgos_dpia_lia_toms.json y SHA-256 valido en manifest.json
        zip_resp = client.post("/api/v1/dossier/export")
        assert zip_resp.status_code == 200
        with zipfile.ZipFile(io.BytesIO(zip_resp.content), "r") as zf:
            assert "02_RAT_y_EIPD_AI_Act/riesgos_dpia_lia_toms.json" in zf.namelist()
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            assert manifest["version"] == DATALEDGER_VERSION
            for entry in manifest["files"]:
                raw = zf.read(entry["path"])
                assert hashlib.sha256(raw).hexdigest() == entry["sha256"]

        # Integridad del Libro Mayor SHA-256
        assert client.get("/api/v1/ledger/verify").json()["data"]["status"] == "valid"
    finally:
        app.dependency_overrides.clear()
