# Especificación Fase 5 (`v5.0`): Registro de Encargados del Tratamiento y TPRM ligero (Art. 28 RGPD)

## 1. Objetivo del Módulo
Incorporar el quinto pilar de **DPO Ops Hub**: un **Registro de Encargados del Tratamiento (Art. 28 RGPD)** con evaluación determinista de riesgos de terceros (TPRM ligero), cruce automático de impacto con el RAT (`rat_grc`), aislamiento completo por workspace SQLite, integración en la analítica ejecutiva de 5 pilares y arranque silencioso sin ventana de consola en Windows.

---

## 2. Invariantes Jurídico-Técnicas
1. **Determinismo legal puro:** Todas las señales `R-VND-01..06` y métricas se calculan en Python puro (`rules.py`, `analytics.py`). Prohibido delegar decisiones de cumplimiento a IA.
2. **Revisión humana obligatoria:** Toda señal incluye `requires_human_review = True`.
3. **Cero telemetría y cero PII real:** Solo metadatos corporativos del proveedor, sin datos personales individuales en logs, SQLite ni exportaciones.
4. **Persistencia desacoplada por workspace:** `SQLiteVendorRepository` con `Depends(get_workspace_manager)`, registrado en `init_all_module_schemas()` y validado en backup/restore.
5. **Calendario exacto compartido:** `add_calendar_months()` centralizado en `backend/core/dates.py` (re-exportado en `dsar_ops/rules.py`).

---

## 3. Modelo de Datos (`backend/modules/vendors/models.py`)

### `SubprocessorItem`
- `name`: `str`
- `country`: `str` (código ISO-2 normalizado en mayúsculas)
- `purpose`: `str`

### `Art28Checklist`
- `documented_instructions`: `bool`
- `confidentiality_commitment`: `bool`
- `security_art32`: `bool`
- `subprocessor_authorization`: `bool`
- `dsar_and_breach_assistance`: `bool`
- `breach_notification_hours`: `int | None` (`1..168`)
- `deletion_or_return_on_exit`: `bool`
- `audit_rights`: `bool`

### `VendorProcessor`
- `id`, `name`, `service_category`, `country` (ISO-2), `processing_locations: list[str]`
- `linked_rat_ids: list[str]`
- `dpa_status`: `"signed" | "in_negotiation" | "missing" | "expired"`
- `dpa_signed_at`: `date | None` (no futura)
- `dpa_review_cycle_months`: `int` (`1..36`, default `12`)
- `last_assessed_at`: `date` (no futura)
- `subprocessors: list[SubprocessorItem]`
- `art28_clauses_checklist: Art28Checklist`
- `international_transfer`: `bool`
- `transfer_safeguard`: `str | None`
- `transfer_documentation_ref`: `str | None`
- `criticality`: `"low" | "medium" | "high"`
- `rules_version`: `str = "1.0.0"`

### `VendorAssessmentEvent` (append-only)
- `event_id`, `vendor_id`, `actor`, `created_at_utc`, `event_type`, `notes` (`min_length=10`)

### `VendorSignal`
- `vendor_id`, `rule_triggered` (`R-VND-01..06`), `severity` (`critical | high | medium`), `legal_ref`, `explanation`, `affected_rat_ids: list[str]`, `requires_human_review = True`

---

## 4. Catálogo EEE y Reglas Deterministas (`rules.py`, `VENDOR_RULES_VERSION = "1.0.0"`)

- **`EEA_COUNTRY_CODES`:** 27 Estados miembros de la UE + `IS`, `LI`, `NO`.
- **`R-VND-01` (`critical`, Art. 28.3 RGPD):** Encargado vinculado a `RAT-*` con `dpa_status` en `{"missing", "expired"}`.
- **`R-VND-02` (`high`, Art. 28.3 RGPD):** Cláusula crítica sin marcar en el checklist (`documented_instructions`, `confidentiality_commitment`, `security_art32`, `dsar_and_breach_assistance`, `deletion_or_return_on_exit`, `audit_rights`) o `breach_notification_hours` no definido / `> 48` horas.
- **`R-VND-03` (`high`, Arts. 44–49 RGPD):** Transferencia internacional declarada o país de proveedor/ubicaciones/subencargados fuera de `EEA_COUNTRY_CODES` sin `transfer_safeguard` o sin `transfer_documentation_ref`.
- **`R-VND-04` (`medium`, Art. 28.1 RGPD):** Evaluación periódica vencida (`add_calendar_months(last_assessed_at, dpa_review_cycle_months) < today`).
- **`R-VND-05` (`high`, Art. 28.1 / Art. 32 / Art. 9 RGPD):** Cruce en cascada con `rat_grc`: si un `RAT-*` vinculado trata categorías especiales (Art. 9) o menores y el proveedor tiene señales abiertas (`R-VND-01..04`) o `criticality == "high"` sin auditoría en los últimos 12 meses. También alerta (`medium`) si algún `linked_rat_id` no existe en el RAT.
- **`R-VND-06` (`medium`, Art. 28.2 RGPD):** Subencargados declarados sin autorización/control marcado (`subprocessor_authorization == False`).

---

## 5. API, Workspaces, Analítica y Frontend
- **Endpoints `/api/v1/vendors`:** `GET|POST /processors`, `GET|PUT|DELETE /processors/{id}`, `POST /processors/{id}/events` (`201`), `GET /processors/{id}/audit`, `GET /export?format=csv|markdown|json`.
- **Analítica 5 pilares (`/api/v1/dsar/analytics`):** añade `vendors_total`, `vendors_dpa_gaps`, `vendors_critical_signals`, `vendors_rat_impacted`.
- **Frontend:** 5.ª pestaña **`Proveedores`** (header en 1 fila a `1280px`), `VendorsPanel`, `VendorDetailDrawer`, `VendorFormModal` y Pulso Ejecutivo de 5 pilares en `DsarPanel`.
- **Arranque silencioso:** `start_dpo_hub.ps1 -Background`, `start_dpo_hub.vbs`, `stop_dpo_hub.ps1`, `.dpo_hub.pid` en `.gitignore`, `POST /api/v1/system/shutdown` (solo loopback) y botón **Apagar servidor** en `WorkspaceSwitcher`.

---

## 6. Criterios de Cierre de la Release `v5.0.0`
- [x] Reglas `R-VND-01..06`, validaciones Pydantic y cruce real con `rat_grc` verificados con TDD en `tests/test_vendor_rules.py`.
- [x] CRUD, eventos append-only, aislamiento entre workspaces, backup/restore, exportación CSV sanitizada y analítica 5 pilares verificados en `tests/test_vendor_api.py`.
- [x] 5.ª pestaña `Proveedores` y Pulso 5 pilares verificados con `vitest`, `tsc --noEmit`, `vite build` y `npm audit` (**0 vulnerabilities**).
- [x] Arranque silencioso (`start_dpo_hub.vbs`, `-Background`, `stop_dpo_hub.ps1`, `POST /api/v1/system/shutdown`) verificado y acceso directo actualizado.
- [x] Revisión visual a `1280×800` sobre `http://127.0.0.1:8000` (header 5 pestañas en 1 fila, sin errores de consola/red).
- [x] `pytest`, `ruff check .`, actualización de `CHANGELOG.md`, `README.md`, `PROJECT_STATUS.md`, merge `--no-ff` a `main` y tag `v5.0.0`.
