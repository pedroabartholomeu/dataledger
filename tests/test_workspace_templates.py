import pytest
from fastapi.testclient import TestClient

from backend.core.workspace_templates import (
    WORKSPACE_TEMPLATES_VERSION,
    build_spain_sme_baseline,
)
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app


@pytest.fixture()
def tpl_client(tmp_path):
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def test_build_spain_sme_baseline_returns_6_rats_and_2_vendors():
    rats, vendors = build_spain_sme_baseline()
    assert WORKSPACE_TEMPLATES_VERSION == "1.0.0"
    assert len(rats) == 6
    assert len(vendors) == 2
    rat_ids = {r.id for r in rats}
    assert rat_ids == {f"RAT-BASE-0{i}" for i in range(1, 7)}
    vendor_ids = {v.id for v in vendors}
    assert vendor_ids == {"VND-BASE-01", "VND-BASE-02"}


def test_create_empty_workspace_default_and_explicit(tpl_client):
    client = tpl_client

    r_default = client.post("/api/v1/workspaces", json={"name": "cli-vacio"})
    assert r_default.status_code == 201
    assert r_default.json()["template"] == "empty"
    assert r_default.json()["seeded_counts"] == {"rat_activities": 0, "vendors": 0}

    r_explicit = client.post(
        "/api/v1/workspaces",
        json={"name": "cli-vacio-2", "template": "empty"},
    )
    assert r_explicit.status_code == 201
    assert r_explicit.json()["seeded_counts"] == {"rat_activities": 0, "vendors": 0}

    assert client.post("/api/v1/workspaces/cli-vacio/activate").status_code == 200
    assert client.get("/api/v1/rat/activities").json()["data"] == []
    assert client.get("/api/v1/vendors/processors").json()["data"] == []
    assert client.get("/api/v1/lineage/graph").json()["data"]["nodes"] == []


def test_create_spain_sme_baseline_and_isolation(tpl_client):
    client = tpl_client

    bad = client.post(
        "/api/v1/workspaces",
        json={"name": "bad-tpl", "template": "desconocida"},
    )
    assert bad.status_code == 422

    created = client.post(
        "/api/v1/workspaces",
        json={"name": "pyme-es", "template": "spain_sme_baseline"},
    )
    assert created.status_code == 201
    assert created.json()["template"] == "spain_sme_baseline"
    assert created.json()["seeded_counts"] == {"rat_activities": 6, "vendors": 2}

    assert client.post("/api/v1/workspaces/pyme-es/activate").status_code == 200
    rats = client.get("/api/v1/rat/activities").json()["data"]
    vendors = client.get("/api/v1/vendors/processors").json()["data"]
    lineage = client.get("/api/v1/lineage/graph").json()["data"]

    assert len(rats) == 6
    assert len(vendors) == 2
    assert lineage["summary"]["rat_count"] == 6
    assert lineage["summary"]["vendor_count"] == 2
    assert lineage["summary"]["subprocessor_count"] == 1
    assert lineage["summary"]["international_transfer_edges"] >= 1
    assert any(n["id"] == "COUNTRY-US" for n in lineage["nodes"])

    # Aislamiento: volver a demo no contiene RAT-BASE-* ni VND-BASE-*
    assert client.post("/api/v1/workspaces/demo/activate").status_code == 200
    demo_rat_ids = {item["activity"]["id"] for item in client.get("/api/v1/rat/activities").json()["data"]}
    demo_vnd_ids = {item["vendor"]["id"] for item in client.get("/api/v1/vendors/processors").json()["data"]}
    assert "RAT-BASE-01" not in demo_rat_ids
    assert "VND-BASE-01" not in demo_vnd_ids
