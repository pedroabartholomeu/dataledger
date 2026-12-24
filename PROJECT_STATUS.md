# PROJECT_STATUS.md — DPO Ops Hub

## Fase actual
- **Estado:** **Release `v4.1.0` completada en `main`** (MVP 4 fases + modo app única 1 clic + Workspaces aislados + backup/restore SQLite).
- **Versión:** `4.1.0` (`pyproject.toml`, `backend/main.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-24` — Cierre Release `v4.1.0`:
  - Higiene previa: tag `v4.0.1` en `0a4263b` y limpieza de 3 ramas locales mergeadas.
  - Backend: `pytest -q` → **80 passed, 1 warning**, `ruff check .` → **All checks passed!**.
  - Frontend: `npm test` → **5 archivos, 25 passed**, `npm run typecheck` → **0 errores**, `npm run build` → **OK**, `npm audit` → **found 0 vulnerabilities**.
  - Ollama local: `scripts/setup_local_ai.py` comprobado (`127.0.0.1:11434` no activo en esta máquina); fallback determinista y ruta loopback verificados con test mockeado.
  - Revisión visual `1280×800` sobre `http://127.0.0.1:8000` (same-origin): **PASS** (`header` `1280×69` px en 1 sola fila, 0 errores consola/red, popover `WorkspaceSwitcher`, etiquetas ES y `nowrap` en SOC, borrador DSAR en español).

## Tareas completadas
- [x] **Fases 1–4 (`v1.0.0`–`v4.0.1`):** cerradas y etiquetadas en `main`.
- [x] **`v4.1.0` — Bloque 1:** `mount_spa` en `backend/main.py`, API relativa en producción y `start_dpo_hub.ps1` (`f8f393e`).
- [x] **`v4.1.0` — Bloque 2:** `WorkspaceManager`, API `/api/v1/workspaces`, `WorkspaceSwitcher.tsx` y tests TDD (`a2339c8`).
- [x] **`v4.1.0` — Bloque 3:** Verificación Ollama (`setup_local_ai.py`), bump `4.1.0`, docs y preparación de merge/tag `v4.1.0`.

## Tareas pendientes
- Ninguna dentro del alcance de `v4.1.0`.

## Próxima acción exacta
Proyecto estable en `main` (`v4.1.0`). Opcional: arrancar `.\start_dpo_hub.ps1` para uso diario o activar Ollama local (`OLLAMA_ENABLED=true` en `.env`) cuando se instale en el equipo.
