<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/dataledger-icon-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="assets/dataledger-icon-light.png" />
  <img alt="Logotipo de DataLedger" src="assets/dataledger-icon-light.png" width="84" />
</picture>

# DataLedger — Local-First Privacy & GRC Suite

Plataforma modular *local-first* y 100 % determinista para la operativa diaria de una Oficina de Protección de Datos (DPO) con enfoque en privacidad, ciberseguridad (GRC) y trazabilidad verificable.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![SQLite](https://img.shields.io/badge/SQLite-Local--First-003B57?style=flat-square&logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-4B5563?style=flat-square)

</div>

---

## Demo visual

![DataLedger Demo](docs/screenshots/demo.gif)

[Ver vídeo demo completo en 1080p (~88 s, modo claro, con música instrumental libre de derechos)](docs/media/dataledger_demo_75s.mp4)

---

## Principios de diseño

- **100 % determinista (cero IA en decisiones):** Los plazos legales (24 h NIS2, 72 h RGPD, 1 mes DSAR), la detección de PII, las alertas de controles técnicos (Art. 32 / ISO 27001 / ENS), el cálculo de exposición sancionadora CEPD 04/2022 y el cribado EIPD/TIA/AI Act se ejecutan en código Python auditable y cubierto por tests unitarios.
- **Local-First verificable:** Ejecución exclusiva en loopback (`127.0.0.1`), cero telemetría y cero envío de expedientes a APIs externas. El registrador sanitizado (`backend/core/logging_config.py`) impide escribir PII en logs.
- **Libro Mayor SHA-256 (Art. 5.2 RGPD):** Las mutaciones relevantes se encadenan de forma atómica (`audit_ledger_events`, desde `GENESIS`) permitiendo detectar cualquier alteración posterior.
- **Acceso protegido local:** Configuración de contraseña maestra o llave local (`DL-XXXX-XXXX-XXXX-XXXX`) almacenada únicamente como hash `PBKDF2-HMAC-SHA256` (`310.000` iteraciones + sal aleatoria de 16 bytes) con sesiones en memoria y expiración por inactividad.
- **Supervisión humana obligatoria:** Los borradores documentales, dictámenes y señales de cumplimiento asisten al criterio jurídico del DPO y nunca sustituyen su validación formal.

---

## Arquitectura

```mermaid
flowchart LR
    UI["Frontend<br/>React 19 · TypeScript · Tailwind"]
    API["API REST Protegida<br/>FastAPI · Middleware PBKDF2-SHA256"]
    ENG["Motor Determinista Python<br/>Reglas legales · Plazos · Scoring"]
    REPO["Capa de Repositorio<br/>Desacoplada por dominio"]
    DB["SQLite por Workspace<br/>data/workspaces/&lt;slug&gt;.db"]
    LEDGER["Libro Mayor SHA-256<br/>audit_ledger_events (append-only)"]
    VAULT["Bóveda Local de Evidencias<br/>evidences/ + SHA-256 en disco"]
    EXP["Exportación Verificable<br/>Dossier AEPD .zip · Memoria Anual PDF"]

    UI -->|"HTTP JSON / Cookie HttpOnly"| API
    API --> ENG
    ENG --> REPO
    REPO --> DB
    REPO --> LEDGER
    API --> VAULT
    DB --> EXP
    LEDGER --> EXP
    VAULT --> EXP
```

La IA local opcional con Ollama (`OLLAMA_ENABLED="false"` por defecto) está restringida a hosts loopback y se reserva exclusivamente para borradores de apoyo no decisorios.

---

## Mapa de módulos

Organización fiel a los 5 bloques del *Sidebar* de la aplicación:

| Bloque | Módulos incluidos |
| :--- | :--- |
| **Gobierno y Dirección** | **Pulso Ejecutivo** (5 pilares + Radar de vencimientos `.ics`), **Dictámenes DPO (Art. 39.1.a)** con detección determinista de riesgo Alto/Crítico asumido por Dirección y PDF firmado, **Privacy Gate (Art. 25 RGPD)** con provisión en 1 clic, **Simulador CEPD 04/2022** (techos Art. 83.4/83.5 y 7 tramos oficiales), **Matriz Multinormativa** (16 controles cruzando RGPD, LOPDGDD, NIS2, ENS y EU AI Act) y acceso a **Vista Multi-Empresa** (modo DPO externo / consultoría). |
| **Inventario y Flujos** | **RAT Vivo (Art. 30/32)** con EIPD completa (Art. 35/36), Test LIA (Art. 6.1.f), catálogo de TOMs/ENS, EU AI Act + FRIA (Art. 27) y capas Art. 11 LOPDGDD; **Mapa de Flujos** (*Data Lineage* SVG con análisis de *blast radius*); **Shadow Data** (escaneo seguro de CSV/Excel frente al RAT); **Retención y Bloqueo** (Art. 32 LOPDGDD con actas PDF). |
| **Terceros y Transferencias** | **Proveedores Art. 28** con estado de DPA, borrador contractual determinista, evaluador **TIA (*Schrems II*)** y postura de seguridad **NIS2** (ISO 27001 / ENS / SOC 2 / MFA / pentest). |
| **Operaciones y Derechos** | **DSAR / ARSOPOL** con relojes condicionales (1 mes / prórroga 2 meses), plantillas deterministas de respuesta (incl. deber de bloqueo Art. 32 LOPDGDD) y analítica de cuellos de botella; **SOC ↔ DPO** con matriz ENISA/AEPD, relojes 24 h NIS2 / 72 h RGPD, exención Art. 34.3.a y mapeo Sede AEPD/INCIBE; **Planes de Acción (CAPA)** con sugerencias deduplicadas. |
| **Auditoría y Evidencias** | **Libro Mayor SHA-256** con verificación secuencial y exportación PDF/JSON; **Bóveda de Evidencias SHA-256** aislada por workspace con verificación individual y masiva en disco; **Formación Art. 39.1.b**; **Dossier AEPD & Backups** con Semáforo Pre-Inspección, paquete `.zip` firmado (`01_`–`09_` + `manifest.json`), **Memoria Anual del DPO (Art. 38.3)** en PDF/Markdown y **Comparador Histórico (*Diff*)** de snapshots. |

---

## Galería de capturas

| Pulso Ejecutivo | Mapa de Flujos (*Data Lineage*) |
| :---: | :---: |
| ![Pulso Ejecutivo](docs/screenshots/pulso_ejecutivo.png) | ![Mapa de Flujos](docs/screenshots/mapa_flujos.png) |
| **Libro Mayor SHA-256** | **Dossier AEPD & Backups** |
| ![Libro Mayor SHA-256](docs/screenshots/libro_mayor.png) | ![Dossier AEPD](docs/screenshots/dossier_aepd.png) |

---

## Stack técnico

- **Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic v2, SQLite (por workspace), `openpyxl`, `python-multipart`, `reportlab`, `httpx`.
- **Calidad y pruebas backend:** `pytest`, `ruff`.
- **Frontend:** React 19, TypeScript 5.7, Vite 6, Tailwind CSS 4, `@phosphor-icons/react`, `@fontsource/poppins`, `@fontsource/josefin-sans`, Vitest.
- **Integridad:** `PBKDF2-HMAC-SHA256` (autenticación local) y cadena `SHA-256` (Libro Mayor, Bóveda y manifiesto del Dossier).

---

## Instalación y ejecución local

### 1. Clonado y entorno virtual

```bash
git clone https://github.com/pedroabartholomeu/dataledger.git
cd dataledger

python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -e ".[dev]"
cp .env.example .env
```

Las dependencias Python están declaradas en `pyproject.toml` (no requiere `requirements.txt`).

### 2. Datos de demostración y tests

```bash
# Cargar workspace demo con datos 100 % ficticios
python scripts/seed_demo_data.py

# Ejecutar suite de pruebas backend
pytest

# (Opcional) Comprobar estilo y lint
ruff check .
```

### 3. Modo desarrollo (backend + frontend)

```bash
# Terminal 1 — Backend FastAPI (loopback local)
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2 — Frontend Vite
cd frontend
npm install
npm run dev
# Abrir http://127.0.0.1:5173
```

Para ejecutar los tests y la verificación de tipos del frontend:

```bash
cd frontend
npm run typecheck
npm test
npm run build
```

### 4. Lanzador de escritorio en Windows (1 clic)

```powershell
# Arranque silencioso sin consola (recomendado para acceso directo)
wscript.exe start_dpo_hub.vbs

# Arranque con consola visible (Ctrl+C para detener)
.\start_dpo_hub.ps1

# Parada limpia cuando se inició en segundo plano
.\stop_dpo_hub.ps1
```

El lanzador compila `frontend/dist/` si falta, inicializa `data/workspaces/demo.db` si no existe, arranca FastAPI en `http://127.0.0.1:8000` y abre la interfaz en ventana independiente de Edge o Chrome (`--app=`).

### 5. IA local opcional (Ollama)

```bash
python scripts/setup_local_ai.py
```

---

## Aviso legal y Licencia

DataLedger es una herramienta técnica de apoyo operativo y gobernanza. Los resultados, evaluaciones de riesgo, estimaciones sancionadoras y borradores documentales generados por la plataforma **no constituyen asesoramiento jurídico** y requieren revisión y validación humana por parte del Delegado de Protección de Datos o del equipo legal competente.

- Seguridad y reporte de vulnerabilidades: [SECURITY.md](SECURITY.md)
- Historial de cambios: [CHANGELOG.md](CHANGELOG.md)
- Arquitectura e invariantes de auditoría: [ARCHITECTURE.md](ARCHITECTURE.md)
- Licencia: [MIT License](LICENSE)
