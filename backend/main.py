import os
import signal
import threading
from pathlib import Path
from typing import Annotated

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.core.auth_router import router as auth_router
from backend.core.config import settings
from backend.core.dossier_router import router as dossier_router
from backend.core.ledger_router import router as ledger_router
from backend.core.local_auth import extract_session_token, get_local_auth_manager
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.core.workspaces_router import router as workspaces_router
from backend.modules.annual_report.router import router as annual_report_router
from backend.modules.capa.router import router as capa_router
from backend.modules.crosswalk.router import router as crosswalk_router
from backend.modules.docgen.router import router as docgen_router
from backend.modules.dpo_opinions.router import router as dpo_opinions_router
from backend.modules.dsar_ops.router import router as dsar_router
from backend.modules.evidence_vault.router import router as evidence_vault_router
from backend.modules.fine_estimator.router import router as fine_estimator_router
from backend.modules.incidents.response_router import router as incidents_response_router
from backend.modules.incidents.router import router as incidents_router
from backend.modules.lineage.router import router as lineage_router
from backend.modules.privacy_gate.router import router as privacy_gate_router
from backend.modules.productivity.router import router as productivity_router
from backend.modules.rat_grc.risk_router import router as rat_risk_router
from backend.modules.rat_grc.router import router as rat_router
from backend.modules.retention.router import router as retention_router
from backend.modules.shadow_data.router import router as shadow_router
from backend.modules.training.router import router as training_router
from backend.modules.vendors.router import router as vendors_router

FRONTEND_DIST_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"
PID_FILE = Path(__file__).resolve().parent.parent / ".dpo_hub.pid"
LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost", "testclient"}
RESERVED_PREFIXES = {"api", "docs", "redoc", "openapi.json", "health"}

is_production = settings.app_env.lower() == "production"

app = FastAPI(
    title=settings.app_name,
    version="8.0.0",
    description="DataLedger — Local-First Privacy & GRC Suite",
    docs_url=None if is_production else "/docs",
    redoc_url=None if is_production else "/redoc",
)

# CORS restringido estrictamente a orígenes locales de desarrollo y app única
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(workspaces_router)
app.include_router(rat_router)
app.include_router(rat_risk_router)
app.include_router(shadow_router)
app.include_router(incidents_router)
app.include_router(incidents_response_router)
app.include_router(dsar_router)
app.include_router(vendors_router)
app.include_router(lineage_router)
app.include_router(capa_router)
app.include_router(ledger_router)
app.include_router(dossier_router)
app.include_router(retention_router)
app.include_router(docgen_router)
app.include_router(training_router)
app.include_router(privacy_gate_router)
app.include_router(fine_estimator_router)
app.include_router(crosswalk_router)
app.include_router(productivity_router)
app.include_router(dpo_opinions_router)
app.include_router(evidence_vault_router)
app.include_router(annual_report_router)


def trigger_process_shutdown() -> None:
    """Elimina el archivo PID y envía SIGTERM diferido al proceso local."""
    if PID_FILE.exists():
        try:
            PID_FILE.unlink()
        except OSError:
            pass
    timer = threading.Timer(0.25, lambda: os.kill(os.getpid(), signal.SIGTERM))
    timer.daemon = True
    timer.start()


@app.middleware("http")
async def require_local_auth_middleware(request: Request, call_next):
    path = request.url.path
    if (
        settings.auth_enabled
        and request.method != "OPTIONS"
        and path.startswith("/api/v1/")
        and not path.startswith("/api/v1/auth/")
    ):
        override = request.app.dependency_overrides.get(get_workspace_manager)
        ws_manager = override() if callable(override) else get_workspace_manager()
        auth_manager = get_local_auth_manager(ws_manager)
        token = extract_session_token(request)
        if not auth_manager.validate_session(token):
            return JSONResponse(
                status_code=401,
                content={"detail": "Sesión bloqueada o expirada. Desbloquea DataLedger para continuar."},
            )
    return await call_next(request)


@app.post("/api/v1/system/shutdown")
def shutdown_server(request: Request, background_tasks: BackgroundTasks):
    client_host = request.client.host if request.client else ""
    if client_host not in LOOPBACK_HOSTS:
        raise HTTPException(status_code=403, detail="Solo permitido desde loopback local")
    background_tasks.add_task(trigger_process_shutdown)
    return {"status": "shutting_down"}


@app.get("/health")
def health_check(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
):
    active_workspace = manager.get_active_workspace()
    return {
        "status": "ok",
        "app": settings.app_name,
        "active_workspace": active_workspace,
        "demo_mode": active_workspace == "demo",
        "telemetry_enabled": settings.telemetry_enabled,
    }


def mount_spa(target_app: FastAPI, dist_dir: Path | None = None) -> bool:
    """Sirve el build estático de Vite con fallback SPA sin interceptar rutas API/sistema."""
    resolved_dist = (dist_dir or FRONTEND_DIST_DIR).resolve()
    index_file = resolved_dist / "index.html"
    if not index_file.is_file():
        return False

    assets_dir = resolved_dist / "assets"
    if assets_dir.is_dir():
        target_app.mount("/assets", StaticFiles(directory=assets_dir), name="spa-assets")

    @target_app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        first_segment = full_path.strip("/").split("/", 1)[0]
        if first_segment in RESERVED_PREFIXES:
            raise HTTPException(status_code=404, detail="Recurso no encontrado")
        if ".." in full_path or "\\" in full_path:
            raise HTTPException(status_code=404, detail="Recurso no encontrado")

        if full_path:
            candidate = (resolved_dist / full_path).resolve()
            if candidate.is_relative_to(resolved_dist) and candidate.is_file():
                return FileResponse(candidate)

        return FileResponse(index_file)

    return True


mount_spa(app)
