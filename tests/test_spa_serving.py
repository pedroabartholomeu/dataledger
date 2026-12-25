from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.main import mount_spa


def _make_dist(tmp_path: Path) -> Path:
    dist = tmp_path / "dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (dist / "index.html").write_text(
        "<!doctype html><html><head><title>DataLedger</title></head><body>SPA</body></html>",
        encoding="utf-8",
    )
    (dist / "favicon.ico").write_bytes(b"\x00\x00\x01\x00")
    (dist / "dataledger-icon-light.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (dist / "dataledger-icon-dark.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (assets / "app.js").write_text("console.log('ok');", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("NO_LEER", encoding="utf-8")
    return dist


def _make_app(dist: Path) -> tuple[FastAPI, bool]:
    app = FastAPI()

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/v1/ping")
    def ping():
        return {"pong": True}

    mounted = mount_spa(app, dist_dir=dist)
    return app, mounted


def test_mount_spa_serves_index_assets_and_spa_fallback(tmp_path: Path):
    dist = _make_dist(tmp_path)
    app, mounted = _make_app(dist)
    assert mounted is True

    with TestClient(app) as client:
        root = client.get("/")
        assert root.status_code == 200
        assert "DataLedger" in root.text

        icon = client.get("/favicon.ico")
        assert icon.status_code == 200
        assert client.get("/dataledger-icon-light.png").status_code == 200
        assert client.get("/dataledger-icon-dark.png").status_code == 200

        asset = client.get("/assets/app.js")
        assert asset.status_code == 200
        assert "console.log('ok')" in asset.text

        spa_route = client.get("/dsar/detalle")
        assert spa_route.status_code == 200
        assert "DataLedger" in spa_route.text


def test_mount_spa_does_not_intercept_api_health_or_traversal(tmp_path: Path):
    dist = _make_dist(tmp_path)
    app, mounted = _make_app(dist)
    assert mounted is True

    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert client.get("/api/v1/ping").json() == {"pong": True}

        missing_api = client.get("/api/v1/ruta-inexistente")
        assert missing_api.status_code == 404
        assert "application/json" in missing_api.headers["content-type"]

        traversal = client.get("/..%2Fsecret.txt")
        assert traversal.status_code == 404
        assert "NO_LEER" not in traversal.text


def test_mount_spa_returns_false_when_dist_missing(tmp_path: Path):
    app, mounted = _make_app(tmp_path / "no-existe")
    assert mounted is False

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200


def test_shutdown_endpoint_allows_loopback_and_blocks_remote(monkeypatch):
    import backend.main as main_mod

    called = {"count": 0}

    def _fake_shutdown():
        called["count"] += 1

    monkeypatch.setattr(main_mod, "trigger_process_shutdown", _fake_shutdown)
    with TestClient(main_mod.app) as client:
        resp = client.post("/api/v1/system/shutdown")
        assert resp.status_code == 200
        assert resp.json()["status"] == "shutting_down"
        assert called["count"] == 1

    with TestClient(main_mod.app, client=("203.0.113.10", 50000)) as remote_client:
        denied = remote_client.post("/api/v1/system/shutdown")
        assert denied.status_code == 403
        assert called["count"] == 1
