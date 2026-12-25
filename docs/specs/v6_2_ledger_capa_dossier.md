# Especificación — Release v6.2.0: Libro Mayor Inmutable SHA-256, CAPA y Dossier AEPD

- **Versión objetivo:** `6.2.0`
- **Rama:** `feat/v6.2-ledger-capa-dossier`
- **Principios:** 100% local, determinista en Python, `requires_human_review = True`, cero PII real en logs ni en payloads del ledger, aislamiento estricto por `WorkspaceManager`.

## 1. Libro Mayor Inmutable (`audit_ledger_events`, Art. 5.2 RGPD)

Tabla append-only aislada por workspace (registrada en `EXPECTED_SCHEMA_TABLES` e `init_all_module_schemas()`):

| Columna | Tipo | Descripción |
|---|---|---|
| `seq_id` | `INTEGER PRIMARY KEY AUTOINCREMENT` | Orden secuencial por workspace |
| `event_id` | `TEXT NOT NULL UNIQUE` | Identificador UUID |
| `occurred_at_utc` | `TEXT NOT NULL` | Timestamp ISO-8601 UTC |
| `actor` | `TEXT NOT NULL` | Rol o actor (ej. `dpo`, `system`, `workspace`) |
| `module` | `TEXT NOT NULL` | `rat`, `dpia`, `ai_act`, `vendors`, `tia`, `incidents`, `dsar`, `capa`, `workspace`, `dossier` |
| `action` | `TEXT NOT NULL` | Acción normalizada (ej. `rat.created`, `dpia.decision_recorded`, `capa.closed`, `dossier.exported`) |
| `entity_id` | `TEXT NOT NULL` | Identificador técnico (`RAT-001`, `VND-003`, `CAPA-001`, etc.) |
| `payload_summary_json` | `TEXT NOT NULL` | JSON canónico (`sort_keys=True`, `separators=(',', ':')`) sin PII real |
| `prev_hash` | `TEXT NOT NULL` | `"GENESIS"` en el primer evento; `event_hash` anterior en el resto |
| `event_hash` | `TEXT NOT NULL` | `SHA-256` hexadecimal de `seq_id|occurred_at_utc|module|action|entity_id|payload_summary_json|prev_hash` |

### Verificación criptográfica (`verify_chain()`)
- Recorre todos los eventos ordenados por `seq_id ASC`.
- Comprueba que `prev_hash` coincide con el esperado (`"GENESIS"` o el `event_hash` previo) y recalcula `SHA-256`.
- Devuelve `status` (`"valid"` | `"tampered"` | `"empty"`), `total_events`, `first_broken_seq_id`, `head_hash`, `rules_version` (`1.0.0`) y `verified_at_utc`.

### API (`/api/v1/ledger`)
- `GET /events` (filtros: `module`, `q`, `limit`, `offset`)
- `GET /verify`
- `GET /export?format=json|pdf`

## 2. Gestor de Planes de Acción / Remediación CAPA (`backend/modules/capa/`)

Tabla `capa_actions` aislada por workspace:
- `capa_id` (`CAPA-001`, ...), `title`, `description`, `source_module` (`rat`, `dpia`, `ai_act`, `vendors`, `tia`, `incidents`, `dsar`, `manual`), `source_entity_id`, `severity` (`low`, `medium`, `high`, `critical`), `status` (`open`, `in_progress`, `verified_closed`), `owner_role`, `due_date_utc`, `evidence_note`, `created_at_utc`, `updated_at_utc`, `closed_at_utc`.

### Sugerencias deterministas (`GET /api/v1/capa/suggested`)
- Detecta alertas abiertas en los módulos existentes (DPA faltante/vencido, TIA bloqueada/alto riesgo, EIPD requerida/pendiente, IA prohibida/alto riesgo sin FRIA o con aviso EIPD, incidentes con reloj activo) y genera propuestas CAPA deduplicadas frente a acciones abiertas o en curso con el mismo `(source_module, source_entity_id)`.

### API (`/api/v1/capa`)
- `GET /actions` (filtros: `status`, `severity`, `source_module`, `q`)
- `POST /actions` (sella `capa.created` en el ledger)
- `PATCH /actions/{capa_id}` (sella `capa.updated` o `capa.closed` en el ledger)
- `GET /suggested`
- `GET /export?format=csv|pdf`

### Integración con Pulso Ejecutivo
- `dsar_ops/analytics.py` añade `capa_open_count` y `capa_overdue_count` al resumen ejecutivo y al PDF ejecutivo.

## 3. Dossier de Inspección AEPD en 1 clic (`POST /api/v1/dossier/export`)

Empaqueta en memoria un archivo `DataLedger_Dossier_<workspace>_<YYYYMMDD>.zip`:
1. Sella primero el evento `dossier.exported` en el Libro Mayor SHA-256 para que quede reflejado en el propio extracto.
2. Genera:
   - `01_Resumen_Ejecutivo/resumen_ejecutivo.pdf`
   - `02_RAT_y_EIPD_AI_Act/rat_oficial.pdf` y `rat_datos.csv`
   - `03_Proveedores_y_TIA/proveedores_tia.pdf` y `proveedores.csv`
   - `04_Planes_CAPA/planes_accion_capa.pdf` y `capa.csv`
   - `05_Libro_Mayor_SHA256/audit_ledger.pdf` y `audit_ledger.json`
   - `manifest.json` en raíz con workspace, versión `6.2.0`, fecha UTC, `ledger_head_hash`, estado de verificación y `SHA-256` individual de cada archivo del `.zip`.

## 4. Criterios de cierre
- [ ] `audit_ledger_events` y `capa_actions` registrados en `EXPECTED_SCHEMA_TABLES` e `init_all_module_schemas()`.
- [ ] Instrumentación automática del ledger en mutaciones de RAT, EIPD, EU AI Act, Proveedores, TIA, Incidentes, DSAR, CAPA, Workspaces y Dossier.
- [ ] `tests/test_audit_ledger.py`, `tests/test_capa.py` y `tests/test_dossier_export.py` pasando (incluyendo detección real de manipulación en SQLite y validación SHA-256 byte a byte de `manifest.json`).
- [ ] UI integrada en Sidebar (`Planes de Acción (CAPA)`, `Libro Mayor Inmutable (SHA-256)`, `Centro de Exportación & Dossier AEPD`) y botón rápido `Dossier .zip` en `TopBar`.
- [ ] Botón `Crear CAPA` en drawers de RAT, Proveedores e Incidentes.
- [ ] `pytest`, `ruff check .`, `npm test`, `npm run typecheck`, `npm run build`, `npm audit` y QA visual a `1280×800` (claro/oscuro) en verde.
- [ ] Versión bumped a `6.2.0`, docs actualizados, merge `--no-ff` a `main` y tag anotado `v6.2.0`.
