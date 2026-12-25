import io
import json
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.dossier_exporter import DATALEDGER_VERSION
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app


def _make_client(tmp_path: Path) -> TestClient:
    manager = WorkspaceManager(base_dir=tmp_path / "ws")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app)


def test_crosswalk_16_controls_exports_analytics_and_dossier_08(tmp_path: Path):
    client = _make_client(tmp_path)
    try:
        # Crear workspace con plantilla pyme para tener RAT + Proveedores reales
        assert (
            client.post(
                "/api/v1/workspaces",
                json={"name": "pyme-cw", "template": "spain_sme_baseline"},
            ).status_code
            == 201
        )
        assert client.post("/api/v1/workspaces/pyme-cw/activate").status_code == 200

        res = client.get("/api/v1/crosswalk/matrix")
        assert res.status_code == 200
        matrix = res.json()["data"]
        assert len(matrix["controls"]) == 16
        fw_ids = {s["framework"] for s in matrix["framework_scores"]}
        assert fw_ids == {"RGPD", "LOPDGDD", "NIS2", "ENS", "EU_AI_ACT"}

        csv_res = client.get("/api/v1/crosswalk/export?format=csv")
        assert csv_res.status_code == 200
        assert csv_res.content.startswith(b"\xef\xbb\xbf")
        assert b"CW-01" in csv_res.content and b"CW-16" in csv_res.content

        pdf_res = client.get("/api/v1/crosswalk/export?format=pdf")
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert pdf_res.content.startswith(b"%PDF-")

        # Analytics incluye framework_scores y contadores privacy_gate_*
        analytics_res = client.get("/api/v1/dsar/analytics")
        assert analytics_res.status_code == 200
        kpis = analytics_res.json()["data"]
        assert len(kpis["framework_scores"]) == 5
        assert "privacy_gate_total" in kpis

        # Dossier AEPD .zip incluye 08_Matriz_Multinormativa/
        dossier = client.post("/api/v1/dossier/export")
        assert dossier.status_code == 200
        with zipfile.ZipFile(io.BytesIO(dossier.content)) as zf:
            names = set(zf.namelist())
            assert "08_Matriz_Multinormativa/crosswalk_multinormativo.pdf" in names
            assert "08_Matriz_Multinormativa/crosswalk.csv" in names
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            assert manifest["version"] == DATALEDGER_VERSION
            paths = {f["path"] for f in manifest["files"]}
            assert "08_Matriz_Multinormativa/crosswalk_multinormativo.pdf" in paths
    finally:
        app.dependency_overrides.clear()
