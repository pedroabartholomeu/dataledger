# DataLedger — Local-First Privacy & GRC Suite

Plataforma modular *local-first* que une la operativa diaria de una Oficina de Protección de Datos (DPO) con controles técnicos de ciberseguridad (ISO 27001 / ENS / NIS2) y analítica operativa.

## Principios del proyecto
- **Lógica legal determinista y auditable:** Las reglas de cumplimiento, plazos y brechas de control son código Python probado con tests unitarios, no cajas negras de IA.
- **IA Local opcional (Ollama):** Reservada exclusivamente para apoyo en redacción de borradores y resúmenes, garantizando que ningún documento salga del equipo.
- **Modo Demo inmediato:** Incluye un script de datos 100% ficticios para explorar el panel y las alertas sin datos reales.

## Hoja de Ruta
- [x] **Fase 1 (`v1.0`):** RAT Vivo + Mapeo de Controles Art. 32 (ISO 27001 / ENS) *(Completada)*
- [x] **Fase 2 (`v2.0`):** Detector de *Shadow Data* (CSV / Excel frente al RAT) *(Completada)*
- [x] **Fase 3 (`v3.0`):** Triaje Técnico-Legal SOC ↔ DPO (RGPD 72h + NIS2 24h + matriz ENISA/AEPD) *(Completada)*
- [x] **Fase 4 (`v4.0`):** Gestor DSAR (ARSOPOL) + Analítica de cuellos de botella y KPIs *(Completada)*
- [x] **Fase 5 (`v5.0`–`v5.4`):** Encargados Art. 28, Cribado EIPD (Art. 35), Exportación Ejecutiva PDF, Evaluador TIA (*Schrems II*) y Clasificación EU AI Act + FRIA (Art. 27) *(Completada)*
- [x] **Fase 6 (`v6.0`–`v6.5`):** Mapa Visual de Flujo de Datos (*Data Lineage*), rebranding **DataLedger**, Sidebar colapsable (5 secciones), Libro Mayor SHA-256, CAPA, Dossier AEPD `.zip`, EIPD completa, LIA, TOMs, NIS2, Retención Art. 32 LOPDGDD, DocGen determinista, Formación Art. 39.1.b, Exención Art. 34.3.a y Mapeo AEPD/INCIBE *(Completada)*
- [x] **Fase 7 (`v7.0`–`v7.2`):** Capa Estratégica de Dirección (Privacy Gate Art. 25, Simulador CEPD 04/2022, Matriz Multinormativa), bloqueo local PBKDF2, `Ctrl + K`, tooltips legales y Productividad Operativa (Starter Kits, plantillas, respuestas DSAR, Radar `.ics`, Semáforo Pre-Inspección) *(Completada)*
- [x] **Fase 8 (`v8.0`):** Gobernanza Senior, Bóveda de Evidencias SHA-256 y Modo Consultoría — Dictámenes DPO (Art. 39.1.a), Bóveda local verificable en disco (`09_Boveda_Evidencias/`), Memoria Anual del DPO (Art. 38.3) + Comparador *Diff* de snapshots y Panel Multi-Workspace para DPO externo *(Completada)*

## Inicio rápido en local

### Opción A — Modo aplicación única (1 clic, Windows)
```powershell
# Arranque silencioso sin consola (recomendado para acceso directo del Escritorio)
wscript.exe start_dpo_hub.vbs

# Arranque con consola visible (Ctrl+C para detener)
.\start_dpo_hub.ps1

# Parada limpia si arrancó en modo silencioso (o botón "Apagar servidor" en el selector de workspace)
.\stop_dpo_hub.ps1
```
Compila `frontend/dist/` si falta, precarga el workspace `demo` (`data/workspaces/demo.db`), arranca FastAPI solo en loopback `http://127.0.0.1:8000` y abre la aplicación en ventana independiente (Edge/Chrome `--app=`). Pulsa `Ctrl+C` en la consola para detener el servidor limpiamente.

### Workspaces aislados y Backups SQLite
- Cada cliente dispone de su propia base de datos SQLite en `data/workspaces/<slug>.db` (excluido de Git en `.gitignore`).
- Desde el selector de workspace del encabezado puedes cambiar de cliente, crear uno nuevo, descargar un backup consistente `.db` o restaurarlo (validando integridad y esquema).

### Opción B — Modo desarrollo (dos terminales)
```bash
# 1. Crear entorno virtual e instalar dependencias
python -m venv .venv
# En Windows:
.venv\Scripts\activate
# En Linux/macOS:
# source .venv/bin/activate

pip install -e ".[dev]"

# 2. Configurar entorno local
cp .env.example .env

# 3. (Opcional) Comprobar modelo local recomendado con llmfit y Ollama
python scripts/setup_local_ai.py

# 4. Cargar datos ficticios del Modo Demo
python scripts/seed_demo_data.py

# 5. Ejecutar tests unitarios
pytest

# 6. Arrancar el backend FastAPI
uvicorn backend.main:app --reload

# 7. Arrancar el frontend (en otra terminal)
cd frontend
npm install
npm run dev
# Abrir http://127.0.0.1:5173
```

## Documentación técnica
- `ARCHITECTURE.md`: Visión, invariantes de auditoría y arquitectura modular.
- `docs/specs/fase_1_rat.md`: Especificación detallada y criterios de cierre de la Fase 1.
- `docs/specs/fase_2_shadow_data.md`: Especificación detallada del Detector de *Shadow Data*.
- `docs/specs/fase_3_incidents.md`: Especificación detallada de Triaje Técnico-Legal SOC ↔ DPO.
- `docs/specs/fase_4_dsar_ops.md`: Especificación detallada del Gestor DSAR (ARSOPOL) y Analítica Privacy Ops.
- `docs/specs/fase_5_vendors.md`: Especificación detallada del Registro de Encargados Art. 28 RGPD y arranque silencioso.
- `docs/specs/v5_1_dpia_screening.md`: Especificación del Cribado Determinista EIPD / DPIA (Art. 35 RGPD, WP248 y AEPD).
- `docs/specs/v5_2_pdf_export.md`: Especificación de Exportación Ejecutiva a PDF local (`reportlab`).
- `docs/antigravity_workflow.md`: Flujo de trabajo con agentes y control de calidad.
