# PROJECT_STATUS.md — DataLedger

## Fase actual
- **Estado:** **Release `v6.4.0` completada en `main`** (Calendario de Retención y Bloqueo Art. 32 LOPDGDD + Generador Documental Determinista sin IA: Art. 11 LOPDGDD y Borrador DPA Art. 28 RGPD).
- **Versión:** `6.4.0` (`pyproject.toml`, `backend/main.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-25` — Cierre Release `v6.4.0`:
  - Módulo `backend/modules/retention/` (`retention_schedules`, `retention_certificates`, `R-RET-01..04`, actas PDF, CAPA, KPI `retention_overdue_count`, carpeta `06_Retencion_y_Bloqueo/` en Dossier AEPD `.zip`).
  - Módulo `backend/modules/docgen/` (1.ª/2.ª capa Art. 11 HTML/MD/PDF y Borrador DPA Art. 28 MD/PDF + Anexo I, 100% determinista sin IA y sellado SHA-256).
  - Frontend: `RetentionPanel`, `RetentionModal`, `LayeredNoticeSection` (7.ª pestaña en `RAT Vivo`), `VendorDpaDraftSection` (4.ª pestaña en `Proveedores`).

## Tareas completadas
- [x] **Fases 1–6 (`v1.0.0`–`v6.3.0`):** cerradas y etiquetadas en `main`.
- [x] **Release `v6.4.0`:** Calendario de Retención y Bloqueo Art. 32 LOPDGDD y Generador Documental Determinista.

## Backlog post-`v6.4.0`
- Activación y prueba real con Ollama local (`qwen3.5:4b`) cuando se instale en el equipo.

## Próxima acción exacta
Proyecto estable en `main` (`v6.4.0`). Listo para uso diario desde el acceso directo silencioso `DataLedger` en tu Escritorio.
