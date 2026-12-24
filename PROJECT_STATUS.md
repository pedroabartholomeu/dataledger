# PROJECT_STATUS.md — DPO Ops Hub

## Fase actual
- **Estado:** **Release `v5.1.0` completada en `main`** (5 pilares Privacy Ops + Cribado EIPD Art. 35 RGPD + Workspaces aislados + modo app única silencioso).
- **Versión:** `5.1.0` (`pyproject.toml`, `backend/main.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-25` — Cierre Release `v5.1.0`:
  - Backend: `pytest -q` → **100 passed, 1 warning**, `ruff check .` → **All checks passed!**.
  - Frontend: `npm test` → **6 archivos, 32 passed**, `npm run typecheck` → **0 errores**, `npm run build` → **OK**, `npm audit` → **found 0 vulnerabilities**.
  - Seed idempotente en `data/workspaces/demo.db`: `RAT-001` (`dpia_required`), `RAT-002` (`dpia_not_required`), `RAT-003` (sin cribado).
  - Revisión visual `1280×800` sobre `http://127.0.0.1:8000`: verificada en verde (`header` `57 px` intacto, columna `EIPD`, drawer EIPD y Pulso Ejecutivo).

## Tareas completadas
- [x] **Fases 1–5 (`v1.0.0`–`v5.0.0`):** cerradas y etiquetadas en `main`.
- [x] **Release `v5.1.0`:** Cribado determinista EIPD / DPIA (Art. 35 RGPD, CEPD WP248 y lista AEPD) integrado en `rat_grc`, `RAT Vivo` y Pulso Ejecutivo.

## Backlog post-`v5.1.0`
- Exportación ejecutiva a PDF (RAT oficial + EIPD, ficha de incidente SOC ↔ DPO, expediente DSAR y resumen Privacy Ops 5 pilares).
- Activación y prueba real con Ollama local (`qwen3.5:4b`) cuando se instale en el equipo.

## Próxima acción exacta
Proyecto estable en `main` (`v5.1.0`). Listo para uso diario desde el acceso directo silencioso `DPO Ops Hub` o para abordar exportación ejecutiva a PDF.
