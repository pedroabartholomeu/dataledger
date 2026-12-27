<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/dataledger-icon-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="assets/dataledger-icon-light.png" />
  <img alt="Logotipo de DataLedger" src="assets/dataledger-icon-light.png" width="84" />
</picture>

# DataLedger — Local-First Privacy & GRC Suite

Suite modular local-first y determinista para la operativa diaria de una Oficina de Protección de Datos (DPO), orientada a cumplimiento normativo, ciberseguridad (GRC) y trazabilidad verificable.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![SQLite](https://img.shields.io/badge/SQLite-Local--First-003B57?style=flat-square&logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-4B5563?style=flat-square)

</div>

## Demo visual

![DataLedger Demo](docs/screenshots/demo.gif)

<!-- Arrastrar aquí dataledger_demo_75s.mp4 desde el editor web de GitHub -->

## Principios de diseño

- **Motor 100 % determinista:** Los plazos legales (24 h NIS2, 72 h RGPD, 1 mes DSAR), la detección de PII, las alertas de controles técnicos (Art. 32 / ISO 27001 / ENS), el cálculo orientativo de exposición sancionadora (CEPD 04/2022) y el cribado EIPD/TIA/AI Act se ejecutan en código Python auditable y cubierto por tests unitarios, sin IA generativa.
- **Local-First verificable:** Ejecución exclusiva en loopback (`127.0.0.1`), sin telemetría ni envío de expedientes a APIs externas. El registrador sanitizado (`backend/core/logging_config.py`) impide volcar PII en logs.
- **Libro Mayor SHA-256 (Art. 5.2 RGPD):** Las mutaciones relevantes se encadenan de forma atómica en `audit_ledger_events` desde el bloque génesis, permitiendo detectar cualquier alteración posterior.
- **Acceso protegido local:** Contraseña maestra o llave local (`DL-XXXX-XXXX-XXXX-XXXX`) almacenada únicamente como hash PBKDF2-HMAC-SHA256 (310.000 iteraciones y sal aleatoria de 16 bytes), con sesiones en memoria y expiración por inactividad.
- **Supervisión humana obligatoria:** Los borradores documentales, dictámenes y señales de cumplimiento asisten al criterio jurídico del DPO y nunca sustituyen su validación formal.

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

## Mapa de módulos

La interfaz se organiza en cinco bloques funcionales:

| Bloque | Módulos incluidos |
| :--- | :--- |
| Gobierno y Dirección | Pulso Ejecutivo (5 pilares y Radar de vencimientos en formato .ics); Dictámenes DPO (Art. 39.1.a) con detección de riesgo Alto/Crítico asumido por Dirección y PDF firmado; Privacy Gate (Art. 25 RGPD) con provisión en un clic; Simulador CEPD 04/2022 (techos Art. 83.4/83.5 y 7 tramos oficiales); Matriz Multinormativa (16 controles cruzando RGPD, LOPDGDD, NIS2, ENS y EU AI Act); Vista Multi-Empresa para DPO externo o consultoría. |
| Inventario y Flujos | RAT Vivo (Art. 30/32) con EIPD completa (Art. 35/36), Test LIA (Art. 6.1.f), catálogo de TOMs/ENS, EU AI Act + FRIA (Art. 27) y capas Art. 11 LOPDGDD; Mapa de Flujos (linaje de datos en SVG con análisis de impacto); Shadow Data (escaneo de CSV/Excel frente al RAT); Retención y Bloqueo (Art. 32 LOPDGDD con actas PDF). |
| Terceros y Transferencias | Proveedores Art. 28 con seguimiento de DPA, borrador contractual determinista, evaluador TIA (Schrems II) y postura de seguridad NIS2 (ISO 27001, ENS, SOC 2, MFA y pentest). |
| Operaciones y Derechos | DSAR / ARSOPOL con relojes condicionales (1 mes y prórroga de 2 meses), plantillas deterministas de respuesta (incluido deber de bloqueo Art. 32 LOPDGDD) y analítica de cuellos de botella; SOC ↔ DPO con matriz ENISA/AEPD, relojes 24 h NIS2 / 72 h RGPD, exención Art. 34.3.a y mapeo Sede AEPD/INCIBE; Planes de Acción (CAPA) con sugerencias deduplicadas. |
| Auditoría y Evidencias | Libro Mayor SHA-256 con verificación secuencial y exportación PDF/JSON; Bóveda de Evidencias SHA-256 aislada por workspace con verificación individual y masiva en disco; Formación Art. 39.1.b; Dossier AEPD y Backups con Semáforo Pre-Inspección y paquete .zip firmado (01_ a 09_ junto a `manifest.json`); Memoria Anual del DPO (Art. 38.3) en PDF/Markdown; Comparador Histórico (Diff) de snapshots. |

## Galería de capturas

| Pulso Ejecutivo | Mapa de Flujos |
| :---: | :---: |
| ![Pulso Ejecutivo](docs/screenshots/pulso_ejecutivo.png) | ![Mapa de Flujos](docs/screenshots/mapa_flujos.png) |
| **Libro Mayor SHA-256** | **Dossier AEPD & Backups** |
| ![Libro Mayor SHA-256](docs/screenshots/libro_mayor.png) | ![Dossier AEPD](docs/screenshots/dossier_aepd.png) |

## Stack técnico

- **Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic v2, SQLite (por workspace), openpyxl, python-multipart, reportlab y httpx.
- **Calidad y pruebas:** pytest, ruff y Vitest.
- **Frontend:** React 19, TypeScript 5.7, Vite 6, Tailwind CSS 4, Phosphor Icons y fuentes locales Poppins / Josefin Sans.
- **Integridad:** PBKDF2-HMAC-SHA256 para autenticación local y cadena SHA-256 en Libro Mayor, Bóveda y manifiesto del Dossier.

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

Las dependencias Python se gestionan en `pyproject.toml`.

### 2. Datos de demostración y tests

```bash
# Cargar workspace demo con datos ficticios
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

Para verificación de tipos, tests y compilación del frontend:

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

El lanzador compila `frontend/dist/` si falta, inicializa `data/workspaces/demo.db` si no existe, levanta FastAPI en `http://127.0.0.1:8000` y abre la aplicación en una ventana independiente de Edge o Chrome (`--app=`).

## Aviso legal y Licencia

DataLedger es una herramienta técnica de apoyo operativo y gobernanza. Los resultados, evaluaciones de riesgo, estimaciones sancionadoras y borradores documentales generados por la plataforma no constituyen asesoramiento jurídico y requieren revisión y validación humana por parte del Delegado de Protección de Datos o del equipo legal competente.

- Seguridad y reporte de vulnerabilidades: [SECURITY.md](SECURITY.md)
- Arquitectura e invariantes de auditoría: [ARCHITECTURE.md](ARCHITECTURE.md)
- Licencia: [MIT License](LICENSE)