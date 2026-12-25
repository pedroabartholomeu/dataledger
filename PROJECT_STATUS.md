# PROJECT_STATUS.md — DataLedger

## Fase actual
- **Estado:** **Release `v6.1.0` completada en `main`** (Sidebar colapsable 5 secciones + TopBar `52 px` + vistas desacopladas + `Mapa de Flujos` independiente + drawer `RAT Vivo` `780 px` + plantillas de onboarding `spain_sme_baseline`).
- **Versión:** `6.1.0` (`pyproject.toml`, `backend/main.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-25` — Cierre Release `v6.1.0`:
  - Plantillas de onboarding (`backend/core/workspace_templates.py`): `template: "empty" | "spain_sme_baseline"` (6 RAT España + 2 Proveedores Art. 28) en `POST /api/v1/workspaces`.
  - Navegación rediseñada (`AppShell`, `SidebarNav`, `TopBar`, `navigation.ts`), `ExecutivePulseView`, `DsarPanel` desacoplado, `AuditEvidencesView` y `HeaderBar.tsx` eliminado.
  - Backend: `pytest -q` → **125 passed, 1 warning**, `ruff check .` → **All checks passed!**.
  - Frontend: `npm test` → **8 archivos, 47 passed**, `npm run typecheck` → **0 errores**, `npm run build` → **OK**, `npm audit` → **found 0 vulnerabilities**.
  - Revisión visual `1280×800` sobre `http://127.0.0.1:8000`: 0 errores consola/red, 0 scroll horizontal, Sidebar `224 px / ~64 px`, TopBar `52 px`, claro/oscuro OK, drawer `RAT-001` `780 px`, `Mapa de Flujos` ancho completo, `DSAR` limpio, `Centro de Evidencias` y `WorkspaceSwitcher` con selector de plantilla visible sin recorte (`x=872..1192`).

## Tareas completadas
- [x] **Fases 1–6 (`v1.0.0`–`v6.0.1`):** cerradas y etiquetadas en `main`.
- [x] **Release `v6.1.0`:** Sidebar colapsable, refactor de vistas y plantillas de onboarding de workspaces.

## Backlog post-`v6.1.0`
- Release `v6.2.0`: Libro Mayor SHA-256 encadenado y Dossier de Inspección AEPD en `Centro de Evidencias`.
- Activación y prueba real con Ollama local (`qwen3.5:4b`) cuando se instale en el equipo.

## Próxima acción exacta
Proyecto estable en `main` (`v6.1.0`). Listo para uso diario desde el acceso directo silencioso `DataLedger` en tu Escritorio.
