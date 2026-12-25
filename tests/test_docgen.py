from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app


def _make_client(tmp_path: Path) -> TestClient:
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app)


def test_docgen_layered_notice_and_dpa_draft(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    try:
        client.post("/api/v1/workspaces", json={"name": "ws-docgen", "template": "empty"})
        client.post("/api/v1/workspaces/ws-docgen/activate")

        rat_payload = {
            "id": "RAT-DG-1",
            "name": "Historia Clinica <script>alert(1)</script>",
            "department": "Salud",
            "purpose": "Atencion medica",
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
            "id": "VND-DG-1",
            "name": "CloudUS Inc.",
            "service_category": "Infraestructura Cloud",
            "country": "US",
            "linked_rat_ids": ["RAT-DG-1"],
            "dpa_status": "in_negotiation",
            "dpa_review_cycle_months": 12,
            "last_assessed_at": "2026-08-01",
            "international_transfer": True,
            "transfer_safeguard": "SCC Art. 46 RGPD",
            "criticality": "high",
            "subprocessors": [
                {"name": "SubBackup LLC", "country": "US", "purpose": "Backups cifrados"}
            ],
        }
        assert client.post("/api/v1/vendors/processors", json=vnd_payload).status_code == 201

        # Preview=true NO sella evento en ledger
        prev_json = client.get("/api/v1/docgen/rat/RAT-DG-1/layered-notice?format=json&preview=true")
        assert prev_json.status_code == 200
        data = prev_json.json()["data"]
        assert data["requires_human_review"] is True
        assert data["has_special_categories"] is True
        assert data["has_international_transfers"] is True
        assert any("Art. 9" in row["value"] for row in data["layer_1"])
        assert any("SCC Art. 46" in row["value"] for row in data["layer_1"])

        # HTML escapado (cero XSS) y sella evento cuando preview=false
        html_res = client.get("/api/v1/docgen/rat/RAT-DG-1/layered-notice?format=html")
        assert html_res.status_code == 200
        assert "<script>" not in html_res.text
        assert "&lt;script&gt;" in html_res.text

        md_res = client.get("/api/v1/docgen/rat/RAT-DG-1/layered-notice?format=md")
        assert md_res.status_code == 200
        assert "1.ª Capa" in md_res.text
        assert "Art. 32 LOPDGDD" in md_res.text

        pdf_res = client.get("/api/v1/docgen/rat/RAT-DG-1/layered-notice?format=pdf")
        assert pdf_res.status_code == 200
        assert pdf_res.content.startswith(b"%PDF-")

        # Borrador DPA Art. 28 con Anexo I de subencargados
        dpa_json = client.get("/api/v1/docgen/vendors/VND-DG-1/dpa-draft?format=json")
        assert dpa_json.status_code == 200
        dpa_data = dpa_json.json()["data"]
        assert dpa_data["requires_human_review"] is True
        assert len(dpa_data["annex_i_subprocessors"]) == 1
        assert dpa_data["annex_i_subprocessors"][0]["name"] == "SubBackup LLC"

        dpa_md = client.get("/api/v1/docgen/vendors/VND-DG-1/dpa-draft?format=md")
        assert dpa_md.status_code == 200
        assert "Anexo I" in dpa_md.text
        assert "SubBackup LLC" in dpa_md.text

        dpa_pdf = client.get("/api/v1/docgen/vendors/VND-DG-1/dpa-draft?format=pdf")
        assert dpa_pdf.status_code == 200
        assert dpa_pdf.content.startswith(b"%PDF-")

        # Verificar sellado en el Libro Mayor SHA-256
        events = client.get("/api/v1/ledger/events?module=docgen").json()["data"]["events"]
        actions = {e["action"] for e in events}
        assert "docgen.layered_notice_generated" in actions
        assert "docgen.dpa_draft_generated" in actions
        assert client.get("/api/v1/ledger/verify").json()["data"]["status"] == "valid"
    finally:
        app.dependency_overrides.clear()
