# PROJECT_STATUS.md — DPO Ops Hub

## Fase actual
- **Rama activa:** `feat/fase-3-incidents` (desde `main` / tag `v2.0.0`).
- **Fase 3 (`v3.0`):** Triaje Técnico-Legal SOC ↔ DPO (RGPD + NIS2) — **Bloque 1 (Backend TDD) completado**.

## Último checkpoint válido
- `2026-12-24` — Fase 3 Bloque 1 Backend verificado:
  - `pytest -v`: **60 passed, 1 warning** (47 Fase 1+2 + 13 nuevos de Fase 3).
  - `ruff check .`: **All checks passed!**
  - `scripts/seed_demo_data.py` validado sobre SQLite temporal: carga 3 actividades RAT y 3 incidentes demo (`INC-001`: `very_high=5.50`, `INC-002`: `low=0.50`, `INC-003`: `low=1.30`).

## Tareas completadas
- [x] Fase 1 (`v1.0.0`) y Fase 2 (`v2.0.0`) cerradas y etiquetadas en `main`.
- [x] Especificación Fase 3 (`docs/specs/fase_3_incidents.md`) commiteada (`b1e8c86`).
- [x] **Fase 3 — Bloque 1 (Backend `incidents`):**
  - `backend/modules/incidents/models.py`, `risk.py` (`Score = DPC * EI + CB`), `rules.py` (`R-INC-01`..`R-INC-06` + cruce RAT + fallback determinista), `repository.py` (`SQLiteIncidentRepository` + decisiones append-only en cascada), `router.py` (`/api/v1/incidents/*`).
  - Exportadores CSV (BOM + anti-formula-injection) y Markdown añadidos en `backend/core/exporters.py`.
  - Router montado en `backend/main.py`.
  - `sample_data/demo_incidents.json` + actualización de `scripts/seed_demo_data.py`.
  - Tests TDD: `tests/test_incident_risk.py` (4), `tests/test_incident_rules.py` (5), `tests/test_incident_api.py` (4).

## Tareas pendientes
- [ ] Commit del Bloque 1 backend en `feat/fase-3-incidents`.
- [ ] **Fase 3 — Bloque 2 (Frontend):** pestaña **`SOC ↔ DPO`** con KPIs, tabla priorizada por reloj, drawer ENISA/AEPD + relojes `tabular-nums` + cruce RAT + borrador ejecutivo + decisiones SOC/DPO append-only.
- [ ] **Fase 3 — Bloque 3 (Cierre `v3.0.0`):** E2E demo, `npm audit`, `CHANGELOG.md`, merge a `main` y tag `v3.0.0`.

## Próxima acción exacta
Hacer commit del Bloque 1 backend y planificar el **Bloque 2 (Frontend: pestaña `SOC ↔ DPO`)**.
