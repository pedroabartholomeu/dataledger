# PROJECT_STATUS.md — DataLedger

## Fase actual
- **Estado:** **Release `v6.5.0` completada en `main`** (Formación Art. 39.1.b + Exención por Cifrado Art. 34.3.a + Mapeo Sede AEPD 72h / INCIBE-NIS2 24h).
- **Versión:** `6.5.0` (`pyproject.toml`, `backend/main.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-25` — Cierre Release `v6.5.0`:
  - Módulo `backend/modules/training/` (`training_sessions`, `R-TRN-01..03`, `CSV/PDF`, `CAPA`, KPIs y `07_Formacion_Art39/` en Dossier `.zip`).
  - `art34_exemption.py` (`R-EX34-01..04`, `incident_art34_exemptions`), `notification_mapper.py` (Sede AEPD 72h + INCIBE 24h en `JSON/MD/PDF`) y `response_router.py`.
  - Frontend: `TrainingPanel`, `TrainingFormModal`, `IncidentArt34Section`, `IncidentNotificationBlocksSection` (3 tabs en `IncidentDetailDrawer`).

## Tareas completadas
- [x] **Fases 1–6 (`v1.0.0`–`v6.4.0`):** cerradas y etiquetadas en `main`.
- [x] **Release `v6.5.0`:** Formación Art. 39.1.b, Exención Art. 34.3.a y Mapeo AEPD/INCIBE.

## Backlog post-`v6.5.0`
- Activación y prueba real con Ollama local (`qwen3.5:4b`) cuando se instale en el equipo.

## Próxima acción exacta
Proyecto estable en `main` (`v6.5.0`). Listo para uso diario desde el acceso directo silencioso `DataLedger` en tu Escritorio.
