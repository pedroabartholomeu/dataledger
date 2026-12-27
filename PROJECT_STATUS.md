# PROJECT_STATUS.md — DataLedger

## Fase actual
- **Estado:** **Release `v8.0.0` completada en `main`** (Gobernanza Senior, Bóveda de Evidencias SHA-256 y Modo Consultoría).
- **Versión:** `8.0.0` (`pyproject.toml`, `backend/main.py`, `backend/core/dossier_exporter.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-26` — Cierre Release `v8.0.0`:
  - `backend/modules/dpo_opinions/`: Dictámenes DPO (Art. 39.1.a RGPD), regla determinista de riesgo Alto/Crítico asumido por Dirección (`is_high_risk_assumed`), PDF A4 individual con SHA-256, CSV, exposición en KPIs y carpeta `08_Dictamenes_DPO/` en Dossier AEPD.
  - `backend/modules/evidence_vault/`: Bóveda local aislada por workspace (`data/workspaces/<ws>/evidences/`), cálculo SHA-256, verificación en disco (individual y masiva), detección de manipulación, carpeta `09_Boveda_Evidencias/` en Dossier AEPD y sellado en Libro Mayor.
  - `backend/modules/annual_report/`: Memoria Anual del DPO (Art. 38.3 RGPD) en PDF A4 y Markdown, tabla `audit_snapshots` (Dossier `.zip` + Memoria Anual) y Comparador Histórico (*Diff*).
  - `backend/core/consultancy.py` + `GET /api/v1/workspaces/overview`: Panel Multi-Workspace (Modo DPO Externo / Consultoría).
  - Frontend: `DpoOpinionsPanel`, `DpoOpinionModals`, `EvidenceVaultSection`, `EvidenceVaultPanel`, `AnnualReportAndDiffSection`, `MultiWorkspacePanel`, integraciones en drawers, `TopBar` (1 fila `52px`), `ExecutivePulseView`, `AuditEvidencesView` y `Ctrl + K`.

## Tests y resultados (`v8.0.0`)
- Backend: `pytest` **156 passed**; `ruff check .` **All checks passed!**; seguridad `@pytest.mark.auth_strict` (`401` sin sesión) verificada en los 4 nuevos grupos de endpoints.
- Frontend: `vitest` **16 test files, 74 passed**; `typecheck` **OK**; `build` **OK**; `npm audit` **0 vulnerabilities**.
- Auditoría visual `1280×800` (`http://127.0.0.1:8001`): 0 errores de consola, 0 HTTP 4xx/5xx (50 peticiones), `TopBar` `52px` sin scroll horizontal, modo claro y oscuro verificados, verificación masiva Bóveda `1/1 íntegras`, Diff sobre `SNAP-001` y Vista Multi-Empresa operativos.

## Tareas completadas
- [x] **Fases 1–7 (`v1.0.0`–`v7.2.0`):** cerradas y etiquetadas en `main`.
- [x] **Release `v8.0.0`:** Gobernanza Senior, Bóveda de Evidencias SHA-256 y Modo Consultoría.
- [x] **Preparación GitHub `v8.0.0`:** higiene (`.gitignore`, `LICENSE`, `SECURITY.md`, `CHANGELOG.md` verificado), 4 capturas `1440x900` actualizadas tras `a82f3c9` en `docs/screenshots/`, vídeo `docs/media/dataledger_demo_75s.mp4` (`1920x1080`, 30 fps, 87.8 s, recorrido completo en modo claro con audio instrumental Minimalist Tech / Ambient Corporate sin copyright), `docs/screenshots/demo.gif` (`1280x720`, 15 fps, 14 s, 3.45 MB, modo claro) y `README.md` profesional sin emojis con diagrama Mermaid.

## Próxima acción exacta
Revisar y confirmar `git diff` / `git status`, hacer commit de los assets y documentación de publicación `v8.0.0`, y publicar en GitHub configurando los *Topics* sugeridos.
