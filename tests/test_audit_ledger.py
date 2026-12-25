import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.audit_ledger import (
    GENESIS_HASH,
    SQLiteAuditLedgerRepository,
    compute_event_hash,
)
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app


def _make_client(tmp_path: Path) -> tuple[TestClient, WorkspaceManager]:
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app), manager


def test_ledger_chain_and_tamper_detection(tmp_path: Path) -> None:
    db_path = tmp_path / "ledger.db"
    repo = SQLiteAuditLedgerRepository(f"sqlite:///{db_path.as_posix()}")

    assert repo.verify_chain().status == "empty"

    ev1 = repo.append_event(
        module="rat",
        action="rat.saved",
        entity_id="RAT-001",
        actor="dpo",
        payload_summary={"findings_count": 2},
    )
    ev2 = repo.append_event(
        module="capa",
        action="capa.created",
        entity_id="CAPA-001",
        actor="Legal",
        payload_summary={"severity": "critical"},
    )
    ev3 = repo.append_event(
        module="dossier",
        action="dossier.exported",
        entity_id="DataLedger_Dossier_demo.zip",
        actor="dpo",
        payload_summary={"files": 9},
    )

    assert ev1.prev_hash == GENESIS_HASH
    assert ev2.prev_hash == ev1.event_hash
    assert ev3.prev_hash == ev2.event_hash
    assert ev1.event_hash == compute_event_hash(
        seq_id=ev1.seq_id,
        occurred_at_utc=ev1.occurred_at_utc,
        module=ev1.module,
        action=ev1.action,
        entity_id=ev1.entity_id,
        payload_summary_json=ev1.payload_summary_json,
        prev_hash=ev1.prev_hash,
    )

    ok = repo.verify_chain()
    assert ok.status == "valid"
    assert ok.total_events == 3
    assert ok.head_hash == ev3.event_hash

    # Manipular directamente la fila 2 en SQLite y confirmar deteccion exacta
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            "UPDATE audit_ledger_events SET action = ? WHERE seq_id = ?",
            ("capa.forged", ev2.seq_id),
        )
        conn.commit()
    finally:
        conn.close()

    tampered = repo.verify_chain()
    assert tampered.status == "tampered"
    assert tampered.first_broken_seq_id == ev2.seq_id
    assert tampered.broken_reason == "event_hash_mismatch"


def test_ledger_api_instrumentation_isolation_and_exports(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)
    try:
        # Crear workspace aislado
        resp = client.post("/api/v1/workspaces", json={"name": "cliente-a", "template": "empty"})
        assert resp.status_code == 201
        resp = client.post("/api/v1/workspaces/cliente-a/activate")
        assert resp.status_code == 200

        # Crear una accion CAPA que sella automaticamente un evento
        c_resp = client.post(
            "/api/v1/capa/actions",
            json={
                "title": "Revisar politicas de acceso",
                "source_module": "manual",
                "source_entity_id": "POL-1",
                "severity": "high",
                "owner_role": "CISO",
            },
        )
        assert c_resp.status_code == 201

        ev_resp = client.get("/api/v1/ledger/events")
        assert ev_resp.status_code == 200
        body = ev_resp.json()["data"]
        assert body["status"] == "valid"
        assert body["total"] >= 2
        actions = [e["action"] for e in body["events"]]
        assert "workspace.created" in actions
        assert "capa.created" in actions

        ver_resp = client.get("/api/v1/ledger/verify")
        assert ver_resp.status_code == 200
        assert ver_resp.json()["data"]["status"] == "valid"

        json_exp = client.get("/api/v1/ledger/export?format=json")
        assert json_exp.status_code == 200
        assert "application/json" in json_exp.headers["content-type"]

        pdf_exp = client.get("/api/v1/ledger/export?format=pdf")
        assert pdf_exp.status_code == 200
        assert "application/pdf" in pdf_exp.headers["content-type"]
        assert pdf_exp.content.startswith(b"%PDF-")

        # Aislamiento: crear workspace b y comprobar que no contiene eventos de cliente-a
        resp_b = client.post("/api/v1/workspaces", json={"name": "cliente-b", "template": "empty"})
        assert resp_b.status_code == 201
        client.post("/api/v1/workspaces/cliente-b/activate")
        ev_b = client.get("/api/v1/ledger/events").json()["data"]
        entity_ids_b = [e["entity_id"] for e in ev_b["events"]]
        assert "CAPA-001" not in entity_ids_b
    finally:
        app.dependency_overrides.clear()
