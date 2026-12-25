# Especificación — Release v6.4.0: Calendario de Retención y Bloqueo (Art. 32 LOPDGDD) y Generador Documental Determinista (Art. 11 LOPDGDD / DPA Art. 28 RGPD)

- **Versión objetivo:** `6.4.0`
- **Rama:** `feat/v6.4-retention-docgen`
- **Invariantes:** 100% local, cero llamadas a LLMs, generación documental 100% determinista en Python, `requires_human_review = True`, cero PII real en logs ni en payloads del Libro Mayor SHA-256, aislamiento por `WorkspaceManager`, archivos modulares (< 500 líneas).

## 1. Calendario de Retención y Bloqueo (`backend/modules/retention/`)

### Tablas SQLite
- `retention_schedules`: `activity_id` (PK), `updated_at_utc`, `payload_json` (`active_period_label`, `next_block_review_utc`, `prescription_basis`, `prescription_years`, `scheduled_deletion_utc`, `lifecycle_state`, `custodian_role`, `notes`).
- `retention_certificates` (append-only): `cert_id` (`RET-CERT-001`, ...), `activity_id`, `executed_at_utc`, `payload_json` (`cert_type`: `block_art32 | definitive_deletion`, `executed_by_role`, `technical_method`, `scope_summary`, `notes`).

### Reglas deterministas (`RETENTION_RULES_VERSION = "1.0.0"`)
- `R-RET-01`: `lifecycle_state == "active"` y `next_block_review_utc < hoy` → `block_overdue` (`critical`, sugiere CAPA `RETENTION_BLOCK_OVERDUE`).
- `R-RET-02`: `lifecycle_state == "active"` y `0 <= días <= 30` → `block_due_soon` (`medium`).
- `R-RET-03`: `lifecycle_state == "blocked_art32"` y `scheduled_deletion_utc < hoy` → `deletion_overdue` (`critical`, sugiere CAPA `RETENTION_DELETION_OVERDUE`).
- `R-RET-04`: `lifecycle_state == "blocked_art32"` y `0 <= días <= 30` → `deletion_due_soon` (`medium`).
- Resto → `on_track` (`ok`).

### API (`/api/v1/retention`)
- `GET /schedules`
- `PUT /schedules/{activity_id}` (sella `retention.schedule_saved`)
- `POST /schedules/{activity_id}/certificates` (transiciona estado y sella `retention.block_certified` o `retention.deletion_certified`)
- `GET /schedules/{activity_id}/certificates`
- `GET /certificates/{cert_id}/export?format=pdf`
- `GET /export?format=csv|pdf`

## 2. Generador Documental Determinista sin IA (`backend/modules/docgen/`)

### Información por Capas (Art. 11 LOPDGDD + Arts. 13/14 RGPD)
- `GET /api/v1/docgen/rat/{activity_id}/layered-notice?format=json|html|md|pdf&preview=false`
- **1.ª Capa:** Responsable, Finalidad, Legitimación (bloque Art. 9.2 condicional), Destinatarios y Transferencias Internacionales (condicional con salvaguarda TIA), Derechos ARSOPOL, Información adicional. HTML escapado con `html.escape`, sin `<script>`.
- **2.ª Capa:** Ampliación de datos/finalidades, plazos de conservación y deber de bloqueo Art. 32 LOPDGDD, decisiones automatizadas/IA (condicional), resumen TOMs Art. 32 y reclamación ante la AEPD.
- Sella `docgen.layered_notice_generated` cuando `preview=false`.

### Borrador de DPA (Art. 28.3 RGPD)
- `GET /api/v1/docgen/vendors/{vendor_id}/dpa-draft?format=json|md|pdf&preview=false`
- Incluye cláusulas Art. 28.3.a–h, notificación de brechas (Art. 33.2), postura de seguridad/TOMs, transferencias internacionales/TIA, devolución/supresión y **Anexo I de subencargados**.
- Sella `docgen.dpa_draft_generated` cuando `preview=false`.

## 3. Criterios de cierre
- [ ] Tablas `retention_schedules` y `retention_certificates` registradas en `EXPECTED_SCHEMA_TABLES` e `init_all_module_schemas()`.
- [ ] `LedgerModule` ampliado con `retention` y `docgen`; `CAPASourceModule` ampliado con `retention`.
- [ ] `06_Retencion_y_Bloqueo/` incluido en Dossier AEPD `.zip` con SHA-256 verificado.
- [ ] `tests/test_retention.py` y `tests/test_docgen.py` pasando.
- [ ] UI: `RetentionPanel`, `LayeredNoticeSection` (7.ª pestaña compacta en `RAT Vivo`), `VendorDpaDraftSection` (4.ª pestaña en `Proveedores`) y contador en `Pulso Ejecutivo`.
- [ ] `pytest`, `ruff check .`, `npm test`, `npm run typecheck`, `npm run build`, `npm audit` y QA visual `1280×800` (claro/oscuro) en verde.
- [ ] Versión `6.4.0`, docs actualizados, merge `--no-ff` a `main` y tag anotado `v6.4.0`.
