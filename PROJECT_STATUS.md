# PROJECT_STATUS.md — DPO Ops Hub

## Fase actual
- **Release `v3.0.0` COMPLETADA** en `main` (tag `v3.0.0`):
  - **Fase 1 (`v1.0.0`):** RAT Vivo + Controles Art. 32 (ISO 27001 / ENS).
  - **Fase 2 (`v2.0.0`):** Detector de *Shadow Data* (CSV / Excel frente al RAT).
  - **Fase 3 (`v3.0.0`):** Triaje Técnico-Legal SOC ↔ DPO (RGPD 72h + NIS2 24h + matriz ENISA/AEPD).

## Último checkpoint válido
- `2026-12-24` — Release **`v3.0.0`** verificada:
  - Backend: `pytest -q` (**60 passed, 1 warning**), `ruff check .` (**All checks passed!**).
  - Frontend: `npm test` (**15 passed**, `vitest 5.1.2`), `npm run typecheck` (**0 errores**), `npm run build` (**OK**), `npm audit` (**found 0 vulnerabilities**), **0 CDNs externos**.
  - E2E 3 tickets demo (`sample_data/demo_incidents.json`): `INC-001` (`very_high`, `5.50`, cruce `RAT-001` OK), `INC-002` (`low`, `0.50`, `RGPD-ART33-5` activo), `INC-003` (`pending_awareness` preservado), borrador determinista y exportaciones `CSV`/`Markdown` (`200 OK`).

## Tareas completadas
- [x] Fase 1 (`v1.0.0`) cerrada y etiquetada en `main`.
- [x] Fase 2 (`v2.0.0`) cerrada y etiquetada en `main`.
- [x] Fase 3 (`v3.0.0`) completa: spec, backend determinista TDD, `demo_incidents.json`, pestaña Frontend `SOC ↔ DPO`, regresión completa, `CHANGELOG.md`, merge a `main` y tag `v3.0.0`.

## Tareas pendientes
- [ ] Redactar especificación `docs/specs/fase_4_dsar_ops.md` para iniciar la **Fase 4 (`v4.0` — Gestor DSAR ARSOPOL + Analítica Privacy Ops / KPIs)**.

## Notas conocidas
- Aviso informativo no bloqueante de Starlette: `Using httpx with starlette.testclient is deprecated; install httpx2 instead.`

## Próxima acción exacta
Crear rama `feat/fase-4-dsar-ops` desde `v3.0.0` y redactar `docs/specs/fase_4_dsar_ops.md`.
