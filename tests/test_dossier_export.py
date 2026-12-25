import hashlib
import io
import json
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app


def test_aepd_dossier_zip_structure_pdfs_and_manifest_hashes(tmp_path: Path) -> None:
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    client = TestClient(app)
    try:
        client.post(
            "/api/v1/workspaces",
            json={"name": "insp-aepd", "template": "spain_sme_baseline"},
        )
        client.post("/api/v1/workspaces/insp-aepd/activate")
        client.post(
            "/api/v1/capa/actions",
            json={
                "title": "Revisar clausulas Art. 28",
                "source_module": "vendors",
                "source_entity_id": "VND-1",
                "severity": "high",
                "owner_role": "Legal",
            },
        )

        resp = client.post("/api/v1/dossier/export")
        assert resp.status_code == 200
        assert "application/zip" in resp.headers["content-type"]
        assert "DataLedger_Dossier_insp-aepd_" in resp.headers["content-disposition"]

        with zipfile.ZipFile(io.BytesIO(resp.content), "r") as zf:
            names = set(zf.namelist())
            expected = {
                "manifest.json",
                "01_Resumen_Ejecutivo/resumen_ejecutivo.pdf",
                "02_RAT_y_EIPD_AI_Act/rat_oficial.pdf",
                "02_RAT_y_EIPD_AI_Act/rat_datos.csv",
                "03_Proveedores_y_TIA/proveedores_tia.pdf",
                "03_Proveedores_y_TIA/proveedores.csv",
                "04_Planes_CAPA/planes_accion_capa.pdf",
                "04_Planes_CAPA/capa.csv",
                "05_Libro_Mayor_SHA256/audit_ledger.pdf",
                "05_Libro_Mayor_SHA256/audit_ledger.json",
            }
            assert expected.issubset(names)

            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            assert manifest["product"] == "DataLedger"
            assert manifest["workspace"] == "insp-aepd"
            assert manifest["ledger_verification_status"] == "valid"
            assert manifest["requires_human_review"] is True

            # Verificar SHA-256 byte a byte de cada archivo y cabecera %PDF-
            for entry in manifest["files"]:
                raw = zf.read(entry["path"])
                assert len(raw) == entry["size_bytes"]
                assert hashlib.sha256(raw).hexdigest() == entry["sha256"]
                if entry["path"].endswith(".pdf"):
                    assert raw.startswith(b"%PDF-")

            # Verificar que el evento dossier.exported quedo sellado dentro del ledger del zip
            ledger_json = json.loads(
                zf.read("05_Libro_Mayor_SHA256/audit_ledger.json").decode("utf-8")
            )
            assert ledger_json["data"]["verification"]["status"] == "valid"
            assert any(
                ev["action"] == "dossier.exported"
                for ev in ledger_json["data"]["events"]
            )
    finally:
        app.dependency_overrides.clear()
