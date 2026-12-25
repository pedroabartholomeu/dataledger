# PROJECT_STATUS.md — DataLedger

## Fase actual
- **Estado:** **Release `v7.0.0` completada en `main`** (Capa Estratégica de Dirección: Privacy Gate Art. 25, Estimador CEPD 04/2022 y Matriz de Cobertura Multinormativa).
- **Versión:** `7.0.0` (`pyproject.toml`, `backend/main.py`, `backend/core/dossier_exporter.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-25` — Cierre Release `v7.0.0`:
  - `backend/modules/privacy_gate/`: `R-PG-01..07`, tabla `privacy_gate_assessments`, provisión idempotente (`RAT-PG-*`, `VND-PG-*`, `Retention`, `CAPA-*`), PDF y sellado SHA-256.
  - `backend/modules/fine_estimator/`: `R-FINE-01..05` (5 pasos CEPD 04/2022, 7 tramos, techos Art. 83.4/83.5), tabla `fine_estimations`, prefill desde `INC-*`/`RAT-*`, PDF y sellado SHA-256.
  - `backend/modules/crosswalk/`: 16 controles vivos (`CW-01..16`), `framework_scores` en `Pulso Ejecutivo`, CSV/PDF y `08_Matriz_Multinormativa/` en el Dossier AEPD `.zip`.
  - Frontend: `PrivacyGatePanel`, `FineEstimatorPanel`, `CrosswalkPanel`, botón `Privacy Gate` en `TopBar` (`52px`, 1 fila) y franja de 5 marcos en `ExecutivePulseView`.
  - Demo precargada: `PG-001` y `FINE-001`.

## Tests y resultados (`v7.0.0`)
- Backend: `pytest` **147 passed, 1 warning**; `ruff check .` **All checks passed!**.
- Frontend: `vitest` **13 test files, 62 passed**; `typecheck` **0 errores**; `build` **OK** (`dist/assets/index-8hc0Bt0i.js`); `npm audit` **0 vulnerabilities**.
- QA visual `1280×800` sobre `http://127.0.0.1:8000`: 0 errores de consola, 0 respuestas HTTP 4xx/5xx (50 peticiones), `TopBar` `52px` sin overflow, modo claro y oscuro verificados.

## Tareas completadas
- [x] **Fases 1–6 (`v1.0.0`–`v6.5.0`):** cerradas y etiquetadas en `main`.
- [x] **Release `v7.0.0`:** Privacy Gate Art. 25, Simulador CEPD 04/2022 y Matriz Multinormativa.

## Backlog / mejoras opcionales detectadas
- Ajuste menor de contraste en iconos de sol/apagado del `TopBar` en modo oscuro (reportado en QA visual, fuera del alcance de `v7.0.0`).
- Activación y prueba real con Ollama local (`qwen3.5:4b`) cuando se instale en el equipo.

## Próxima acción exacta
Proyecto estable en `main` (`v7.0.0`). Listo para uso diario desde el acceso directo silencioso `DataLedger` en tu Escritorio.
