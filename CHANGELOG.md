# Changelog

Todos los cambios relevantes de este proyecto se documentan siguiendo [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [4.0.0] - 2026-12-24

### Added
- **Fase 4 cerrada — Gestor DSAR (ARSOPOL) + Analítica Privacy Ops (KPIs):**
  - Modelos Pydantic v2 (`backend/modules/dsar_ops/models.py`) con referencia seudonimizada (`requester_ref`, cero PII) y validador cronológico (`responded_at`, `extension_notified_at`, `identity_verified_at >= received_at`).
  - Motor determinista de plazos (`backend/modules/dsar_ops/rules.py`, `DSAR_RULES_VERSION = "1.0.0"`): cómputo por calendario exacto (`add_calendar_months`, Art. 12.3 RGPD) y reglas `R-DSAR-01`..`R-DSAR-05` (SLA, prórroga irregular +2 meses, verificación de identidad Art. 12.6 > 10d, denegación sin base legal Art. 12.5/17.3 y cruce RAT + bloqueo Art. 32 LOPDGDD en supresiones).
  - Motor determinista de analítica transversal (`backend/modules/dsar_ops/analytics.py`): `PrivacyOpsExecutiveKPIs` unificando las 4 fases (`RAT Vivo`, `Shadow Data`, `SOC ↔ DPO`, `DSAR ARSOPOL`) y detección automática de cuellos de botella por departamento (`overdue_count > 0` o `avg_resolution_days > 20`).
  - Persistencia SQLite desacoplada (`SQLiteDSARRepository` con `dsar_events` append-only y `ON DELETE CASCADE`), exportadores CSV (BOM + anti-formula-injection) y Markdown en `backend/modules/dsar_ops/exporters.py`, y API `/api/v1/dsar/*` con borrador de contestación local opcional (`deterministic_fallback` / `local_ollama`).
  - Cuarta pestaña **`DSAR & KPIs`** en `/frontend` (cero dependencias npm nuevas, tokens `design_tokens.json`, `tabular-nums`, `@phosphor-icons/react`, cero emojis) con Pulso Ejecutivo de 4 fases, tabla de cuellos de botella, cola ARSOPOL filtrable, drawer de eventos/borrador y modal de alta/edición.
  - 4 solicitudes demo en `sample_data/demo_dsar.json` (`DSAR-001`..`DSAR-004`) integradas en `scripts/seed_demo_data.py`.
  - Tests y E2E verificados: Backend (**72 passed** en `pytest` + `ruff check .` limpio), E2E 4 fases sobre SQLite temporal (`E2E_V4_OK`, `Marketing` detectado como cuello de botella), Frontend (**20 passed** en `vitest 5.1.2` + `tsc --noEmit` + `vite build` + `npm audit`: **0 vulnerabilities**).

## [3.0.0] - 2026-12-24

### Added
- **Fase 3 cerrada — Triaje Técnico-Legal SOC ↔ DPO (RGPD + NIS2):**
  - Matriz determinista y explicable **ENISA / AEPD** (`backend/modules/incidents/risk.py`): fórmula `Score = round(DPC * EI + CB, 2)` con desglose de factores (`factor_explanations`) y niveles `low`, `medium`, `high`, `very_high`.
  - Relojes normativos condicionales (`backend/modules/incidents/rules.py`, `R-INC-01`..`R-INC-06`): `NIS2-24H` (alerta temprana CSIRT), `NIS2-72H`, `RGPD-72H` (AEPD Art. 33), `RGPD-ART34` (exención candidata Art. 34.3 con cifrado íntegro) y `RGPD-ART33-5` (registro interno obligatorio). **Cero plazos ciegos:** si falta constancia formal (`None`), el reloj permanece en `pending_awareness`.
  - Cruce automático `R-INC-05` contra controles Art. 32 abiertos (`R-RAT-03`/`R-RAT-04`) en el RAT oficial (`rat_grc`).
  - Persistencia SQLite desacoplada (`SQLiteIncidentRepository` con `incidents_decisions` append-only y borrado en cascada), API `/api/v1/incidents/*`, borrador ejecutivo opcional con fallback determinista y exportadores CSV (BOM + anti-formula-injection) y Markdown.
  - Tercera pestaña **`SOC ↔ DPO`** en `/frontend` (cero dependencias nuevas, tokens `design_tokens.json`, `tabular-nums`, bordes `1px` estilo *Agenvolt*, `@phosphor-icons/react`, cero emojis) con KPIs, cola priorizada por urgencia, modal CIA/constancias, drawer ENISA + relojes + decisiones append-only.
  - 3 tickets demo en `sample_data/demo_incidents.json` (`INC-001`, `INC-002`, `INC-003`) integrados en `scripts/seed_demo_data.py`.
  - Tests verificados: Backend (**60 passed** en `pytest` + `ruff check .` limpio), Frontend (**15 passed** en `vitest 5.1.2` + `tsc --noEmit` + `vite build` + `npm audit`: **0 vulnerabilities**).

## [2.0.0] - 2026-12-24

### Added
- **Fase 2 cerrada — Detector de Shadow Data (CSV / Excel):**
  - Parser seguro en memoria (`backend/modules/shadow_data/parser.py`) con límites duros (`<= 5 MB`, `<= 500` filas/hoja, `<= 150` columnas, `<= 5` hojas `.xlsx`, firma mágica `PK\x03\x04`, anti-ZIP-bomb `<= 20 MB`, rechazo de bytes NUL y `.xlsm`/`.xls`/`.pdf` con `415`/`422`).
  - Detector determinista de PII española (`DNI`, `NIE`, `IBAN`, `email`, teléfono ES), Art. 9 (salud), credenciales, menores e indicios de reidentificación (`quasi_identifier`) devolviendo solo métricas agregadas (**cero filas crudas ni PII en SQLite, logs o exportaciones**).
  - Motor determinista de cruce contra el RAT oficial (`R-SHD-01`..`R-SHD-06`, `SHADOW_RULES_VERSION = "1.0.0"`) con `requires_human_review = True`.
  - API `/api/v1/shadow-data` (`POST /scan`, `GET /scans`, `GET /scans/{id}`, `POST /scans/{id}/disposition`, `GET /scans/{id}/export?format=json|csv|markdown`) con `SQLiteShadowDataRepository` y exportadores saneados anti-*CSV Formula Injection*.
  - Pestaña `Shadow Data` en `/frontend` (cero dependencias npm nuevas, tokens `design_tokens.json`, `tabular-nums`, `@phosphor-icons/react`, cero emojis) con subida local `.csv`/`.xlsx`, 4 KPIs, historial, drawer de hallazgos + disposición DPO y puente **"Crear borrador en RAT"** conectado a `ActivityFormModal`.
  - 3 datasets ficticios en `sample_data/shadow_data/` (`nominas_conforme.csv`, `clientes_scope_creep.csv`, `encuesta_salud_no_declarada.csv`).
  - Tests verificados: Backend (**47 passed** en `pytest` + `ruff check .` limpio), Frontend (**11 passed** en `vitest 5.1.2` + `tsc --noEmit` + `vite build` + `npm audit`: **0 vulnerabilities**).

## [1.0.0] - 2026-12-24

### Added
- **Fase 1 cerrada — RAT Vivo + Controles Art. 32 (ISO 27001 / ENS):**
  - Modelo Art. 30 alineado con validadores Pydantic v2 (`LegalBasisArt6`, `PurposeLegalBasis`, `ControlAssessment`, `DPOReviewRecord`, coherencia Art. 9 y transferencias internacionales).
  - Capa SQLite local desacoplada (`SQLiteRATRepository` con `PRAGMA foreign_keys = ON`, borrado en cascada y tabla append-only `rat_reviews`).
  - Seguridad local-first verificada (`validate_loopback_url` para Ollama, `resolve_sqlite_target` solo `sqlite:///`, logger sanitizado anti-PII).
  - API FastAPI con inyección de dependencias (`get_rat_repository`), catálogo `/api/v1/rat/controls`, CRUD completo, revisiones DPO (`/reviews`) y exportación oficial `/api/v1/rat/export?format=csv|markdown|json` (CSV UTF-8 con BOM y neutralización de *CSV Formula Injection*, Markdown con tabla Art. 30 y anexo Art. 32/ISO/ENS).
  - Frontend React 19 + TypeScript + Vite 6 + Tailwind CSS v4 en `frontend/` fiel a `frontend/design_tokens.json` (blanco hueso `#F7F6F2` / negro asfalto `#121316`, `Josefin Sans` y `Poppins` locales vía `@fontsource/*`, `tabular-nums`, `@phosphor-icons/react`, cero emojis, cero llamadas externas).
  - Suite de pruebas automatizadas: Backend (`25 passed` en `pytest` + `ruff check .` limpio) y Frontend (`6 passed` en `vitest 5.1.2` + `tsc --noEmit` + `vite build`).
  - Verificación E2E del Modo Demo (`dpo_ops_demo.db` con `RAT-001`, `RAT-002`, `RAT-003`, CORS `5173 -> 8000` y exportaciones CSV/Markdown).

### Security
- Parcheado `vitest` a `^5.1.2` eliminando 3 vulnerabilidades transitivas (`tinypool` / `@vitest/mocker`): `npm audit` reporta **0 vulnerabilities**.
- Desactivación automática de `/docs` y `/redoc` cuando `APP_ENV=production`.

## [Unreleased]

### Added
- Estructura modular inicial del repositorio (`dpo-ops-hub`).
- `ARCHITECTURE.md` con reglas de auditoría integradas (determinismo, local-first verificable, plazos condicionales, riesgo explicable y persistencia desacoplada).
- `AGENTS.md` con directrices operativas para desarrollo asistido en Antigravity.
- Especificación inicial de Fase 1 (`docs/specs/fase_1_rat.md`).
- Esqueleto del núcleo compartido (`backend/core/`) con logger sanitizado anti-PII, catálogo legal base y cliente Ollama local.
- Estructura inicial del módulo `rat_grc`, datos ficticios (`sample_data/demo_company_profile.json`) y primeros tests unitarios (`tests/test_rat_rules.py`).
