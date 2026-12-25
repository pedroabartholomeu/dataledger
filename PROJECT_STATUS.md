# PROJECT_STATUS.md — DataLedger

## Fase actual
- **Estado:** **Release `v6.3.0` completada en `main`** (EIPD Completa Art. 35.7/36 + LIA Art. 6.1.f + TOMs Art. 32/ENS + Postura de Seguridad NIS2 Art. 21.2.d en Proveedores).
- **Versión:** `6.3.0` (`pyproject.toml`, `backend/main.py`, `frontend/package.json`).

## Último checkpoint válido
- `2026-12-25` — Cierre Release `v6.3.0`:
  - EIPD Completa (`dpia_full.py`, `dpia_full_rules.py`), LIA (`lia.py`, `lia_rules.py`), TOMs (`toms.py`, `toms_rules.py`), `risk_repository.py`, `risk_router.py` y `pdf_risk_reports.py`.
  - Postura de seguridad NIS2 (`security_posture.py`, `security_rules.py`) en `vendors`.
  - Integración completa con `audit_ledger_events`, `CAPA /suggested`, `ExecutivePulseView`, `Dossier AEPD .zip` (`riesgos_dpia_lia_toms.json`).
  - Frontend: `DpiaFullSection`, `LiaAssessmentSection`, `TomsControlsSection`, `VendorSecuritySection`, 6 tabs en `ActivityDetailDrawer`, 3 tabs en `VendorDetailDrawer`, badges `Art. 36` / `LIA pend.`.

## Tareas completadas
- [x] **Fases 1–6 (`v1.0.0`–`v6.2.0`):** cerradas y etiquetadas en `main`.
- [x] **Release `v6.3.0`:** EIPD Completa, LIA, TOMs y Seguridad NIS2 de Proveedores.

## Backlog post-`v6.3.0`
- Activación y prueba real con Ollama local (`qwen3.5:4b`) cuando se instale en el equipo.

## Próxima acción exacta
Proyecto estable en `main` (`v6.3.0`). Listo para uso diario desde el acceso directo silencioso `DataLedger` en tu Escritorio.
