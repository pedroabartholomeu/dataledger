# PROJECT_STATUS.md — DPO Ops Hub

## Fase actual
- **Rama activa:** `feat/fase-2-shadow-data` (creada desde `main` / tag `v1.0.0`).
- **Fase 2 (`v2.0`):** Detector de *Shadow Data* (CSV / Excel) — **Bloque 1 (Backend) completado**.

## Último checkpoint válido
- `2026-12-24` — Fase 2 Bloque 1 Backend verificado:
  - `pytest -v`: **47 passed, 1 warning** (25 de Fase 1 + 22 nuevos de Fase 2).
  - `ruff check .`: **All checks passed!**
  - Garantía verificada por test de **cero almacenamiento de filas crudas ni PII** en `ColumnFinding`, logs o archivo SQLite.

## Tareas completadas
- [x] **Fase 1 (`v1.0.0`):** cerrada y etiquetada en `main` (`v1.0.0`).
- [x] **Especificación Fase 2:** `docs/specs/fase_2_shadow_data.md` commiteada (`b9ce7f8`).
- [x] **Fase 2 — Bloque 1 (Backend Shadow Data):**
  - Dependencias añadidas e instaladas en `.venv`: `openpyxl>=3.1.5`, `python-multipart>=0.0.20`.
  - `backend/modules/shadow_data/models.py`, `parser.py` (límites `5 MB`, `500` filas/hoja, `150` cols, `5` hojas `.xlsx`, firma mágica, anti-ZIP-bomb `<= 20 MB`, sin bytes NUL), `detector.py` (PII ES + Art. 9 + credenciales + menores + cuasi-identificadores sin guardar valores), `rules.py` (`R-SHD-01`..`R-SHD-06`), `repository.py` (`SQLiteShadowDataRepository`), `router.py` (`/api/v1/shadow-data/*`).
  - Exportadores CSV (BOM + anti-formula-injection) y Markdown añadidos en `backend/core/exporters.py`.
  - Router montado en `backend/main.py`.
  - 3 datasets ficticios creados en `sample_data/shadow_data/`.
  - Suites TDD: `tests/test_shadow_parser.py` (7), `tests/test_shadow_detector.py` (3), `tests/test_shadow_rules.py` (7), `tests/test_shadow_api.py` (5).

## Tareas pendientes
- [ ] **Fase 2 — Bloque 2 (Frontend):** añadir navegación `RAT Vivo` / `Shadow Data`, formulario de subida local `.csv`/`.xlsx`, historial de escaneos, panel de hallazgos `R-SHD-*` con disposición DPO y acción **"Crear borrador en RAT"**.
- [ ] **Fase 2 — Bloque 3 (Cierre `v2.0`):** prueba E2E con los 3 CSV de `sample_data/shadow_data/`, `vitest`, `npm audit`, `CHANGELOG.md` y merge/tag `v2.0.0`.

## Próxima acción exacta
Planificar e implementar el **Bloque 2 (Frontend: pestaña `Shadow Data`)** sobre `feat/fase-2-shadow-data`.
