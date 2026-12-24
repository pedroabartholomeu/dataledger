# PROJECT_STATUS.md — DPO Ops Hub

## Fase actual
- **Rama activa:** `feat/fase-4-dsar-ops` (desde `main` / tag `v3.0.0`).
- **Fase 4 (`v4.0`):** Gestor DSAR (ARSOPOL) + Analítica Privacy Ops — **Bloque 1 (Backend TDD) completado**.

## Último checkpoint válido
- `2026-12-24` — Fase 4 Bloque 1 Backend verificado:
  - `pytest -v`: **72 passed, 1 warning** (60 Fases 1–3 + 12 nuevos de Fase 4).
  - `ruff check .`: **All checks passed!**
  - `scripts/seed_demo_data.py` validado sobre SQLite temporal (3 RAT + 3 SOC ↔ DPO + 4 DSAR: `DSAR-001` `on_track`, `DSAR-002` `on_track`, `DSAR-003` `overdue`, `DSAR-004` `met`).

## Tareas completadas
- [x] Fases 1 (`v1.0.0`), 2 (`v2.0.0`) y 3 (`v3.0.0`) cerradas y etiquetadas en `main`.
- [x] Especificación Fase 4 (`docs/specs/fase_4_dsar_ops.md`) commiteada (`858a06f`).
- [x] **Fase 4 — Bloque 1 (Backend `dsar_ops`):**
  - `models.py`, `rules.py` (calendario exacto `add_calendar_months`, Art. 12.3, `R-DSAR-01`..`R-DSAR-05` + bloqueo Art. 32 LOPDGDD), `analytics.py` (KPIs transversales 4 fases + cuellos de botella por departamento), `repository.py` (`SQLiteDSARRepository` + eventos append-only en cascada), `exporters.py` (módulo propio < 500 líneas reutilizando `sanitize_csv_cell`), `router.py` (`/api/v1/dsar/*`).
  - Router montado en `backend/main.py`.
  - `sample_data/demo_dsar.json` + actualización de `scripts/seed_demo_data.py`.
  - Tests TDD: `tests/test_dsar_rules.py` (7), `tests/test_dsar_analytics.py` (2), `tests/test_dsar_api.py` (3).

## Tareas pendientes
- [ ] Commit del Bloque 1 backend en `feat/fase-4-dsar-ops`.
- [ ] **Fase 4 — Bloque 2 (Frontend):** cuarta pestaña **`DSAR & KPIs`** (Pulso Ejecutivo 4 fases + cuellos de botella + cola ARSOPOL + drawer de eventos/borrador + modal).
- [ ] **Fase 4 — Bloque 3 (Cierre `v4.0.0`):** E2E demo completo 4 fases, `npm audit`, `CHANGELOG.md`, `README.md`, merge a `main` y tag `v4.0.0`.

## Próxima acción exacta
Hacer commit del Bloque 1 backend y ejecutar el **Bloque 2 (Frontend: pestaña `DSAR & KPIs`)**.
