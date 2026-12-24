# PROJECT_STATUS.md — DPO Ops Hub

## Fase actual
- **Fase 1 (`v1.0`) COMPLETADA:** RAT Vivo + Controles Art. 32 (ISO 27001 / ENS).
- **Bloques completados:** Bloque 1 (Backend), Bloque 2 (Frontend `/frontend`) y Bloque 3 (Seguridad npm + Modo Demo E2E + Release `v1.0`).

## Último checkpoint válido
- `2026-12-24` — Release **`v1.0.0`** verificada de punta a punta:
  - Backend: `pytest -v` (**25 passed, 1 warning**), `ruff check .` (**All checks passed!**).
  - Frontend: `npm test` (**6 passed**, `vitest 5.1.2`), `npm run typecheck` (**0 errores**), `npm run build` (**OK en 14.40s**), `npm audit` (**found 0 vulnerabilities**).
  - Modo Demo E2E: `dpo_ops_demo.db` precargado (`RAT-001`: 2, `RAT-002`: 0, `RAT-003`: 3), CORS `127.0.0.1:5173 -> 127.0.0.1:8000` OK, `/api/v1/rat/controls` (6 controles), `/api/v1/rat/activities` (3 actividades), exportaciones CSV y Markdown (`200 OK`), frontend (`200 OK`).

## Tareas completadas
- [x] **Bloque 1 (Backend):** `.venv`, alineación `v0.2.0-alpha`, DI `get_rat_repository`, tests de integración `TestClient`, exportación CSV/Markdown/JSON y Ruff limpio.
- [x] **Bloque 2 (Frontend):** Vite 6 + React 19 + TS + Tailwind v4, tokens exactos Claro/Oscuro (`#F7F6F2` / `#121316`), fuentes locales `@fontsource/*`, `tabular-nums`, `@phosphor-icons/react`, cero emojis, cero CDNs externos.
- [x] **Bloque 3 (Cierre `v1.0`):** Parche `vitest@^5.1.2` (`0 vulnerabilities`), bump de versión a `1.0.0`, seed de `dpo_ops_demo.db`, verificación E2E backend+frontend y actualización de `CHANGELOG.md`, `docs/specs/fase_1_rat.md`, `README.md` y `PROJECT_STATUS.md`.

## Tareas pendientes
- [ ] Redactar especificación `docs/specs/fase_2_shadow_data.md` antes de iniciar la **Fase 2 (`v2.0`)**.

## Archivos modificados en Bloque 3
- `frontend/package.json`, `frontend/package-lock.json`, `pyproject.toml`, `backend/main.py`, `CHANGELOG.md`, `docs/specs/fase_1_rat.md`, `README.md`, `PROJECT_STATUS.md`.
- Generado para demo local (ignorado por `.gitignore`): `dpo_ops_demo.db`.

## Errores conocidos / notas
- Aviso informativo no bloqueante de Starlette: `Using httpx with starlette.testclient is deprecated; install httpx2 instead.`

## Tests y resultados
- Backend `pytest`: **25 passed, 1 warning**.
- Backend `ruff check .`: **All checks passed!**
- Frontend `vitest run` (`5.1.2`): **6 passed**.
- Frontend `tsc --noEmit`: **0 errores**.
- Frontend `vite build`: **OK**.
- Frontend `npm audit`: **found 0 vulnerabilities**.
- Modo Demo E2E (`127.0.0.1:8000` + `127.0.0.1:5173`): **OK**.

## Próxima acción exacta
Abrir el Modo Demo en tu navegador local o iniciar el diseño de **Fase 2 (`v2.0` — Detector de Shadow Data)**.
