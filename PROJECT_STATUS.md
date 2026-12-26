# PROJECT_STATUS.md — DataLedger

## Fase actual
- **Estado:** **Release `v7.2.0` completada en `main`** (Fase 2: Productividad Operativa y Asistencia Determinista).
- **Versión:** `7.2.0` (`pyproject.toml`, `backend/main.py`, `backend/core/dossier_exporter.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-26` — Cierre Release `v7.2.0`:
  - `backend/modules/productivity/`: Starter Kits (4 perfiles + 6 preguntas), biblioteca 1 clic (5 RAT + 5 proveedores), Radar de Vencimientos 30 días + `.ics` RFC 5545 e importador CSV en lote.
  - `backend/modules/dsar_ops/response_templates.py`: 4 plantillas jurídicas DSAR (`ack`, `grant`, `extension_2m`, `partial_denial_block_art32`) en JSON/MD/PDF.
  - `backend/core/pre_inspection.py`: Semáforo Pre-Inspección (5 checks) situado encima de `Descargar Dossier AEPD (.zip)`.
  - Frontend: `StarterKitModal`, `TemplateLibraryModal`, `DsarResponseModal`, `DeadlineRadarCard`, `CsvImportModal`, `alertGuides.ts` + `AlertGuidePopover.tsx` y `followupEmails.ts`.

## Tests y resultados (`v7.2.0`)
- Backend: `pytest` **152 passed**; `ruff check .` **All checks passed!**.
- Frontend: `vitest` **15 test files, 69 passed**; `build` **OK**; `npm audit` **0 vulnerabilities**.
- Auditoría visual `1280×800` (`http://127.0.0.1:8001`): 0 errores de consola, 0 HTTP 4xx/5xx (47 peticiones), Libro Mayor SHA-256 íntegro (`290 eventos`), modo claro y oscuro verificados; corregidos tras la auditoría el modal centrado/`Escape` de `AlertGuidePopover` y la posición superior + contraste oscuro de `Ir` en `Semáforo Pre-Inspección`.

## Tareas completadas
- [x] **Fases 1–7 (`v1.0.0`–`v7.1.0`):** cerradas y etiquetadas en `main`.
- [x] **Release `v7.2.0`:** Productividad Operativa y Asistencia Determinista.

## Próxima acción exacta
Reiniciar el servidor de **DataLedger** en el puerto `8000` para cargar `v7.2.0` (con pantalla limpia de configuración inicial de contraseña/llave maestra).
