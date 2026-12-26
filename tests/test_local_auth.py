import sqlite3
import time
from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.config import settings
from backend.core.local_auth import (
    AUTH_DB_FILENAME,
    clear_auth_manager_cache,
    get_local_auth_manager,
)
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app


def _make_client(tmp_path: Path, monkeypatch) -> tuple[TestClient, WorkspaceManager]:
    monkeypatch.setattr(settings, "auth_enabled", True)
    clear_auth_manager_cache()
    manager = WorkspaceManager(base_dir=tmp_path / "ws")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app), manager


def test_local_auth_password_setup_unlock_lock_and_hashing(tmp_path: Path, monkeypatch):
    client, manager = _make_client(tmp_path, monkeypatch)
    try:
        # Sin configurar: status accesible, API protegida -> 401
        st = client.get("/api/v1/auth/status")
        assert st.status_code == 200
        assert st.json()["configured"] is False
        assert st.json()["unlocked"] is False
        assert client.get("/api/v1/rat/activities").status_code == 401

        # Contraseña demasiado corta -> 422
        assert (
            client.post("/api/v1/auth/setup", json={"mode": "password", "password": "123"}).status_code
            == 422
        )

        # Configurar contraseña maestra
        secret = "ClaveMaestra!2026"
        setup = client.post(
            "/api/v1/auth/setup",
            json={"mode": "password", "password": secret, "session_timeout_minutes": 30},
        )
        assert setup.status_code == 201
        token = setup.json()["token"]
        assert token

        # Verificar que en SQLite NO está la contraseña en claro
        db_path = manager.base_dir / AUTH_DB_FILENAME
        with sqlite3.connect(str(db_path)) as conn:
            row = conn.execute("SELECT password_hash, salt_hex, iterations FROM local_auth_config").fetchone()
        assert row is not None
        assert secret not in row[0]
        assert len(row[0]) == 64  # SHA-256 hex
        assert row[2] >= 100_000

        # Acceso autorizado con cookie y con Bearer header
        assert client.get("/api/v1/rat/activities").status_code == 200
        assert (
            client.get("/api/v1/rat/activities", headers={"Authorization": f"Bearer {token}"}).status_code
            == 200
        )

        # Bloqueo manual revoca sesión
        assert client.post("/api/v1/auth/lock").status_code == 200
        assert (
            client.get("/api/v1/rat/activities", headers={"Authorization": f"Bearer {token}"}).status_code
            == 401
        )

        # Re-desbloqueo erróneo -> 401; correcto -> 200
        assert client.post("/api/v1/auth/unlock", json={"secret": "incorrecta"}).status_code == 401
        ok = client.post("/api/v1/auth/unlock", json={"secret": secret})
        assert ok.status_code == 200
        assert client.get("/api/v1/rat/activities").status_code == 200
    finally:
        app.dependency_overrides.clear()
        clear_auth_manager_cache()


def test_local_auth_generated_key_and_inactivity_expiry(tmp_path: Path, monkeypatch):
    client, manager = _make_client(tmp_path, monkeypatch)
    try:
        setup = client.post("/api/v1/auth/setup", json={"mode": "generated_key"})
        assert setup.status_code == 201
        gen_key = setup.json()["generated_key"]
        assert gen_key.startswith("DL-")
        token = setup.json()["token"]

        auth = get_local_auth_manager(manager)
        # Simular inactividad > timeout_minutes
        auth._sessions[token] = time.monotonic() - (auth.get_timeout_minutes() * 60 + 5)
        assert auth.validate_session(token) is False

        # Re-desbloquear usando la llave generada
        re_unlock = client.post("/api/v1/auth/unlock", json={"secret": gen_key})
        assert re_unlock.status_code == 200
        assert client.get("/api/v1/rat/activities").status_code == 200
    finally:
        app.dependency_overrides.clear()
        clear_auth_manager_cache()
