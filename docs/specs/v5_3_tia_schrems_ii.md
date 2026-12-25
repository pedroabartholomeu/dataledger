# Especificación Técnica — Release `v5.3.0`: Evaluador Determinista de TIA (*Transfer Impact Assessment* — *Schrems II* / CEPD 01/2020)

## 1. Objetivo
Integrar en el módulo `vendors` (Encargados Art. 28 RGPD) un evaluador determinista de impacto en transferencias internacionales (**TIA**) basado en la sentencia *Schrems II* (TJUE C-311/18) y las Recomendaciones **01/2020 del CEPD**, sin añadir nuevas pestañas al encabezado de `1280×800` ni incorporar dependencias externas.

## 2. Invariantes
- Lógica **100% determinista** en Python (`TIA_RULES_VERSION = "1.0.0"`).
- `requires_human_review = True` en toda evaluación emitida.
- Cero telemetría y cero PII real en logs.
- Persistencia SQLite desacoplada por workspace (`WorkspaceManager`).
- Trazabilidad append-only de evaluaciones TIA y decisión motivada del DPO (mínimo 15 caracteres para `approved` o `suspended`).

## 3. Catálogo de Adecuación (Art. 45 RGPD)
`ADEQUACY_COUNTRY_CODES` (14 jurisdicciones con decisión de adecuación UE vigente):

| Código | Jurisdicción |
| :--- | :--- |
| `AD` | Andorra |
| `AR` | Argentina |
| `CA` | Canadá (organizaciones comerciales PIPEDA) |
| `FO` | Islas Feroe |
| `GG` | Guernsey |
| `IL` | Israel |
| `IM` | Isla de Man |
| `JP` | Japón |
| `JE` | Jersey |
| `NZ` | Nueva Zelanda |
| `KR` | Corea del Sur |
| `CH` | Suiza |
| `GB` | Reino Unido |
| `UY` | Uruguay |

**Regla explícita para EE. UU. (`US`):** no pertenece al conjunto base. Solo se considera país adecuado cuando `eu_us_dpf_certified = True` (Marco de Privacidad de Datos UE–EE. UU.).

## 4. Herencia Automática de Contexto
A partir de `VendorProcessor` y `list[TreatmentActivity]` del workspace:
1. `non_eea_countries`: unión ordenada de `vendor.country`, `vendor.processing_locations` y `subprocessor.country` excluyendo `EEA_COUNTRY_CODES`.
2. `adequate_countries`: países de `non_eea_countries` incluidos en `ADEQUACY_COUNTRY_CODES`, más `US` si `eu_us_dpf_certified = True`.
3. `non_adequate_countries`: países de `non_eea_countries` no incluidos en `adequate_countries`.
4. `inherited_sensitive_rat_ids`: IDs de `vendor.linked_rat_ids` cuyo tratamiento en el RAT tiene `has_special_categories = True` o `involves_minors = True`.

## 5. Medidas Suplementarias (CEPD 01/2020)
- **Técnicas (`SupplementaryTechnicalMeasures`):**
  - `e2e_encryption_eu_keys` (fuerte): cifrado extremo a extremo con claves custodiadas en el EEE.
  - `pseudonymization_pre_transfer` (fuerte): seudonimización previa a la transferencia con tabla de correspondencia en el EEE.
  - `split_processing`: procesamiento dividido entre varios encargados.
- **Contractuales (`SupplementaryContractualMeasures`):**
  - `transparency_report_commitment`: compromiso de informe de transparencia sobre requerimientos gubernamentales.
  - `challenge_unlawful_requests`: obligación de impugnar requerimientos ilícitos o desproporcionados.
  - `notify_subject_if_permitted`: obligación de notificar al interesado/responsable si la ley lo permite.

## 6. Reglas Deterministas (`R-TIA-01..04`)
| Regla | Resultado (`outcome`) | Condición |
| :--- | :--- | :--- |
| `R-TIA-01` | `transfer_allowed_adequate` | `non_adequate_countries` vacío y no hay transferencia internacional no mapeada (o `transfer_mechanism == "adequacy_art_45"`). Cubre solo EEE, países en `ADEQUACY_COUNTRY_CODES` y `US` con `eu_us_dpf_certified = True`. |
| `R-TIA-02` | `transfer_blocked_unmitigated` | Existe al menos un país no adecuado (o transferencia declarada sin país mapeado) y `transfer_mechanism` es `"none"`, `"adequacy_art_45"` o `"eu_us_dpf"` (sin mecanismo Art. 46/47/49 válido). |
| `R-TIA-03` | `transfer_high_risk_action_required` | País no adecuado con `scc_art_46`, `bcr_art_47` o `derogation_art_49` cuando falta medida técnica fuerte con `government_access_risk == "high"` o datos Art. 9/menores heredados; falta medida técnica/contractual suplementaria; o se usa la excepción puntual `derogation_art_49`. |
| `R-TIA-04` | `transfer_allowed_with_measures` | País no adecuado con `scc_art_46` o `bcr_art_47`, al menos una medida contractual suplementaria y medida técnica suficiente (fuerte si riesgo alto o datos Art. 9/menores; cualquiera de las tres si riesgo bajo/medio sin datos sensibles). |

## 7. Persistencia, API, Analítica y PDF
- **Tabla SQLite:** `vendor_tia_assessments` (`tia_id`, `vendor_id`, `evaluated_at_utc`, `payload_json`, `FOREIGN KEY(vendor_id)`), registrada en `EXPECTED_SCHEMA_TABLES` de `backend/core/workspaces.py`.
- **Endpoints (`/api/v1/vendors`):**
  - `POST /processors/{vendor_id}/tia` (`201`) — ejecuta el motor determinista y persiste la evaluación.
  - `GET /processors/{vendor_id}/tias` (`200`) — lista el historial append-only descendente.
  - `POST /processors/{vendor_id}/tias/{tia_id}/decision` (`200`) — registra decisión motivada del DPO (`pending`, `approved`, `suspended`).
  - `GET /processors` y `GET /processors/{vendor_id}/audit` incluyen `latest_tia` (y `tia_assessments` en `/audit`).
- **Analítica (`dsar_ops/analytics.py`):** nuevos contadores `vendors_tia_high_risk` y `vendors_tia_blocked`.
- **PDF (`backend/core/pdf_reports.py`):** columna `TIA` en `build_vendors_pdf` y contadores TIA en `build_executive_analytics_pdf`.
- **Seed Demo:** precarga idempotente `TIA-DEMO-VND-003` para `VND-003` (`US`, sin DPF, `none`, riesgo alto → `R-TIA-02`).

## 8. Checklist de Cierre
- [ ] Especificación `docs/specs/v5_3_tia_schrems_ii.md` creada y commiteada en `feat/v5.3-tia-schrems-ii`.
- [ ] Modelos `backend/modules/vendors/tia.py` y motor determinista `backend/modules/vendors/tia_rules.py` implementados con TDD.
- [ ] Persistencia `vendor_tia_assessments`, endpoints API, analítica y PDF actualizados.
- [ ] UI integrada en `VendorsPanel.tsx`, `VendorDetailDrawer.tsx` (`VendorTiaSection.tsx`) y `DsarPanel.tsx` sin tocar `HeaderBar.tsx`.
- [ ] Tests backend (`pytest`, `ruff check .`) y frontend (`npm test`, `npm run typecheck`, `npm run build`, `npm audit`) en verde.
- [ ] Revisión visual `1280×800` sobre `http://127.0.0.1:8000` completada sin errores.
- [ ] Bump a `5.3.0`, `CHANGELOG.md`, `README.md`, `PROJECT_STATUS.md`, merge `--no-ff` a `main` y tag `v5.3.0`.
