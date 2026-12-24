# PROJECT_STATUS.md — DPO Ops Hub

## Fase actual
- **Estado:** **Release `v5.0.0` completada en `main`** (5 pilares Privacy Ops + Workspaces aislados + modo app única silencioso).
- **Versión:** `5.0.0` (`pyproject.toml`, `backend/main.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-24` — Cierre Release `v5.0.0`:
  - Módulo 5 (`backend/modules/vendors/`): `R-VND-01..06`, cruce con RAT Art. 9/menores, `SQLiteVendorRepository` por workspace y analítica 5 pilares.
  - Frontend: 5.ª pestaña `Proveedores` (`VendorsPanel`, `VendorDetailDrawer`, `VendorFormModal`), Pulso Ejecutivo 5 pilares y botón `Apagar servidor` en `WorkspaceSwitcher`.
  - Arranque silencioso: `start_dpo_hub.ps1 -Background`, `start_dpo_hub.vbs`, `stop_dpo_hub.ps1`, `POST /api/v1/system/shutdown` y acceso directo del Escritorio actualizado.
  - Suites y revisión visual `1280×800` sobre `http://127.0.0.1:8000`: verificadas en verde.

## Tareas completadas
- [x] **Fases 1–4 (`v1.0.0`–`v4.1.0`):** cerradas y etiquetadas en `main`.
- [x] **Fase 5 (`v5.0.0`):** Encargados Art. 28 RGPD + analítica 5 pilares + arranque silencioso sin consola.

## Backlog post-`v5.0.0`
- Exportación ejecutiva a PDF (RAT oficial, ficha de incidente SOC ↔ DPO, expediente DSAR y resumen Privacy Ops 5 pilares).
- Activación y prueba real con Ollama local (`qwen3.5:4b`) cuando se instale en el equipo.

## Próxima acción exacta
Proyecto estable en `main` (`v5.0.0`). Listo para uso diario con el acceso directo `DPO Ops Hub` del Escritorio o para abordar exportación ejecutiva a PDF (`v5.1.0`).
