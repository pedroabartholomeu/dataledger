# PROJECT_STATUS.md — DPO Ops Hub

## Fase actual
- **Estado:** **Release `v4.0.0` completada en `main`** (4 fases MVP cerradas, verificadas y etiquetadas).
- **Versión:** `4.0.0` (`pyproject.toml`, `backend/main.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-24` — Cierre Release `v4.0.0` (Fase 4 — DSAR ARSOPOL + Analítica Privacy Ops):
  - Backend: `pytest -q` → **72 passed, 1 warning**, `ruff check .` → **All checks passed!**
  - E2E 4 fases sobre SQLite temporal: `E2E_V4_OK` (`RAT=3`, `Shadow=1`, `Incidents=3`, `DSAR=4`, `overdue=1`, `Marketing` cuello de botella, exportaciones `CSV`/`MD`/`JSON` y borrador determinista OK).
  - Frontend: `npm test` → **4 archivos, 20 passed**, `npm run typecheck` → **0 errores**, `npm run build` → **OK**, `npm audit` → **found 0 vulnerabilities**.

## Tareas completadas
- [x] **Fase 1 (`v1.0.0`):** RAT Vivo + Mapeo de Controles Art. 32 (ISO 27001 / ENS).
- [x] **Fase 2 (`v2.0.0`):** Detector de *Shadow Data* (CSV / Excel frente al RAT).
- [x] **Fase 3 (`v3.0.0`):** Triaje Técnico-Legal SOC ↔ DPO (RGPD 72h + NIS2 24h + matriz ENISA/AEPD).
- [x] **Fase 4 (`v4.0.0`):** Gestor DSAR (ARSOPOL) + Analítica Privacy Ops (KPIs transversales de 4 fases y cuellos de botella por departamento).
  - Bloque 1 Backend TDD (`a39bf62`).
  - Bloque 2 Frontend `DSAR & KPIs` (`45015db`).
  - Bloque 3 Cierre release `v4.0.0`, merge a `main` y tag `v4.0.0`.

## Tareas pendientes
- Ninguna dentro del alcance del MVP de 4 fases.

## Próxima acción exacta
Proyecto en estado estable `v4.0.0` en `main`. Listo para evolución post-`v4.0` (ej. pruebas visuales en navegador, integración opcional con Ollama local o empaquetado de despliegue local).
