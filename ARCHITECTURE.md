# ARCHITECTURE.md — Oficina del DPO Técnica (Privacy Ops + GRC)

## 1. Visión del Producto
Aplicación modular *local-first* diseñada para la operativa diaria de una Oficina de Protección de Datos (DPO) con enfoque híbrido en **Privacidad, Ciberseguridad (GRC) y Analítica Operativa**.

El proyecto se construye de forma iterativa a lo largo de 4 fases documentadas, priorizando la trazabilidad jurídica, la seguridad del dato y la demostrabilidad en portafolio profesional.

---

## 2. Principios Rectores e Invariantes (Reglas de Auditoría)

1. **Frontera estricta entre lógica determinista e IA:**
   - **Código determinista (Python):** Plazos legales, detección de columnas PII, mapeo de controles técnicos, alertas de brechas de cumplimiento y cálculos de riesgo base. Todo debe ser reproducible, explicable y cubierto por tests unitarios.
   - **IA Local (Ollama):** Uso exclusivo para tareas de apoyo no decisorias (borradores de respuesta DSAR, resúmenes ejecutivos de informes técnicos del SOC). Nunca decide si procede notificar una brecha ni sustituye el criterio jurídico.
2. **Privacidad Local-First verificable:**
   - Procesamiento 100% local sin envío de expedientes ni contratos a APIs externas.
   - Cero telemetría en dependencias de backend y frontend.
   - Logs sanitizados: prohibido registrar PII (DNI, NIE, IBAN, correos, nombres reales) en texto plano en archivos de log o consola.
   - Revisión de dependencias (`Supply Chain Risk Auditor`) antes de cada release.
3. **Plazos condicionales y riesgo explicable:**
   - Ningún plazo legal (24h NIS2, 72h RGPD, 1 mes DSAR) se codifica como una constante ciega. Todo cómputo registra: *hecho causante / fecha de constancia*, *supuesto normativo aplicable*, *prórrogas o excepciones justificadas* y *responsable de validación*.
   - Cualquier evaluación de riesgo (referencia ENISA/AEPD) debe mostrar el desglose explícito de factores y exigir validación humana antes de emitirse como dictamen.
4. **Evidencia en tests, no en herramientas:**
   - Las skills y flujos de Antigravity aceleran la construcción, pero la calidad de cada release se valida exclusivamente mediante tests automatizados sobre reglas de negocio y evidencias exportables (JSON/PDF/Excel).
5. **Persistencia desacoplada:**
   - SQLite para la instancia local (`v1.0` a `v4.0`), accediendo siempre mediante capa de repositorio (`repository.py`) para permitir una futura migración a PostgreSQL multi-organización sin reescribir la lógica de dominio.
6. **Modo Demo precargado (*Seed Data*):**
   - La aplicación debe poder arrancarse en cualquier momento con datos 100% ficticios pero realistas (empresa española simulada) para demostraciones, QA y portafolio.

---

## 3. Hoja de Ruta Modular (4 Pilares Cerrados)

| Fase | Release | Módulo | Enfoque |
| :--- | :--- | :--- | :--- |
| **Fase 1** | `v1.0` | **RAT Vivo + Controles Art. 32 (ISO 27001 / ENS)** | Inventario de tratamientos vinculado a medidas técnicas y detección automática de brechas de control. |
| **Fase 2** | `v2.0` | **Detector de Shadow Data (CSV / Excel)** | Análisis seguro de muestras/esquemas de datos frente al RAT oficial para detectar tratamientos no declarados (con límites de tamaño y validación estricta de archivos). |
| **Fase 3** | `v3.0` | **Triaje Técnico-Legal SOC ↔ DPO (RGPD + NIS2)** | Traducción de tickets técnicos de incidentes a matriz de riesgo explicable ENISA/AEPD y control de relojes condicionales (24h CSIRT / 72h AEPD). |
| **Fase 4** | `v4.0` | **Gestor DSAR + Analítica Privacy Ops (KPIs)** | Tramitación de derechos ARSOPOL con control de plazos y analítica de cuellos de botella por departamento para reportes de dirección. |

*Nota sobre automatización de contenido:* En Fases 1 y 2 la difusión se realiza de forma semimanual (`Cap` + `LinkedIn Writing Skill`). El flujo automatizado (`Playwright + HyperFrames + ffmpeg-skill`) se incorporará solo cuando la interfaz y el Modo Demo sean estables.

---

## 4. Arquitectura de Carpetas

```text
dpo-ops-hub/
├── ARCHITECTURE.md          # Documento rector (este archivo)
├── AGENTS.md                # Reglas operativas para agentes en Antigravity
├── README.md                # Presentación, instalación y uso local
├── CHANGELOG.md             # Historial de versiones y releases
├── pyproject.toml           # Dependencias y configuración Python/Pytest/Ruff
├── .env.example             # Plantilla de configuración local segura
├── docs/
│   ├── specs/               # Especificación detallada por fase (1 archivo por módulo)
│   ├── adr/                 # Espacio reservado si los ADRs crecen
│   └── antigravity_workflow.md
├── backend/
│   ├── main.py              # Entrada FastAPI
│   ├── core/                # Núcleo compartido (DB, config, logs sin PII, Ollama, catálogo legal, exportadores)
│   └── modules/             # Dominios independientes
│       ├── rat_grc/         # Fase 1
│       ├── shadow_data/     # Fase 2
│       ├── incidents/       # Fase 3
│       └── dsar_ops/        # Fase 4
├── frontend/                # Interfaz web (tokens de diseño y UI limpia)
├── sample_data/             # Datos 100% ficticios para Modo Demo
├── scripts/                 # Scripts de seed demo y verificación local AI (llmfit/Ollama)
└── tests/                   # Tests unitarios (TDD para núcleo legal) e integración
```

---

## 5. Stack Técnico y Criterios de Diseño UI/UX

- **Backend:** Python 3.12+, FastAPI, Pydantic v2, SQLite (vía patrón repositorio), Pytest, Ruff.
- **IA Local:** Ollama (modelo ágil 4B–8B cuantizado seleccionado en setup mediante `llmfit`).
- **Frontend:** React + TypeScript + Tailwind CSS + `shadcn/ui` + `Phosphor Icons`.
- **Dirección Estética:**
  - Base inspirada en **Skymetrics / Mandate-Aviro** (paridad Claro/Oscuro, deltas semánticos limpios) con bordes finos de 1px tipo **Agenvolt** para la vista de triaje SOC–DPO.
  - **Paleta:** Blanco hueso (`#F7F6F2`) en modo claro; Negro asfalto (`#121316`) en modo oscuro.
  - **Tipografía:** Poppins / Josefin Sans + `tabular-nums` obligatorio en todos los contadores, plazos (24h/72h) y métricas.
  - **Regla anti-slop:** Cero emojis como iconos, cero gradientes morados genéricos, jerarquía clara y *skeleton loaders*.

---

## 6. Herramientas de Desarrollo en Antigravity

- **Planificación y revisión:** `/plan`, `/grill-me`, `/compact` + patrón en frío `@lector / @verificador / @auditor`.
- **Calidad y seguridad:** `TDD` (obligatorio en `rules.py`), `Antislop`, `Thermos`, `Playwright`, `GitHub MCP`, Pack Seguridad Antigravity (`StaticAnalysis`, `Supply Chain Risk Auditor`, `InsecureDefaults`).
- **Contexto normativo:** `NotebookLM MCP` conectado a fuentes oficiales (RGPD, LOPDGDD, Guías AEPD, ENS, NIS2), `Context7`, `MarkItDown` y `Graphify` / `Codebase Memory` (a partir de Fase 2).

---

## 7. Registro Breve de Decisiones (ADRs)

- **ADR-01 (Persistencia):** Se elige SQLite para `v1` local por simplicidad de despliegue y portafolio, encapsulado tras interfaces de repositorio para permitir migración a PostgreSQL sin afectar la lógica de dominio.
- **ADR-02 (IA Local):** Se descarta ejecutar modelos pesados con offloading a disco (`Magnitude`) dentro de la app para evitar latencia. Se usa `Ollama` (4B–8B) solo para asistencia textual y `llmfit` únicamente en fase de setup.
- **ADR-03 (Especificaciones por fase):** Para no sobrecargar el contexto del agente, los detalles de tablas, validaciones de archivos y criterios de cierre viven en `docs/specs/fase_X_*.md` y se redactan justo antes de iniciar cada fase.
