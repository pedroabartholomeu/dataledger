from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app


def _make_client(tmp_path: Path) -> TestClient:
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app)


def test_capa_crud_suggestions_exports_and_kpis(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    try:
        # Crear workspace con plantilla Espana (6 RAT + 2 Vendors) para generar sugerencias reales
        w_resp = client.post(
            "/api/v1/workspaces",
            json={"name": "acme-capa", "template": "spain_sme_baseline"},
        )
        assert w_resp.status_code == 201
        client.post("/api/v1/workspaces/acme-capa/activate")

        # Crear CAPA manual (vencida en el pasado para comprobar capa_overdue_count)
        create_resp = client.post(
            "/api/v1/capa/actions",
            json={
                "title": "Implantar rotacion trimestral de claves",
                "description": "Control preventivo Art. 32",
                "source_module": "manual",
                "source_entity_id": "SEC-01",
                "severity": "high",
                "owner_role": "CISO",
                "due_date_utc": "2020-01-01T00:00:00Z",
            },
        )
        assert create_resp.status_code == 201
        created = create_resp.json()["data"]
        assert created["capa_id"] == "CAPA-001"
        assert created["status"] == "open"

        # KPIs reflejan 1 CAPA abierta y 1 vencida
        kpis = client.get("/api/v1/dsar/analytics").json()["data"]
        assert kpis["capa_open_count"] == 1
        assert kpis["capa_overdue_count"] == 1

        # Sugerencias deduplicadas desde alertas reales
        sug_resp = client.get("/api/v1/capa/suggested")
        assert sug_resp.status_code == 200
        suggestions = sug_resp.json()["data"]
        assert isinstance(suggestions, list)
        if suggestions:
            first = suggestions[0]
            # Crear desde sugerencia debe eliminarla de /suggested (deduplicacion)
            s_create = client.post(
                "/api/v1/capa/actions",
                json={
                    "title": first["title"],
                    "description": first["description"],
                    "source_module": first["source_module"],
                    "source_entity_id": first["source_entity_id"],
                    "severity": first["severity"],
                    "owner_role": first["owner_role"],
                },
            )
            assert s_create.status_code == 201
            sug_after = client.get("/api/v1/capa/suggested").json()["data"]
            assert not any(
                s["source_module"] == first["source_module"]
                and s["source_entity_id"] == first["source_entity_id"]
                for s in sug_after
            )

        # Cerrar CAPA-001 y verificar closed_at_utc + KPIs actualizados
        patch_resp = client.patch(
            "/api/v1/capa/actions/CAPA-001",
            json={"status": "verified_closed", "evidence_note": "Verificado en auditoria."},
        )
        assert patch_resp.status_code == 200
        updated = patch_resp.json()["data"]
        assert updated["status"] == "verified_closed"
        assert updated["closed_at_utc"] is not None

        kpis_after = client.get("/api/v1/dsar/analytics").json()["data"]
        assert kpis_after["capa_overdue_count"] == 0

        # Exportacion CSV y PDF
        csv_resp = client.get("/api/v1/capa/export?format=csv")
        assert csv_resp.status_code == 200
        assert csv_resp.content.startswith(b"\xef\xbb\xbf")
        assert "CAPA-001" in csv_resp.text

        pdf_resp = client.get("/api/v1/capa/export?format=pdf")
        assert pdf_resp.status_code == 200
        assert "application/pdf" in pdf_resp.headers["content-type"]
        assert pdf_resp.content.startswith(b"%PDF-")

        # 404 para CAPA inexistente
        assert client.patch("/api/v1/capa/actions/CAPA-999", json={"status": "open"}).status_code == 404
    finally:
        app.dependency_overrides.clear()
