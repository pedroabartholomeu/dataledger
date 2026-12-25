# Especificación — Release v7.0.0: Capa Estratégica de Dirección

## Objetivo
Dotar a **DataLedger** de tres capacidades estratégicas 100 % deterministas y locales (cero LLMs, cero CDNs, cero telemetría, cero PII real en logs ni en `audit_ledger_events`, `requires_human_review = True`):

1. **Privacy Gate (Art. 25 RGPD — Privacidad desde el Diseño):** triaje preventivo previo al lanzamiento de iniciativas con 10 señales deterministas (`R-PG-01..07`), veredicto explicable, decisión motivada del DPO, informe PDF y **provisión idempotente en 1 clic** de borradores vinculados (`RAT-*`, `VND-*`, `Retention`, `CAPA-*`).
2. **Estimador Determinista de Exposición Sancionadora (Directrices CEPD 04/2022):** cálculo auditable en 5 pasos (`R-FINE-01..05`) conforme a los techos del Art. 83.4 (10 M€ / 2 %) y Art. 83.5 (20 M€ / 4 %), tabla oficial de 7 tramos de volumen de negocio, factores agravantes y atenuantes del Art. 83.2, pre-relleno contextual desde `INC-*` / `RAT-*` y PDF ejecutivo para Dirección/CFO.
3. **Matriz de Cobertura Multinormativa (*Compliance Crosswalk*):** evaluación en vivo de solo lectura sobre 16 controles mapeados a **RGPD**, **LOPDGDD**, **NIS2**, **ENS** y **EU AI Act**, con navegación directa, creación de CAPA desde brechas, `framework_scores` en el Pulso Ejecutivo y paquete `08_Matriz_Multinormativa/` en el Dossier AEPD (`.zip`).

---

## 1. Privacy Gate (`backend/modules/privacy_gate/`)

### Esquema SQLite (`privacy_gate_assessments`)
Aislado por `WorkspaceManager`, registrado en `EXPECTED_SCHEMA_TABLES` e `init_all_module_schemas()`.
Columnas: `gate_id` (PK), `project_name`, `business_area`, `gate_verdict`, `dpo_decision`, `evaluated_at_utc`, `payload_json`.

### Reglas deterministas (`PRIVACY_GATE_RULES_VERSION = "1.0.0"`)
- **`R-PG-01`**: Si `processes_personal_data == False` → `fast_track_low_risk` (0 obligaciones RGPD).
- **`R-PG-02`**: Si `processes_personal_data == True` → obliga `rat_registration`, `layered_notice_art11` y `toms_art32_review`.
- **`R-PG-03`**: Si `uses_external_vendor_or_saas == True` → obliga `dpa_art28`. Si `vendor_country_code` no pertenece a `EEA_COUNTRY_CODES` (reutilizado de `backend/modules/vendors/rules.py`) → obliga `tia_schrems_ii` (`blocking=True`).
- **`R-PG-04`**: Si `involves_special_categories_or_minors` o `involves_profiling_or_large_scale_monitoring` → obliga `dpia_screening_and_full` (`blocking=True`).
- **`R-PG-05`**: Si `legal_basis_candidate == "legitimate_interest"` → obliga `lia_art6_1_f` (`blocking=True`).
- **`R-PG-06`**: Si `uses_ai_or_automated_decisions == True` → obliga `ai_act_classification` (`blocking=True`) y `dpia_screening_and_full` (`blocking=True`).
- **`R-PG-07`**: Si `long_term_data_retention == True` → obliga `retention_art32_schedule`. Si `handles_critical_operational_service == True` → eleva `toms_art32_review` a `blocking=True` (NIS2/ENS).
- **Veredicto final:** si existe al menos 1 obligación `blocking=True` → `hold_mandatory_assessments_before_launch`; en caso contrario → `conditional_approval_controls_required`.

### Provisión idempotente en 1 clic
`POST /api/v1/privacy-gate/assessments/{gate_id}/provision`:
- Si `provisioned_entities` ya existe, devuelve `already_provisioned = True` sin duplicar registros.
- Si no, crea borradores vinculados: `RAT-PG-NNN`, `VND-PG-NNN` (si aplica), `RetentionSchedule` (si aplica) y acciones `CAPA-*` para las obligaciones bloqueantes. Sella `privacy_gate.provisioned` en el Libro Mayor SHA-256.

---

## 2. Estimador Determinista CEPD 04/2022 (`backend/modules/fine_estimator/`)

### Esquema SQLite (`fine_estimations`)
Aislado por `WorkspaceManager`, registrado en `EXPECTED_SCHEMA_TABLES` e `init_all_module_schemas()`.
Columnas: `estimation_id` (PK), `scenario_name`, `infringement_tier`, `annual_turnover_eur`, `estimated_mid_eur`, `evaluated_at_utc`, `payload_json`.

### Reglas deterministas (`EDPB_FINE_RULES_VERSION = "1.0.0"`)
- **Paso 1 (`R-FINE-01`) — Techo legal:** `art_83_4` → `max(10 M€, 2 % volumen anual)`; `art_83_5` → `max(20 M€, 4 % volumen anual)`.
- **Paso 2 (`R-FINE-02`) — Gravedad:** `low` (`0–10 %`, medio `5 %`), `medium` (`10–20 %`, medio `15 %`), `high` (`20–100 %`, medio `50 %`).
- **Paso 3 (`R-FINE-03`) — 7 tramos oficiales de facturación CEPD 04/2022:**
  | Volumen de negocio anual | Factor mín | Factor máx |
  | --- | --- | --- |
  | ≤ 2 M€ | 0,2 % | 0,4 % |
  | 2–10 M€ | 0,4 % | 2 % |
  | 10–50 M€ | 2 % | 10 % |
  | 50–100 M€ | 10 % | 20 % |
  | 100–250 M€ | 20 % | 50 % |
  | 250–500 M€ | 50 % | 100 % |
  | > 500 M€ | 100 % | 100 % |
- **Paso 4 (`R-FINE-04`) — Agravantes y atenuantes Art. 83.2:** deltas porcentuales explícitos con suelo de multiplicador `0.25x`.
- **Paso 5 (`R-FINE-05`) — Recorte al techo legal y trazabilidad:** `estimated_min/mid/max <= legal_max_eur`, desglose `step_breakdown`, disclaimer formal y `requires_human_review = True`.

---

## 3. Matriz de Cobertura Multinormativa (`backend/modules/crosswalk/`)
Evaluador puro de solo lectura (`CROSSWALK_RULES_VERSION = "1.0.0"`) sobre 16 controles (`CW-01`..`CW-16`) mapeados a `RGPD`, `LOPDGDD`, `NIS2`, `ENS` y `EU_AI_ACT`.
- Excluye controles `not_applicable` del denominador al calcular `framework_scores`.
- Exporta `CSV` (BOM UTF-8 + sanitización de fórmulas) y `PDF` (`08_Matriz_Multinormativa/crosswalk_multinormativo.pdf` y `crosswalk.csv` en el Dossier AEPD `.zip`).

---

## 4. Criterios de cierre
- TDD backend: `tests/test_privacy_gate.py`, `tests/test_fine_estimator.py`, `tests/test_crosswalk.py`.
- Frontend: `PrivacyGatePanel.tsx`, `FineEstimatorPanel.tsx`, `CrosswalkPanel.tsx`, `TopBar.tsx` (1 sola fila `52px` en `1280×800`), `ExecutivePulseView.tsx` (franja de 5 marcos + contador Privacy Gate), pruebas `vitest`.
- Checks: `pytest`, `ruff check .`, `npm test` (standalone), `npm run typecheck`, `npm run build`, `npm audit`, QA visual `1280×800` (claro/oscuro), merge `--no-ff` a `main` y tag `v7.0.0`.
