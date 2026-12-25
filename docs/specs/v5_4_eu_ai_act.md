# Especificación Técnica — Release `v5.4.0`: Clasificación Determinista de Riesgo de IA (EU AI Act + FRIA Art. 27)

## 1. Objetivo
Integrar en el módulo `rat_grc` (junto al Cribado EIPD Art. 35 de `v5.1.0`) un clasificador determinista de riesgo de inteligencia artificial alineado con el **Reglamento (UE) 2024/1689 (EU AI Act)** y la **Evaluación de Impacto sobre los Derechos Fundamentales (FRIA — Art. 27)**, sin añadir nuevas pestañas al encabezado de `1280×800` ni incorporar dependencias externas.

## 2. Invariantes
- Lógica **100% determinista** en Python (`AI_ACT_RULES_VERSION = "1.0.0"`).
- `requires_human_review = True` en toda evaluación emitida.
- Cero telemetría y cero PII real en logs.
- Persistencia SQLite desacoplada por workspace (`WorkspaceManager`).
- Trazabilidad append-only de evaluaciones EU AI Act y decisión motivada del DPO (mínimo 15 caracteres para `approved_with_controls` o `blocked_or_escalated`).

## 3. Reglas Deterministas (`R-AIA-01..05`)
| Regla | Resultado / Efecto | Condición |
| :--- | :--- | :--- |
| `R-AIA-01` | `risk_tier = "not_applicable"` | `uses_ai_system == False`. |
| `R-AIA-02` | `risk_tier = "prohibited"` | Cualquier práctica prohibida del **Art. 5** en `True` (`subliminal_or_manipulative_harm`, `exploits_vulnerability`, `social_scoring`, `biometric_categorization_sensitive`, `emotion_recognition_workplace_education`, `untargeted_facial_scraping`). Bloqueo legal inmediato. |
| `R-AIA-03` | `risk_tier = "high_risk"` (+ FRIA Art. 27 si aplica) | `high_risk_domain != "none"` y (`profiling_natural_persons == True` o `art6_3_exception_claimed == False`). Si se reclama excepción Art. 6.3 con perfilado, se anula (`art6_3_exception_overridden = True`). Dispara `fria_required = True` si `is_public_authority_or_public_service == True` o `high_risk_domain == "essential_services_credit_insurance"`. |
| `R-AIA-04` | `limited_risk` / `minimal_risk` | Sin Art. 5 ni alto riesgo (incluida excepción Art. 6.3 válida sin perfilado, con obligación documental Art. 6.4). Si hay indicadores **Art. 50** → `limited_risk`; en caso contrario → `minimal_risk`. |
| `R-AIA-05` | `dpia_linkage_warning = True` | Si `risk_tier == "high_risk"` y el tratamiento `RAT-*` no tiene cribado EIPD con `outcome == "dpia_required"` ni `dpo_decision == "confirmed_required"` (alerta de incoherencia entre EU AI Act Art. 26.9 y RGPD Art. 35). |

## 4. Persistencia, API, Analítica y PDF
- **Tabla SQLite:** `rat_ai_act_assessments` (`assessment_id`, `activity_id`, `evaluated_at_utc`, `payload_json`, `FOREIGN KEY(activity_id)`), registrada en `EXPECTED_SCHEMA_TABLES` de `backend/core/workspaces.py`.
- **Endpoints (`/api/v1/rat`):**
  - `POST /activities/{activity_id}/ai-act` (`201`) — ejecuta el motor determinista cruzando el último cribado EIPD del tratamiento y persiste la evaluación.
  - `GET /activities/{activity_id}/ai-act` (`200`) — lista el historial append-only descendente.
  - `POST /activities/{activity_id}/ai-act/{assessment_id}/decision` (`200`) — registra decisión motivada del DPO.
  - `GET /activities` y `GET /activities/{activity_id}/audit` incluyen `latest_ai_act_assessment` y `ai_act_assessments` respectivamente.
- **Analítica (`dsar_ops/analytics.py`):** nuevos contadores `rat_ai_act_prohibited`, `rat_ai_act_high_risk` y `rat_ai_act_fria_pending`.
- **PDF (`backend/core/pdf_reports.py`):** columna `EU AI Act` en `build_rat_pdf` y contadores IA/FRIA en `build_executive_analytics_pdf`.
- **Seed Demo:** precarga idempotente `AIA-DEMO-RAT-001` sobre `RAT-001` (`TriajeClínico IA (Ficticio)`, alto riesgo con `fria_required = True`).

## 5. Checklist de Cierre
- [x] Especificación `docs/specs/v5_4_eu_ai_act.md` creada y commiteada en `feat/v5.4-eu-ai-act`.
- [x] Modelos `backend/modules/rat_grc/ai_act.py` y motor determinista `backend/modules/rat_grc/ai_act_rules.py` implementados con TDD.
- [x] Persistencia `rat_ai_act_assessments`, endpoints API, analítica y PDF actualizados.
- [x] UI integrada en `ActivitiesTable.tsx`, `ActivityDetailDrawer.tsx` (`AiActAssessmentSection.tsx`) y `DsarPanel.tsx` sin tocar `HeaderBar.tsx`.
- [x] Tests backend (`pytest`, `ruff check .`) y frontend (`npm test`, `npm run typecheck`, `npm run build`, `npm audit`) en verde.
- [x] Revisión visual `1280×800` sobre `http://127.0.0.1:8000` completada sin errores.
- [x] Bump a `5.4.0`, `CHANGELOG.md`, `README.md`, `PROJECT_STATUS.md`, merge `--no-ff` a `main` y tag `v5.4.0`.
