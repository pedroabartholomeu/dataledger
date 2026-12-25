# PROJECT_STATUS.md — DataLedger

## Fase actual
- **Estado:** **Release `v7.0.1` completada en `main`** (Contraste `TopBar` modo oscuro y modularización `< 500` líneas).
- **Versión:** `7.0.1` (`pyproject.toml`, `backend/main.py`, `backend/core/dossier_exporter.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-25` — Cierre Release `v7.0.1`:
  - Eliminada la rama local ya mergeada `feat/v7.0-strategic-governance`.
  - `TopBar.tsx`: contraste reforzado en iconos de tema (`Sun`/`Moon`) y apagado (`Power`) en modo oscuro (`52px`, 1 fila).
  - `backend/modules/crosswalk/ops_controls.py` extraído de `rules.py` (`CW-09..CW-16`).
  - `frontend/src/components/PrivacyGateModals.tsx` extraído de `PrivacyGatePanel.tsx`.

## Tareas completadas
- [x] **Fases 1–7 (`v1.0.0`–`v7.0.0`):** cerradas y etiquetadas en `main`.
- [x] **Release `v7.0.1`:** pulido de contraste oscuro y modularización estricta `< 500` líneas.

## Backlog / mejoras opcionales
- Activación y prueba real con Ollama local (`qwen3.5:4b`) cuando se instale en el equipo.

## Próxima acción exacta
Proyecto estable en `main` (`v7.0.1`). Listo para uso diario desde el acceso directo silencioso `DataLedger` en tu Escritorio.
