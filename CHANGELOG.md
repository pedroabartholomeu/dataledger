# Changelog

Todos los cambios relevantes de este proyecto se documentan siguiendo [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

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
