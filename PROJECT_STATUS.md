# PROJECT_STATUS.md — DataLedger

## Fase actual
- **Estado:** **Release `v7.1.0` completada en `main`** (Fase 1: Pulido Visual, Micro-interacciones, Tooltips Legales, `Ctrl+K` y Bloqueo Local).
- **Versión:** `7.1.0` (`pyproject.toml`, `backend/main.py`, `backend/core/dossier_exporter.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-26` — Cierre Release `v7.1.0`:
  - Iconos `.png` y `.ico` regenerados con fondo 100 % transparente (`alpha == 0`).
  - Badge `Parcial` ámbar/amarillo en `CrosswalkPanel` y `Condicional` en `PrivacyGatePanel`.
  - Borde concéntrico exacto (`rx=6`/`rx=5`) + hover suave en `DataLineageMap`.
  - Bloqueo local `PBKDF2-HMAC-SHA256` (`local_auth.py`, `auth_router.py`, middleware en `main.py`, `AuthLockScreen.tsx`, `authClient.ts`).
  - `Skeleton.tsx`, `AnimatedNumber.tsx`, `Tooltip.tsx`, `legalArticles.ts` + `LegalArticleTag.tsx`, `CommandPalette.tsx` (`Ctrl+K`), contadores en `SidebarNav.tsx`, `ToastContainer.tsx`, `EmptyState.tsx`, cabeceras `sticky` y pill `ENTORNO DEMO`.

## Tests y resultados (`v7.1.0`)
- Backend: `pytest` **149 passed, 1 warning** (incluye `tests/test_local_auth.py`); `ruff check .` **All checks passed!**.
- Frontend: `vitest` **14 test files, 66 passed**; `typecheck` **0 errores**; `build` **OK** (`dist/assets/index-BuxyrFH_.js`); `npm audit` **0 vulnerabilities**.
- Auditoría visual `1280×800` (`http://127.0.0.1:8001`): **10/10 PASS**, 0 errores de consola, `TopBar` `52px` sin overflow, flujo completo setup/lock/unlock, `Ctrl+K`, tooltips 1-palabra, tooltips legales, badge `Parcial` ámbar, borde concéntrico en Mapa de Flujos, `AnimatedNumber` y modo oscuro verificados.

## Tareas completadas
- [x] **Fases 1–7 (`v1.0.0`–`v7.0.1`):** cerradas y etiquetadas en `main`.
- [x] **Release `v7.1.0`:** Fase 1 de pulido visual, micro-interacciones, tooltips legales y bloqueo local.

## Próxima acción exacta
Reiniciar el servidor de **DataLedger** (si había una instancia antigua `v7.0.1` corriendo en el puerto `8000`) para cargar `v7.1.0` y configurar tu contraseña o llave maestra en el primer arranque.
