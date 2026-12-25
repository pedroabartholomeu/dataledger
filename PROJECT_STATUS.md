# PROJECT_STATUS.md — DataLedger

## Fase actual
- **Estado:** **Release `v6.0.1` completada en `main`** (rebranding a **DataLedger** con iconos adaptables claro/oscuro, favicon, logo PDF y acceso directo `DataLedger.lnk`).
- **Versión:** `6.0.1` (`pyproject.toml`, `backend/main.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-25` — Cierre Release `v6.0.1`:
  - Iconos generados en `frontend/public/` y `assets/dataledger.ico` con `scripts/build_brand_icons.py`.
  - Rebranding completo en UI, API (`/health` → `app: "DataLedger"`), informes PDF con logotipo y lanzadores locales.
  - Acceso directo en Escritorio actualizado a `DataLedger.lnk` (`assets/dataledger.ico`).

## Tareas completadas
- [x] **Fases 1–6 (`v1.0.0`–`v6.0.0`):** cerradas y etiquetadas en `main`.
- [x] **Release `v6.0.1`:** Rebranding a **DataLedger** e integración de identidad visual claro/oscuro.

## Backlog post-`v6.0.1`
- Activación y prueba real con Ollama local (`qwen3.5:4b`) cuando se instale en el equipo.

## Próxima acción exacta
Proyecto estable en `main` (`v6.0.1`). Listo para uso diario desde el acceso directo silencioso `DataLedger` en tu Escritorio.
