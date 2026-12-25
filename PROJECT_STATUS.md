# PROJECT_STATUS.md — DataLedger

## Fase actual
- **Estado:** **Release `v6.2.0` completada en `main`** (Libro Mayor Inmutable SHA-256 Art. 5.2 RGPD + Planes de Acción CAPA con sugerencias deduplicadas + Dossier de Inspección AEPD `.zip` firmado).
- **Versión:** `6.2.0` (`pyproject.toml`, `backend/main.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-25` — Cierre Release `v6.2.0`:
  - Libro Mayor SHA-256 (`backend/core/audit_ledger.py`, `ledger_router.py`, `pdf_governance_reports.py`) con encadenamiento atómico, verificación de integridad y detección real de manipulación.
  - Módulo CAPA (`backend/modules/capa/`) con CRUD, `/suggested` deduplicado, KPIs en Pulso Ejecutivo, botón `Crear CAPA` en drawers y exportación CSV/PDF.
  - Dossier AEPD `.zip` (`backend/core/dossier_exporter.py`, `dossier_router.py`) con `manifest.json` SHA-256 por archivo y sellado previo `dossier.exported`.
  - Frontend: `CapaPanel`, `CapaFormModal`, `AuditLedgerPanel`, `AuditEvidencesView` actualizado y botón `Dossier .zip` en `TopBar`.

## Tareas completadas
- [x] **Fases 1–6 (`v1.0.0`–`v6.1.0`):** cerradas y etiquetadas en `main`.
- [x] **Release `v6.2.0`:** Libro Mayor Inmutable SHA-256, Gestor CAPA y Dossier de Inspección AEPD `.zip`.

## Backlog post-`v6.2.0`
- Activación y prueba real con Ollama local (`qwen3.5:4b`) cuando se instale en el equipo.

## Próxima acción exacta
Proyecto estable en `main` (`v6.2.0`). Listo para uso diario desde el acceso directo silencioso `DataLedger` en tu Escritorio.
