# Especificación — Release v6.3.0: EIPD Completa (Art. 35.7 / 36), LIA (Art. 6.1.f), TOMs (Art. 32 / ENS) y Seguridad de Proveedores (NIS2 Art. 21.2.d)

- **Versión objetivo:** `6.3.0`
- **Rama:** `feat/v6.3-dpia-lia-toms`
- **Invariantes:** 100% local, lógica determinista en Python, `requires_human_review = True`, cero PII real en logs ni en payloads del Libro Mayor SHA-256, aislamiento por `WorkspaceManager`, archivos modulares (< 500 líneas).

## 1. EIPD Completa (Art. 35.7 y Consulta Previa Art. 36 RGPD)

- **Tabla append-only:** `rat_dpia_full_assessments`
- **Versión de reglas:** `DPIA_FULL_RULES_VERSION = "1.0.0"`
- **Cálculo determinista:**
  - Tres dimensiones de riesgo (`confidentiality`, `integrity`, `rights_freedoms`), cada una con `probability (1..4)` × `impact (1..4)`.
  - `inherent_score = max(p_i * i_i)` (`1..16`).
  - Reducción determinista por controles de mitigación verificados (`encryption_at_rest`, `encryption_in_transit`, `mfa_enforced`, `least_privilege_rbac`, `immutable_backups`, `access_logging`, `restore_tested`, `pseudonymization`), acotada si falla necesidad/minimización/proporcionalidad/derechos. Mínimo `1`.
- **Reglas:**
  - `R-DPIA-FULL-01`: Clasificación (`1–4: low`, `5–8: medium`, `9–11: high`, `12–16: critical`).
  - `R-DPIA-FULL-02`: Fallo en necesidad/minimización/proporcionalidad/derechos limita la reducción residual.
  - `R-DPIA-FULL-03`: Si `residual_level == "critical"` o (`residual_level == "high"` sin controles críticos de mitigación: `encryption_at_rest` + `mfa_enforced` o `least_privilege_rbac`) → `prior_consultation_art36_required = True`.
  - `R-DPIA-FULL-04`: Agravantes heredados del RAT (`has_special_categories`, `involves_minors`).
- **Endpoints (`/api/v1/rat`):** `POST /activities/{id}/dpia-full`, `GET /activities/{id}/dpia-full`, `POST /activities/{id}/dpia-full/{assessment_id}/decision`, `GET /activities/{id}/dpia-full/{assessment_id}/export?format=pdf`.
- **Ledger:** `dpia_full.created`, `dpia_full.decision_recorded` (`module="dpia"`).
- **CAPA:** sugerencia `critical` (`DPIA_ART36_CONSULTATION`, `source_module="dpia"`) si `prior_consultation_art36_required == True`.

## 2. Test de Interés Legítimo — LIA (Art. 6.1.f RGPD)

- **Tabla append-only:** `rat_lia_assessments`
- **Versión de reglas:** `LIA_RULES_VERSION = "1.0.0"`
- **Reglas:**
  - `R-LIA-01`: Fallo en idoneidad (`not legitimate_interest_specific_and_real`), necesidad (`not strictly_necessary` o `less_intrusive_alternative_exists`) o datos Art. 9 sin base específica → `lia_failed_rely_on_other_basis`.
  - `R-LIA-02`: Menores/vulnerables o baja expectativa razonable sin ambos (`clear_opt_out_mechanism` y `additional_safeguards_applied`) → `lia_failed_rely_on_other_basis`.
  - `R-LIA-03`: Agravantes compensados con opt-out claro y salvaguardas adicionales → `lia_passed_with_safeguards`.
  - `R-LIA-04`: Supera los 3 juicios sin agravantes → `lia_passed`.
- **Endpoints (`/api/v1/rat`):** `POST /activities/{id}/lia`, `GET /activities/{id}/lia`, `POST /activities/{id}/lia/{lia_id}/decision`, `GET /activities/{id}/lia/{lia_id}/export?format=pdf`.
- **Ledger:** `lia.created`, `lia.decision_recorded` (`module="lia"`).
- **CAPA:** sugerencia `high` (`LIA_MISSING_OR_FAILED`, `source_module="lia"`) si el tratamiento declara Art. 6.1.f y carece de LIA válida o su última LIA ha fallado.

## 3. Catálogo de TOMs (Art. 32 RGPD / ENS)

- **Tabla:** `rat_toms_controls` (1 registro vigente por `activity_id`)
- **Versión de reglas:** `TOMS_RULES_VERSION = "1.0.0"`
- **Reglas:**
  - `R-TOM-01`: Art. 9 o menores sin `encryption_at_rest` o sin `mfa_enforced` → alerta `critical`.
  - `R-TOM-02`: Art. 9/menores o `ens_category_reference in {"medio", "alto"}` sin `immutable_backups` o sin `restore_tested` → alerta `high`.
  - `R-TOM-03`: Falta `encryption_in_transit`, `least_privilege_rbac` o `access_logging` → alerta `high` (si Art. 9/menores/ENS alto) o `medium`.
- **Endpoints (`/api/v1/rat`):** `PUT /activities/{id}/toms`, `GET /activities/{id}/toms`.
- **Ledger:** `toms.updated` (`module="toms"`).
- **CAPA:** sugerencia `TOMS_CRITICAL_GAP` (`source_module="toms"`) ante alertas críticas.

## 4. Postura de Seguridad de Proveedores (Art. 28.1 RGPD / NIS2 Art. 21.2.d)

- **Tabla:** `vendor_security_posture` (1 registro vigente por `vendor_id`)
- **Versión de reglas:** `VENDOR_SEC_RULES_VERSION = "1.0.0"`
- **Reglas:**
  - `R-VND-SEC-01`: Proveedor `criticality == "high"` o vinculado a RAT Art. 9 sin certificación (`iso_27001_certified`, `soc2_type2_certified` o `ens_certified_level != "none"`) → alerta `critical`.
  - `R-VND-SEC-02`: Certificación declarada con `cert_expiry_utc` vencida respecto a UTC actual → alerta `high`.
  - `R-VND-SEC-03`: Proveedor `high` o Art. 9 sin `supports_sso_mfa` (`high`) o sin `pentest_last_12m` (`medium`).
- **Endpoints (`/api/v1/vendors`):** `PUT /processors/{id}/security-posture`, `GET /processors/{id}/security-posture`.
- **Ledger:** `vendor.security_posture_updated` (`module="nis2"`).
- **CAPA:** sugerencia `VENDOR_SECURITY_NIS2_GAP` (`source_module="nis2"`).

## 5. Criterios de cierre
- [x] Las 4 tablas registradas en `EXPECTED_SCHEMA_TABLES` e `init_all_module_schemas()`.
- [x] `LedgerModule` y `CAPASourceModule` ampliados con `lia`, `toms`, `nis2`.
- [x] Tests backend `tests/test_dpia_full.py`, `tests/test_lia.py` y `tests/test_toms_nis2.py` pasando.
- [x] Pestañas integradas en `ActivityDetailDrawer` (6 tabs compactos), `VendorDetailDrawer` (3 tabs), `ActivitiesTable` y `ExecutivePulseView`.
- [x] `02_RAT_y_EIPD_AI_Act/riesgos_dpia_lia_toms.json` incluido en Dossier AEPD `.zip` con SHA-256 verificado en `manifest.json`.
- [x] `pytest`, `ruff check .`, `npm test`, `npm run typecheck`, `npm run build`, `npm audit` y QA visual `1280×800` (claro/oscuro) en verde.
- [x] Versión `6.3.0`, docs actualizados, merge `--no-ff` a `main` y tag anotado `v6.3.0`.
