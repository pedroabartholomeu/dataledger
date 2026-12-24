import sqlite3
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.core.workspaces import (
    MAX_BACKUP_BYTES,
    SQLITE_MAGIC_HEADER,
    WorkspaceManager,
    get_workspace_manager,
    validate_workspace_name,
)
from backend.main import app
from backend.modules.rat_grc.models import LegalBasisArt6


@pytest.fixture
def ws_client(tmp_path: Path):
    ws_dir = tmp_path / "workspaces"
    manager = WorkspaceManager(base_dir=ws_dir, legacy_demo_db=tmp_path / "no_legacy.db")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    try:
        with TestClient(app) as client:
            yield client, manager
    finally:
        app.dependency_overrides.clear()


def _rat_payload(rat_id: str, name: str = "Tratamiento Cliente"):
    return {
        "id": rat_id,
        "name": name,
        "department": "IT",
        "controller_name": "Cliente A S.L.",
        "controller_contact": "privacidad@cliente.invalid",
        "purpose_bases": [
            {
                "purpose": "Soporte técnico interno",
                "legal_basis_code": LegalBasisArt6.LEGITIMATE_INTEREST.value,
            }
        ],
        "data_subjects": ["Empleados"],
        "data_categories": ["Identificativos"],
        "review_cycle_months": 12,
        "last_reviewed_at": date(2026, 11, 1).isoformat(),
    }


def test_validate_workspace_name_accepts_safe_slugs_and_blocks_traversal():
    assert validate_workspace_name("demo") == "demo"
    assert validate_workspace_name("cliente-a") == "cliente-a"
    assert validate_workspace_name("acme_2026") == "acme_2026"

    for bad in [
        "",
        "x",
        "../evil",
        "a/b",
        "a\\b",
        "con",
        "nul",
        "COM1",
        "Cliente A",
        "Mayus",
        "a" * 41,
    ]:
        with pytest.raises(ValueError):
            validate_workspace_name(bad)


def test_workspace_lifecycle_isolation_and_health(ws_client):
    client, _ = ws_client

    listed = client.get("/api/v1/workspaces")
    assert listed.status_code == 200
    assert listed.json()["active_workspace"] == "demo"
    assert [w["name"] for w in listed.json()["workspaces"]] == ["demo"]

    health_demo = client.get("/health").json()
    assert health_demo["active_workspace"] == "demo"
    assert health_demo["demo_mode"] is True

    # Invalid name -> 422
    assert client.post("/api/v1/workspaces", json={"name": "../hack"}).status_code == 422

    # Create cliente-a -> 201, duplicate -> 409
    created = client.post("/api/v1/workspaces", json={"name": "cliente-a"})
    assert created.status_code == 201
    assert created.json()["name"] == "cliente-a"
    assert client.post("/api/v1/workspaces", json={"name": "cliente-a"}).status_code == 409

    # Activate cliente-a and confirm /health switches
    act = client.post("/api/v1/workspaces/cliente-a/activate")
    assert act.status_code == 200
    assert act.json()["active_workspace"] == "cliente-a"
    health_cli = client.get("/health").json()
    assert health_cli["active_workspace"] == "cliente-a"
    assert health_cli["demo_mode"] is False

    # Write RAT-CLI-1 in cliente-a
    save = client.post("/api/v1/rat/activities", json=_rat_payload("RAT-CLI-1"))
    assert save.status_code == 200
    assert [e["activity"]["id"] for e in client.get("/api/v1/rat/activities").json()["data"]] == [
        "RAT-CLI-1"
    ]

    # Switch back to demo -> RAT-CLI-1 must NOT leak into demo
    assert client.post("/api/v1/workspaces/demo/activate").status_code == 200
    demo_ids = [e["activity"]["id"] for e in client.get("/api/v1/rat/activities").json()["data"]]
    assert "RAT-CLI-1" not in demo_ids


def test_workspace_backup_and_restore_roundtrip_and_rejects_invalid_files(ws_client, tmp_path: Path):
    client, _ = ws_client
    assert client.post("/api/v1/workspaces", json={"name": "cliente-b"}).status_code == 201
    assert client.post("/api/v1/workspaces/cliente-b/activate").status_code == 200
    assert client.post("/api/v1/rat/activities", json=_rat_payload("RAT-BKP-1")).status_code == 200

    # Download backup
    bkp = client.get("/api/v1/workspaces/cliente-b/backup")
    assert bkp.status_code == 200
    assert "application/x-sqlite3" in bkp.headers["content-type"]
    assert bkp.content.startswith(SQLITE_MAGIC_HEADER)

    # Delete record and verify it's gone
    assert client.delete("/api/v1/rat/activities/RAT-BKP-1").status_code == 200
    assert client.get("/api/v1/rat/activities").json()["data"] == []

    # Restore valid backup -> record returns
    restored = client.post(
        "/api/v1/workspaces/cliente-b/restore",
        files={"file": ("cliente-b.db", bkp.content, "application/x-sqlite3")},
    )
    assert restored.status_code == 200
    ids = [e["activity"]["id"] for e in client.get("/api/v1/rat/activities").json()["data"]]
    assert ids == ["RAT-BKP-1"]

    # Reject non-SQLite text
    bad_text = client.post(
        "/api/v1/workspaces/cliente-b/restore",
        files={"file": ("fake.db", b"not a sqlite database", "application/x-sqlite3")},
    )
    assert bad_text.status_code == 422

    # Reject valid SQLite without DPO schema tables
    foreign_db = tmp_path / "foreign.db"
    conn = sqlite3.connect(str(foreign_db))
    try:
        conn.execute("CREATE TABLE unrelated (id INTEGER PRIMARY KEY)")
        conn.commit()
    finally:
        conn.close()
    bad_schema = client.post(
        "/api/v1/workspaces/cliente-b/restore",
        files={"file": ("foreign.db", foreign_db.read_bytes(), "application/x-sqlite3")},
    )
    assert bad_schema.status_code == 422

    # Reject oversized payload (> 25 MB)
    oversized = client.post(
        "/api/v1/workspaces/cliente-b/restore",
        files={"file": ("huge.db", SQLITE_MAGIC_HEADER + b"0" * MAX_BACKUP_BYTES, "application/x-sqlite3")},
    )
    assert oversized.status_code == 413
