# Changelog

Todos los cambios relevantes de este proyecto se documentan siguiendo [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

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
