# PROJECT_STATUS.md — DPO Ops Hub

## Fase actual
- **Rama activa:** `feat/v4.1-workspaces-launcher` (desde `main` / tag `v4.0.1` en `0a4263b`).
- **Release `v4.1.0` (en progreso):** Bloques 0 y 1 completados; pendiente Bloque 2 (Workspaces + Backup/Restore + UI) y Bloque 3 (Ollama + cierre `v4.1.0`).

## Último checkpoint válido
- `2026-12-24` — `v4.1.0` Bloques 0 y 1 verificados:
  - Git: tag `v4.0.1` en `0a4263b`, ramas locales `feat/fase-2-shadow-data`, `feat/fase-3-incidents`, `feat/fase-4-dsar-ops` eliminadas, rama `feat/v4.1-workspaces-launcher` creada.
  - Backend: `pytest -q` → **76 passed, 1 warning** (+3 `tests/test_spa_serving.py`), `ruff check .` → **All checks passed!**.
  - Frontend: `npm test` → **4 archivos, 21 passed** (+1 `resolveApiBaseUrl`), `npm run typecheck` → **0 errores**, `npm run build` → **OK** (API relativa `""` en producción).
  - SPA real: `SPA_REAL_APP_OK` (`/` devuelve `index.html`, `/api/v1/no-existe` devuelve `404` JSON, sin `http://127.0.0.1:8000/api/v1` en el bundle).
  - Lanzador: `start_dpo_hub.ps1` validado por parser PowerShell (`PS1_PARSE_OK: 0 errors`), espera con `Ctrl+C` y detiene `uvicorn` en `finally`.

## Tareas completadas
- [x] **Fases 1–4 (`v1.0.0`–`v4.0.1`):** cerradas y etiquetadas en `main`.
- [x] **`v4.1.0` — Bloque 0 (Higiene Git):** tag `v4.0.1`, limpieza de 3 ramas mergeadas y creación de `feat/v4.1-workspaces-launcher`.
- [x] **`v4.1.0` — Bloque 1 (Modo app única):** `mount_spa` en `backend/main.py`, `resolveApiBaseUrl` en `frontend/src/api/ratClient.ts`, `start_dpo_hub.ps1` y tests `tests/test_spa_serving.py`.

## Tareas pendientes
- [ ] Commit del Bloque 1 en `feat/v4.1-workspaces-launcher`.
- [ ] **`v4.1.0` — Bloque 2:** Workspaces aislados (`data/workspaces/`), backup/restore SQLite y selector compacto en `HeaderBar.tsx`.
- [ ] **`v4.1.0` — Bloque 3:** Verificación Ollama local, bump a `4.1.0`, docs, revisión visual en `:8000`, merge a `main` y tag `v4.1.0`.

## Próxima acción exacta
Commitear el Bloque 1 en `feat/v4.1-workspaces-launcher` y ejecutar el **Bloque 2 (Workspaces + Backup/Restore + UI)**.
