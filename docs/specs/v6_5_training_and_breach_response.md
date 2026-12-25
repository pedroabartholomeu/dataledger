# Especificación — Release v6.5.0: Formación y Concienciación (Art. 39.1.b), Exención por Cifrado (Art. 34.3.a) y Mapeo Sede AEPD (72h) / INCIBE-NIS2 (24h)

- **Versión objetivo:** `6.5.0`
- **Rama:** `feat/v6.5-training-breach-response`
- **Invariantes:** 100% local, lógica determinista en Python, `requires_human_review = True`, cero PII real (sin nombres de asistentes), aislamiento por `WorkspaceManager`, sellado automático SHA-256, archivos modulares (< 500 líneas).

## 1. Registro de Formación y Concienciación (`backend/modules/training/`)

- **Tabla:** `training_sessions` (`session_id` `TRN-001..`, `target_group` sin PII, `regulatory_scope`, `delivered_at_utc`, `renewal_period_months`, `next_renewal_utc`, `attendee_count`, `target_headcount`, `completion_rate_pct`, `evidence_reference`, `notes`).
- **Reglas deterministas (`TRAINING_RULES_VERSION = "1.0.0"`):**
  - `R-TRN-01`: `next_renewal_utc < hoy` → `expired` (sugiere CAPA `TRAINING_EXPIRED`).
  - `R-TRN-02`: `0 <= días <= 30` → `renewal_due_soon`.
  - `R-TRN-03`: `completion_rate_pct < 80.0` → `low_completion_warning = True` (sugiere CAPA `TRAINING_LOW_COMPLETION`).
- **API (`/api/v1/training`):** `GET /sessions`, `POST /sessions`, `PATCH /sessions/{session_id}`, `GET /export?format=csv|pdf`.
- **Ledger:** `training.session_recorded`, `training.session_updated` (`module="training"`).

## 2. Exención Art. 34.3.a y Mapeo Sede AEPD (72h) / INCIBE-NIS2 (24h) (`backend/modules/incidents/`)

### Exención Art. 34.3.a (`art34_exemption.py`, `ART34_EXEMPTION_RULES_VERSION = "1.0.0"`)
- **Tabla append-only:** `incident_art34_exemptions`.
- **Reglas:**
  - `R-EX34-01`: `data_encrypted=True` + `strong_aes256_or_equivalent` + `not keys_or_credentials_compromised` + `not plaintext_exfiltration_possible` → `exempt_art34_3_a_encryption`.
  - `R-EX34-02`: impacto de disponibilidad o cifrado sin `ransomware_clean_backup_available=True` → `availability_impact_warning = True`.
  - `R-EX34-03`: si no aplica 34.3.a y `subsequent_measures_eliminate_high_risk=True` → `exempt_art34_3_b_subsequent_measures`.
  - `R-EX34-04`: resto de casos → `communication_required_art34`.
- **API:** `POST/GET /tickets/{id}/art34-exemption`, `POST /tickets/{id}/art34-exemption/{eval_id}/decision`.
- **Ledger:** `incident.art34_exemption_evaluated`, `incident.art34_decision_recorded`.

### Bloques Sede AEPD (72h) e INCIBE-CERT / NIS2 (24h) (`notification_mapper.py`)
- **API:** `GET /tickets/{id}/notification-blocks?format=json|md|pdf&preview=false`.
- **Sede AEPD 72h:** 5 bloques numerados (Identificación/fase, Cronología y CIA, Categorías/colectivos, Valoración ENISA y Art. 34, Medidas de contención/mitigación).
- **INCIBE / NIS2 24h:** 4 bloques numerados (Severidad e impacto operativo, Indicios maliciosos, Impacto transfronterizo/servicios esenciales, Contención inmediata y contacto técnico).
- **Ledger:** `incident.notification_blocks_exported` cuando `preview=false`.

## 3. Criterios de cierre
- [ ] `training_sessions` e `incident_art34_exemptions` registrados en `EXPECTED_SCHEMA_TABLES` e `init_all_module_schemas()`.
- [ ] `07_Formacion_Art39/` incluido en Dossier AEPD `.zip` con SHA-256 verificado en `manifest.json`.
- [ ] `tests/test_training.py` y `tests/test_incident_art34_and_mapping.py` pasando.
- [ ] UI: `TrainingPanel`, pestañas `Exención Art. 34.3.a` y `Sede AEPD / INCIBE 24h` en `IncidentDetailDrawer`, y contador en `Pulso Ejecutivo`.
- [ ] `pytest`, `ruff check .`, `npm test`, `npm run typecheck`, `npm run build`, `npm audit` y QA visual `1280×800` (claro/oscuro) en verde.
- [ ] Versión `6.5.0`, docs actualizados, merge `--no-ff` a `main` y tag anotado `v6.5.0`.
