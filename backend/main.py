from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config import settings
from backend.modules.dsar_ops.router import router as dsar_router
from backend.modules.incidents.router import router as incidents_router
from backend.modules.rat_grc.router import router as rat_router
from backend.modules.shadow_data.router import router as shadow_router

is_production = settings.app_env.lower() == "production"

app = FastAPI(
    title=settings.app_name,
    version="4.0.0",
    description="Oficina del DPO Técnica (Privacy Ops + GRC) local-first",
    docs_url=None if is_production else "/docs",
    redoc_url=None if is_production else "/redoc",
)

# CORS restringido estrictamente a orígenes locales de desarrollo
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(rat_router)
app.include_router(shadow_router)
app.include_router(incidents_router)
app.include_router(dsar_router)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.app_name,
        "demo_mode": settings.demo_mode,
        "telemetry_enabled": settings.telemetry_enabled,
    }
