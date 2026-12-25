# PROJECT_STATUS.md — DPO Ops Hub

## Fase actual
- **Estado:** **Release `v6.0.0` completada en `main`** (5 pilares Privacy Ops + EIPD Art. 35 + Exportación PDF + TIA *Schrems II* + EU AI Act / FRIA Art. 27 + Mapa Visual de Flujo de Datos SVG + Workspaces aislados + modo app única silencioso).
- **Versión:** `6.0.0` (`pyproject.toml`, `backend/main.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-25` — Cierre Release `v6.0.0`:
  - Módulo `backend/modules/lineage/` (`LINEAGE_RULES_VERSION = "1.0.0"`) y endpoint `GET /api/v1/lineage/graph` en 4 columnas deterministas (`RAT → VND → SUB → COUNTRY`), aislado por `WorkspaceManager`.
  - Frontend React + SVG puro (`DataLineageMap.tsx`, `lineageGraph.ts`) con selector `Tabla | Mapa de Flujos` en `RAT Vivo`, filtros rápidos, *blast radius* interactivo y exportación **`Descargar SVG`**.
  - Backend: `pytest -q` → **122 passed, 1 warning**, `ruff check .` → **All checks passed!**.
  - Frontend: `npm test` → **7 archivos, 42 passed**, `npm run typecheck` → **0 errores**, `npm run build` → **OK**, `npm audit` → **found 0 vulnerabilities**.
  - Revisión visual `1280×800` sobre `http://127.0.0.1:8000`: 0 errores consola/red, header en 1 fila (`57 px`), 4 columnas SVG (`12 nodos · 4 flujos int. · 8 en alerta`), clic en `VND-003` resaltando `RAT-003 → VND-003 → AdTracker Metrics Inc. → US` con 6 alertas, filtro `Transferencias fuera del EEE` y retorno a `Tabla`.

## Tareas completadas
- [x] **Fases 1–5 + EIPD + PDF + TIA + EU AI Act (`v1.0.0`–`v5.4.0`):** cerradas y etiquetadas en `main`.
- [x] **Release `v6.0.0`:** Mapa Visual de Flujo de Datos (*Data Lineage / Data Map*) en React + SVG puro dentro de `RAT Vivo`.

## Backlog post-`v6.0.0`
- Activación y prueba real con Ollama local (`qwen3.5:4b`) cuando se instale en el equipo.

## Próxima acción exacta
Proyecto estable en `main` (`v6.0.0`). Listo para uso diario desde el acceso directo silencioso `DPO Ops Hub` en tu Escritorio.
