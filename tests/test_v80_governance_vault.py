import hashlib
import io
import json
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app


def _make_client(tmp_path: Path) -> tuple[TestClient, WorkspaceManager]:
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app), manager


def test_dpo_opinions_lifecycle_exports_and_executive_alert(tmp_path: Path):
    client, _ = _make_client(tmp_path)
    try:
        r_create = client.post(
            "/api/v1/opinions",
            json={
                "opinion_date": "2026-11-15",
                "requesting_department": "Marketing",
                "subject": "Transferencia de leads a CRM externo",
                "linked_rat_ids": ["RAT-001"],
                "linked_vendor_ids": ["VND-003"],
                "risk_level": "high",
                "dpo_recommendation": "Bloquear transferencia hasta firmar DPA y completar TIA.",
                "legal_reference": "Arts. 44-49 RGPD",
            },
        )
        assert r_create.status_code == 201
        created = r_create.json()["data"]
        assert created["opinion_id"] == "DIC-001"
        assert created["is_high_risk_assumed"] is False

        r_dec = client.patch(
            "/api/v1/opinions/DIC-001/decision",
            json={
                "management_decision": "rejected_risk_assumed",
                "management_decision_date": "2026-11-18",
                "management_rationale": "Dirección asume el riesgo durante 30 días.",
            },
        )
        assert r_dec.status_code == 200
        updated = r_dec.json()["data"]
        assert updated["is_high_risk_assumed"] is True

        r_list = client.get("/api/v1/opinions")
        assert r_list.status_code == 200
        assert r_list.json()["high_risk_assumed_count"] == 1

        r_csv = client.get("/api/v1/opinions/export?format=csv")
        assert r_csv.status_code == 200
        assert "DIC-001" in r_csv.text

        r_pdf = client.get("/api/v1/opinions/DIC-001/export?format=pdf")
        assert r_pdf.status_code == 200
        assert r_pdf.headers["content-type"] == "application/pdf"
        assert r_pdf.content.startswith(b"%PDF-")

        r_kpi = client.get("/api/v1/dsar/analytics")
        assert r_kpi.status_code == 200
        assert r_kpi.json()["data"]["opinions_total"] == 1
        assert r_kpi.json()["data"]["opinions_risk_assumed_count"] == 1

        r_ver = client.get("/api/v1/ledger/verify")
        assert r_ver.status_code == 200
        assert r_ver.json()["data"]["status"] == "valid"
    finally:
        app.dependency_overrides.clear()


def test_evidence_vault_upload_tamper_detection_and_dossier_packaging(tmp_path: Path):
    client, manager = _make_client(tmp_path)
    try:
        # Rechazo de extensión no permitida
        r_bad = client.post(
            "/api/v1/evidences/upload",
            files={"file": ("malware.exe", b"MZ123", "application/octet-stream")},
            data={"entity_type": "rat", "entity_id": "RAT-001", "notes": "test"},
        )
        assert r_bad.status_code == 422

        # Rechazo de path traversal
        r_trav = client.post(
            "/api/v1/evidences/upload",
            files={"file": ("../secret.txt", b"hola", "text/plain")},
            data={"entity_type": "rat", "entity_id": "RAT-001"},
        )
        assert r_trav.status_code == 422

        # Subida válida
        payload = b"Acta determinista de auditoria Art. 32 RGPD"
        expected_sha = hashlib.sha256(payload).hexdigest()
        r_up = client.post(
            "/api/v1/evidences/upload",
            files={"file": ("acta_art32.txt", payload, "text/plain")},
            data={"entity_type": "rat", "entity_id": "RAT-001", "notes": "Acta firmada"},
        )
        assert r_up.status_code == 201
        ev = r_up.json()["data"]
        assert ev["evidence_id"] == "EVD-001"
        assert ev["sha256_hash"] == expected_sha

        # Descarga y verificación íntegra
        r_dl = client.get("/api/v1/evidences/EVD-001/download")
        assert r_dl.status_code == 200
        assert r_dl.content == payload
        assert r_dl.headers["x-evidence-sha256"] == expected_sha

        r_ver_one = client.get("/api/v1/evidences/EVD-001/verify")
        assert r_ver_one.status_code == 200
        assert r_ver_one.json()["data"]["status"] == "verified"

        # Crear también un dictamen para comprobar 08_Dictamenes_DPO y 09_Boveda_Evidencias en Dossier
        client.post(
            "/api/v1/opinions",
            json={
                "opinion_date": "2026-11-20",
                "requesting_department": "IT",
                "subject": "Revisión de backups inmutables",
                "risk_level": "medium",
                "dpo_recommendation": "Activar retención WORM 30 días.",
                "legal_reference": "Art. 32 RGPD",
            },
        )
        r_zip = client.post("/api/v1/dossier/export")
        assert r_zip.status_code == 200
        with zipfile.ZipFile(io.BytesIO(r_zip.content), "r") as zf:
            names = set(zf.namelist())
            assert "08_Matriz_Multinormativa/crosswalk_multinormativo.pdf" in names
            assert "08_Dictamenes_DPO/dictamenes_dpo.pdf" in names
            assert "08_Dictamenes_DPO/dictamenes_dpo.csv" in names
            assert "08_Dictamenes_DPO/DIC-001.pdf" in names
            assert "09_Boveda_Evidencias/inventario_evidencias.json" in names
            assert f"09_Boveda_Evidencias/{ev['stored_filename']}" in names
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            manifest_paths = {f["path"]: f["sha256"] for f in manifest["files"]}
            assert manifest_paths[f"09_Boveda_Evidencias/{ev['stored_filename']}"] == expected_sha

        # Alterar archivo en disco y verificar detección forense
        ev_file = manager.get_workspace_evidences_dir("demo") / ev["stored_filename"]
        ev_file.write_bytes(b"CONTENIDO ALTERADO")
        r_bulk = client.post("/api/v1/evidences/verify-all")
        assert r_bulk.status_code == 200
        assert r_bulk.json()["tampered_count"] == 1

        # Borrado y cadena íntegra
        r_del = client.delete("/api/v1/evidences/EVD-001")
        assert r_del.status_code == 200
        assert not ev_file.exists()
        assert client.get("/api/v1/ledger/verify").json()["data"]["status"] == "valid"
    finally:
        app.dependency_overrides.clear()


def test_annual_report_snapshots_diff_and_multi_workspace_overview(tmp_path: Path):
    client, _ = _make_client(tmp_path)
    try:
        # Generar Memoria Anual PDF y Markdown
        r_pdf = client.get(
            "/api/v1/annual-report/export?format=pdf&start_date=2026-01-01&end_date=2026-12-31"
        )
        assert r_pdf.status_code == 200
        assert r_pdf.headers["content-type"] == "application/pdf"
        assert r_pdf.content.startswith(b"%PDF-")
        first_snap_id = r_pdf.headers["x-audit-snapshot-id"]

        r_md = client.get("/api/v1/annual-report/export?format=markdown")
        assert r_md.status_code == 200
        assert "Memoria Anual del Delegado de Protección de Datos" in r_md.text

        # Añadir un RAT después del primer snapshot para comprobar el Diff
        r_rat = client.post(
            "/api/v1/rat/activities",
            json={
                "id": "RAT-DIFF-01",
                "name": "Portal de Facturación",
                "department": "Finanzas",
                "purpose": "Facturación a clientes",
                "legal_basis": "Art. 6.1.b RGPD",
                "retention_period": "6 años (Código de Comercio)",
                "review_cycle_months": 12,
                "last_reviewed_at": "2026-11-01",
                "implemented_controls": ["CTRL-RBAC", "CTRL-BACKUP"],
            },
        )
        assert r_rat.status_code in {200, 201}

        r_snaps = client.get("/api/v1/annual-report/snapshots")
        assert r_snaps.status_code == 200
        assert r_snaps.json()["count"] >= 2

        r_diff = client.get(f"/api/v1/annual-report/diff?snapshot_id={first_snap_id}")
        assert r_diff.status_code == 200
        diff = r_diff.json()["data"]
        assert diff["rat_delta"] == 1
        assert "RAT-DIFF-01" in diff["rat_added_ids"]

        # Multi-Workspace Consultancy Overview
        r_ws = client.post(
            "/api/v1/workspaces",
            json={"name": "cliente-acme", "template": "spain_sme_baseline"},
        )
        assert r_ws.status_code == 201

        r_over = client.get("/api/v1/workspaces/overview")
        assert r_over.status_code == 200
        over = r_over.json()
        assert over["total_workspaces"] == 2
        assert over["client_workspaces_count"] == 1
        names = {w["name"]: w for w in over["workspaces"]}
        assert "demo" in names and names["demo"]["is_demo"] is True
        assert "cliente-acme" in names and names["cliente-acme"]["is_demo"] is False
        assert names["cliente-acme"]["rat_count"] >= 6
        assert names["cliente-acme"]["ledger_status"] == "valid"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.auth_strict
def test_v80_endpoints_require_local_auth_session(tmp_path: Path):
    client, _ = _make_client(tmp_path)
    try:
        for path in (
            "/api/v1/opinions",
            "/api/v1/evidences",
            "/api/v1/annual-report/snapshots",
            "/api/v1/workspaces/overview",
        ):
            resp = client.get(path)
            assert resp.status_code == 401, f"Se esperaba 401 en {path}, recibido {resp.status_code}"
    finally:
        app.dependency_overrides.clear()
