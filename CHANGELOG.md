# Changelog

Todos los cambios relevantes de este proyecto se documentan siguiendo [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [8.0.0] - 2026-12-26

### Added
- **Registro de Asesoramiento y Dictámenes del DPO — Art. 39.1.a RGPD (`backend/modules/dpo_opinions/`, `DpoOpinionsPanel.tsx`, `DpoOpinionModals.tsx`):**
  - Alta de dictámenes formales (`DIC-XXX`), registro de resolución de Dirección (`pending`, `accepted`, `partially_accepted`, `rejected_risk_assumed`), regla determinista de riesgo Alto/Crítico asumido por Dirección (`is_high_risk_assumed`) destacada en la tabla, el Pulso Ejecutivo y la Memoria Anual.
  - Exportación individual en PDF A4 firmado con huella SHA-256, exportación CSV e inclusión automática en el Dossier AEPD (`.zip`) bajo `08_Dictamenes_DPO/`.
  - Sellado en Libro Mayor SHA-256 (`opinion.created`, `opinion.decision_updated`) y referencias legales interactivas (`Art. 39.1.a RGPD`, `Art. 38.3 RGPD`).
- **Bóveda Local de Evidencias SHA-256 (`backend/modules/evidence_vault/`, `EvidenceVaultSection.tsx`, `EvidenceVaultPanel.tsx`):**
  - Custodia aislada por workspace en `data/workspaces/<workspace_id>/evidences/` (extensiones permitidas `.pdf`, `.png`, `.jpg`, `.jpeg`, `.docx`, `.txt`, `.json`; máximo 10 MB; saneo de nombre y bloqueo de *path traversal*).
  - Cálculo forense automático de SHA-256 en subida, sellado en Libro Mayor (`evidence.uploaded`, `evidence.deleted`), verificación individual y masiva contra disco (`verified` / `tampered` / `missing`).
  - Bloque reutilizable de evidencias adjuntas en los drawers de `RAT Vivo`, `Proveedores Art. 28`, `Incidentes SOC ↔ DPO` y `Dictámenes DPO`, más vista global en **Auditoría y Evidencias** e inclusión en Dossier AEPD (`.zip`) bajo `09_Boveda_Evidencias/` con hashes en `manifest.json`.
- **Memoria Anual del DPO — Art. 38.3 RGPD + Comparador de Auditorías Diff (`backend/modules/annual_report/`, `AnnualReportAndDiffSection.tsx`):**
  - Generador determinista en PDF A4 y Markdown con selector de rango de fechas (Últimos 12 meses / Año en curso / personalizado) cruzando los 5 pilares, Matriz Multinormativa, DSAR, incidentes SOC↔DPO, terceros/TIA, CAPA, formación Art. 39, dictámenes con riesgo asumido, bóveda de evidencias e integridad de la cadena SHA-256.
  - Snapshots ligeros sin PII (`audit_snapshots`) vinculados a `ledger_head_hash` al exportar Dossier `.zip` o Memoria Anual, con comparador visual **Diff** frente al estado en vivo.
- **Panel Multi-Workspace — Modo DPO Externo / Consultoría (`backend/core/consultancy.py`, `GET /api/v1/workspaces/overview`, `MultiWorkspacePanel.tsx`):**
  - Vista global consolidada accesible desde el botón globo en `TopBar` y `Ctrl + K`: cumplimiento global `%`, alertas críticas con desglose, estado de la cadena SHA-256, última exportación de Dossier AEPD y cambio de workspace en 1 clic hacia Pulso Ejecutivo.

## [7.2.0] - 2026-12-26

### Added
- **Productividad Operativa (`backend/modules/productivity/`):**
  - Asistente *Starter Kit* (`StarterKitModal.tsx`, 4 perfiles + 6 preguntas binarias → RAT Vivo + Retención Art. 32 + Proveedor no-EEE + CAPA, sellado `starter_kit.applied`).
  - Biblioteca local de plantillas 1 clic (`TemplateLibraryModal.tsx`): 5 RATs frecuentes y 5 proveedores frecuentes (Microsoft 365, Google Workspace, AWS, Mailchimp, Holded), sellado `template.cloned`.
  - Radar de Vencimientos a 30 días (`DeadlineRadarCard.tsx`) agregando DSAR, incidentes SOC↔DPO, retención Art. 32, formación Art. 39, revisiones Art. 28 y CAPA + exportación iCalendar RFC 5545 (`.ics`).
  - Importador CSV guiado (`CsvImportModal.tsx`, `csv_importer.py`) con autodetección de cabeceras, mapeo, validación parcial por fila y sellado SHA-256 (`csv_import.rat` / `csv_import.vendors`).
- **Generador determinista de respuestas DSAR (`backend/modules/dsar_ops/response_templates.py`, `DsarResponseModal.tsx`):**
  - 4 plantillas jurídicas deterministas (`ack`, `grant`, `extension_2m`, `partial_denial_block_art32`) con copia al portapapeles, descarga Markdown y PDF, y sellado `dsar.response_generated`.
- **Semáforo Pre-Inspección (`backend/core/pre_inspection.py`, `AuditEvidencesView.tsx`):**
  - 5 controles críticos en vivo sobre el Dossier AEPD (`.zip`) con enlaces directos a cada módulo.
- **Guías contextuales y correos Follow-up:**
  - Diccionario `frontend/src/data/alertGuides.ts` (9 alertas × 3 pasos) y `AlertGuidePopover.tsx` (modal centrado con cierre por `Escape` y clic exterior).
  - Generadores de emails de seguimiento en español sin PII (`frontend/src/utils/followupEmails.ts`) en Cuellos de botella, Proveedores Art. 28 y Formación Art. 39.

## [7.1.0] - 2026-12-26

### Added
- **Acceso protegido local (`backend/core/local_auth.py`, `backend/core/auth_router.py`, `AuthLockScreen.tsx`, `authClient.ts`):**
  - Configuración inicial de **contraseña maestra** o **llave local generada (`DL-XXXX-XXXX-XXXX-XXXX`)** almacenando únicamente hash `PBKDF2-HMAC-SHA256` (`310.000` iteraciones + sal aleatoria de 16 bytes en `.local_auth.db`).
  - Sesiones locales en memoria con expiración deslizante por inactividad (30 min por defecto), cookie `HttpOnly` + `Authorization: Bearer`, middleware global sobre `/api/v1/*` y bloqueo manual desde el `TopBar` y `Ctrl + K`.
- **Micro-interacciones y componentes reutilizables:**
  - `Skeleton.tsx` (`KpiSkeletonGrid`, `TableSkeleton`, `ViewSkeleton`) con transición suave `160 ms` al cambiar de módulo.
  - `AnimatedNumber.tsx` (`ease-out`, respetando `prefers-reduced-motion`) aplicado a `FineEstimatorPanel`, `ExecutivePulseView`, `KpiStrip` y `CrosswalkPanel`.
  - `Tooltip.tsx` personalizado (tooltips 1 palabra `Ver` / `Editar` / `Eliminar` en `RAT Vivo`).
  - Diccionario legal local `frontend/src/data/legalArticles.ts` y `<LegalArticleTag />` (RGPD, LOPDGDD, NIS2, ENS y EU AI Act) en Matriz Multinormativa, Privacy Gate, RAT Vivo y Proveedores.
- **UX adicional:**
  - Paleta de comandos rápida `CommandPalette.tsx` (`Ctrl + K` / `Cmd + K`) con navegación, búsqueda viva de registros (`RAT-*`, `VND-*`, `INC-*`, `DSAR-*`, `CAPA-*`) y acciones rápidas.
  - Contadores discretos en `SidebarNav.tsx` para alertas urgentes (`privacy_gate`, `dsar`, `incidents`, `capa`, `retention`).
  - Notificaciones `ToastContainer.tsx` abajo a la derecha, cabeceras fijas (`sticky top-0`) en tablas largas, estados vacíos guiados `EmptyState.tsx` y pill `ENTORNO DEMO` en `TopBar.tsx`.

### Fixed & Changed
- **Iconos `.png` y `.ico` transparentes:** eliminado el fondo sólido blanco/negro y borde exterior en `assets/dataledger-icon-{light,dark}.png`, `frontend/public/dataledger-icon-{light,dark}.png`, `assets/dataledger.ico` y `frontend/public/favicon.ico` (`alpha == 0` en esquinas y fondo).
- **Badge `Parcial` amarillo/ámbar** (corregida variable CSS `--warn` inexistente) en `CrosswalkPanel.tsx` y `Condicional` en `PrivacyGatePanel.tsx`, con alto contraste en claro y oscuro.
- **Borde de selección exacto en Mapa de Flujos (`DataLineageMap.tsx`):** anillo concéntrico `rx=6`/`rx=5` sin outline nativo ni recortes, más hover suave `.lineage-node`.

## [7.0.1] - 2026-12-25

### Changed
- **Contraste en modo oscuro (`TopBar.tsx`):** iconos de cambio de tema (`Sun`/`Moon`) y apagado (`Power`) reforzados con `weight="bold"`, `size={15}` y mayor contraste de borde/texto sobre fondo oscuro manteniendo `52px` en una sola fila.
- **Modularidad (< 500 líneas):**
  - Extraídos `CW-09..CW-16` y helpers compartidos a `backend/modules/crosswalk/ops_controls.py`.
  - Extraídos los modales de alta y decisión DPO a `frontend/src/components/PrivacyGateModals.tsx`.

## [7.0.0] - 2026-12-25

### Added
- **Privacy Gate (`Art. 25 RGPD` — `backend/modules/privacy_gate/`):**
  - Tabla `privacy_gate_assessments` registrada en `EXPECTED_SCHEMA_TABLES` e `init_all_module_schemas()`.
  - Motor determinista de 10 señales (`R-PG-01..07`, reutilizando `EEA_COUNTRY_CODES`), veredictos `fast_track_low_risk`, `conditional_approval_controls_required` y `hold_mandatory_assessments_before_launch`.
  - Provisión idempotente en 1 clic (`POST /api/v1/privacy-gate/assessments/{gate_id}/provision`) que genera borradores vinculados (`RAT-PG-*`, `VND-PG-*`, `RetentionSchedule` y `CAPA-*`), decisión DPO, exportación PDF y sellado SHA-256 (`privacy_gate.*`).
- **Estimador Determinista de Exposición Sancionadora (`CEPD 04/2022` — `backend/modules/fine_estimator/`):**
  - Tabla `fine_estimations` registrada en `EXPECTED_SCHEMA_TABLES` e `init_all_module_schemas()`.
  - Algoritmo oficial de 5 pasos (`R-FINE-01..05`): techos Art. 83.4 (10 M€ / 2 %) y Art. 83.5 (20 M€ / 4 %), 7 tramos de facturación oficiales, agravantes y atenuantes Art. 83.2 (suelo `0.25x`), pre-relleno contextual desde `INC-*` / `RAT-*`, PDF ejecutivo para Dirección/CFO y sellado SHA-256 (`fine_estimator.recorded`).
- **Matriz de Cobertura Multinormativa (`Compliance Crosswalk` — `backend/modules/crosswalk/`):**
  - Evaluador puro de solo lectura sobre 16 controles vivos (`CW-01`..`CW-16`) mapeados a `RGPD`, `LOPDGDD`, `NIS2`, `ENS` y `EU AI Act`.
  - Exportación `CSV` (BOM UTF-8 + sanitización de fórmulas) y `PDF`, integración de `framework_scores` y `privacy_gate_*` en `/api/v1/dsar/analytics` y carpeta `08_Matriz_Multinormativa/` (`crosswalk_multinormativo.pdf` + `crosswalk.csv`) en el Dossier AEPD `.zip`.
- **Frontend:**
  - Nuevas vistas bajo `Gobierno y Dirección`: `PrivacyGatePanel.tsx`, `FineEstimatorPanel.tsx` y `CrosswalkPanel.tsx`.
  - Botón compacto `Privacy Gate` en `TopBar.tsx` (1 sola fila `52px` a `1280×800`) y franja de madurez de los 5 marcos + contador de Privacy Gate pendientes en `ExecutivePulseView.tsx`.
  - Precarga demo en `scripts/seed_demo_data.py` (`PG-001` y `FINE-001`).

## [6.5.0] - 2026-12-25

### Added
- **Registro de Formación y Concienciación (`Art. 39.1.b RGPD` — `backend/modules/training/`):**
  - Tabla `training_sessions` (sin PII de asistentes) registrada en `EXPECTED_SCHEMA_TABLES` e `init_all_module_schemas()`.
  - Reglas deterministas `R-TRN-01..03` (`valid`, `renewal_due_soon`, `expired` y cobertura < 80%), exportación `CSV/PDF`, sellado SHA-256 (`training.*`), sugerencias `CAPA` y KPIs `training_expired_count` / `training_avg_completion_pct`.
  - Carpeta `07_Formacion_Art39/` (`formacion_concienciacion.pdf` + `formacion.csv`) añadida al Dossier AEPD `.zip`.
- **Exención por Cifrado (`Art. 34.3.a/b RGPD`) y Mapeo Sede AEPD (72h) / INCIBE-NIS2 (24h):**
  - `backend/modules/incidents/art34_exemption.py` (`R-EX34-01..04`), tabla append-only `incident_art34_exemptions`, decisión DPO, advertencia de disponibilidad y sección en PDF del incidente.
  - `backend/modules/incidents/notification_mapper.py` y `response_router.py`: 5 bloques Sede AEPD 72h + 4 bloques INCIBE/NIS2 24h en `JSON/MD/PDF` con sellado SHA-256.
- **Frontend:**
  - Nueva vista `Formación Art. 39` (`TrainingPanel.tsx`, `TrainingFormModal.tsx`) en `Auditoría y Evidencias`.
  - Pestañas `Exención Art. 34.3.a` (`IncidentArt34Section.tsx`) y `Sede AEPD / INCIBE 24h` (`IncidentNotificationBlocksSection.tsx`) en `IncidentDetailDrawer.tsx`.

## [6.4.0] - 2026-12-25

### Added
- **Calendario de Retención y Bloqueo (`Art. 32 LOPDGDD` — `backend/modules/retention/`):**
  - Tablas `retention_schedules` y `retention_certificates` (append-only, `RET-CERT-001..`) aisladas por workspace y registradas en `EXPECTED_SCHEMA_TABLES` e `init_all_module_schemas()`.
  - Reglas deterministas `R-RET-01..04` (`on_track`, `block_due_soon`, `block_overdue`, `deletion_due_soon`, `deletion_overdue`), actas oficiales en PDF, exportación CSV/PDF, sellado SHA-256 (`retention.*`), sugerencias `CAPA` y KPI `retention_overdue_count`.
  - Carpeta `06_Retencion_y_Bloqueo/` (`calendario_retencion.pdf` + `retencion.csv`) añadida al Dossier AEPD `.zip`.
- **Generador Documental Determinista sin IA (`backend/modules/docgen/`):**
  - Información por Capas (`GET /api/v1/docgen/rat/{id}/layered-notice?format=json|html|md|pdf`): 1.ª Capa Art. 11.2 LOPDGDD (HTML escapado sin `<script>`, bloques condicionales Art. 9.2 y Transferencias Internacionales/TIA) y 2.ª Capa Arts. 13/14 RGPD.
  - Borrador de Contrato DPA (`GET /api/v1/docgen/vendors/{id}/dpa-draft?format=json|md|pdf`) con cláusulas Art. 28.3, Art. 33.2, postura NIS2/TOMs y Anexo I de subencargados.
  - Cabecera *Human-in-the-loop* y sellado SHA-256 (`docgen.*`).
- **Frontend:**
  - Nueva vista `Retención y Bloqueo` (`RetentionPanel.tsx`, `RetentionModal.tsx`) en `Inventario y Flujos`.
  - Pestaña `Capas Art. 11` (`LayeredNoticeSection.tsx`) en `ActivityDetailDrawer` (7 tabs en 1 fila) y pestaña `Borrador DPA` (`VendorDpaDraftSection.tsx`) en `VendorDetailDrawer`.

## [6.3.0] - 2026-12-25

### Added
- **EIPD Completa (`Art. 35.7` y Consulta Previa `Art. 36 RGPD`):**
  - Nuevos módulos `backend/modules/rat_grc/dpia_full.py`, `dpia_full_rules.py` (`R-DPIA-FULL-01..04`), `risk_repository.py`, `risk_router.py` y `backend/core/pdf_risk_reports.py`.
  - Evaluación de riesgo inherente (`1..16`, máximo sobre confidencialidad, integridad y derechos/libertades), reducción determinista por controles de mitigación, detección automática de consulta previa Art. 36, decisión DPO, PDF individual, sellado SHA-256 (`dpia_full.*`) y sugerencia `CAPA`.
- **Test de Interés Legítimo — LIA (`Art. 6.1.f RGPD`):**
  - Nuevos módulos `lia.py` y `lia_rules.py` (`R-LIA-01..04`), detección automática de tratamientos Art. 6.1.f, PDF individual, sellado SHA-256 (`lia.*`) y sugerencia `CAPA` cuando falta LIA o falla.
- **Catálogo de TOMs (`Art. 32 / ENS`) y Postura de Seguridad de Proveedores (`NIS2 Art. 21.2.d`):**
  - Checklist de 8 controles técnicos + categoría ENS por tratamiento (`toms.py`, `toms_rules.py`, `R-TOM-01..03`).
  - Certificaciones ISO 27001 / ENS / SOC 2 Type II, caducidad, SSO/MFA y pentest 12m por encargado (`security_posture.py`, `security_rules.py`, `R-VND-SEC-01..03`).
  - 4 nuevas tablas registradas en `EXPECTED_SCHEMA_TABLES` e `init_all_module_schemas()`; `02_RAT_y_EIPD_AI_Act/riesgos_dpia_lia_toms.json` añadido al Dossier AEPD `.zip`.
- **Frontend:**
  - Nuevos paneles `DpiaFullSection.tsx` (matriz visual 4×4), `LiaAssessmentSection.tsx`, `TomsControlsSection.tsx` (6 tabs en `ActivityDetailDrawer.tsx`) y `VendorSecuritySection.tsx` (3 tabs en `VendorDetailDrawer.tsx`).
  - Badges compactos `Art. 36` y `LIA pend.` en `ActivitiesTable.tsx` y contadores en `ExecutivePulseView.tsx`.

## [6.2.0] - 2026-12-25

### Added
- **Libro Mayor Inmutable SHA-256 (`backend/core/audit_ledger.py`, `ledger_router.py`):**
  - Tabla append-only `audit_ledger_events` aislada por workspace (registrada en `EXPECTED_SCHEMA_TABLES` e `init_all_module_schemas()`).
  - Encadenamiento atómico con `BEGIN IMMEDIATE`, `GENESIS` inicial, `SHA-256` canónico y verificación secuencial `GET /api/v1/ledger/verify`.
  - Instrumentación automática en mutaciones de RAT, EIPD, EU AI Act, Proveedores, TIA, Incidentes, DSAR, CAPA, Workspaces y Dossier (sin PII real en `payload_summary`).
  - Exportación JSON y PDF (`GET /api/v1/ledger/export?format=json|pdf`).
- **Gestor de Planes de Acción / Remediación CAPA (`backend/modules/capa/`):**
  - Tabla `capa_actions` (`CAPA-001`, ...) con CRUD (`GET/POST /actions`, `PATCH /actions/{id}`), sugerencias deterministas deduplicadas (`GET /suggested`) y exportación CSV/PDF.
  - KPIs `capa_open_count` y `capa_overdue_count` integrados en `dsar_ops/analytics.py`, `ExecutivePulseView` y el informe ejecutivo PDF.
  - Botón **Crear CAPA** en los drawers de `RAT Vivo`, `Proveedores` e `Incidentes`.
- **Dossier de Inspección AEPD en 1 clic (`backend/core/dossier_exporter.py`, `dossier_router.py`):**
  - `POST /api/v1/dossier/export` sella primero `dossier.exported` en el Libro Mayor y empaqueta un `.zip` en memoria con 5 carpetas (PDF + CSV/JSON) y `manifest.json` con SHA-256 individual por archivo.
- **UI (`CapaPanel.tsx`, `CapaFormModal.tsx`, `AuditLedgerPanel.tsx`, `AuditEvidencesView.tsx`, `TopBar.tsx`):**
  - Vistas `Planes de Acción (CAPA)` y `Libro Mayor SHA-256` integradas en el Sidebar de 5 secciones.
  - Vista `Dossier AEPD & Backups` con checklist en vivo, estado de la cadena y botón de descarga `.zip`, más acceso rápido `Dossier .zip` en `TopBar`.

## [6.1.0] - 2026-12-25

### Added
- **Plantillas de Onboarding de Workspaces (`backend/core/workspace_templates.py`):**
  - `POST /api/v1/workspaces` acepta `template: "empty" | "spain_sme_baseline"` (por defecto `"empty"` para retrocompatibilidad total).
  - La plantilla **`spain_sme_baseline`** precarga 6 tratamientos RAT adaptados a España (`RRHH y Nóminas`, `Selección de Personal`, `Clientes y Facturación`, `Videovigilancia Art. 22 LOPDGDD`, `Comunicaciones Comerciales LSSI` y `Canal Ético / Informante Ley 2/2023`) y 2 encargados Art. 28 (`Asesoría Laboral Iberia S.L.` y `CloudCRM & Mailer Global Inc.` con subencargado `US`).
- **Rediseño de navegación a Sidebar Colapsable + TopBar (`AppShell.tsx`, `SidebarNav.tsx`, `TopBar.tsx`, `navigation.ts`):**
  - 5 secciones definitivas y 8 vistas (`Pulso Ejecutivo` como home, `RAT Vivo`, `Mapa de Flujos` independiente, `Shadow Data`, `Proveedores Art. 28`, `DSAR / ARSOPOL`, `SOC ↔ DPO`, `Centro de Evidencias`).
  - Sidebar `224 px` expandido / `64 px` colapsado (persistido en `localStorage`), TopBar `52 px` e icono reactivo de **DataLedger**.
- **Refactor de vistas:**
  - `Pulso Ejecutivo` extraído a `ExecutivePulseView.tsx` (tarjetas clicables + cuellos de botella) y `DsarPanel.tsx` dedicado exclusivamente a `DSAR / ARSOPOL`.
  - Nueva vista `AuditEvidencesView.tsx` (backup/restore SQLite, descargas PDF y espacio reservado para `v6.2.0`).
  - Drawer de `RAT Vivo` ampliado a `780 px` con pestañas `General Art. 30` | `Cribado EIPD (Art. 35)` | `EU AI Act (IA)`.
  - Selector de plantilla (`Workspace vacío` / `Plantilla España (6+2)`) en `WorkspaceSwitcher.tsx` (alineado a `right-0`).

## [6.0.1] - 2026-12-25

### Changed
- **Rebranding a `DataLedger` (*Local-First Privacy & GRC Suite*):**
  - Script reproducible `scripts/build_brand_icons.py` (Pillow) que limpia el fondo blanco exterior y genera `frontend/public/dataledger-icon-light.png` (`128×128`), `frontend/public/dataledger-icon-dark.png` (`128×128`), `frontend/public/favicon.ico` y `assets/dataledger.ico` (multi-tamaño `16/32/48/256`).
  - Frontend (`HeaderBar.tsx`, `index.html`, `DataLineageMap.tsx`): título y `<title>` actualizados a **DataLedger**, favicon `/favicon.ico` e icono reactivo al tema claro/oscuro manteniendo el header en 1 sola fila a `1280×800`.
  - Backend y PDF (`config.py`, `main.py`, `workspaces.py`, `pdf_exporter.py`): nombre de aplicación y cabecera/autor PDF actualizados a **DataLedger** con logotipo claro incrustado en cada página (sin romper `/api/v1/*` ni los workspaces SQLite).
  - Lanzadores (`start_dpo_hub.ps1`, `stop_dpo_hub.ps1`) y acceso directo de Escritorio actualizados a `DataLedger.lnk` con `assets/dataledger.ico`.

## [6.0.0] - 2026-12-25

### Added
- **Mapa Visual de Flujo de Datos (*Data Lineage / Data Map*):**
  - Nuevo módulo backend determinista `backend/modules/lineage/` (`models.py`, `builder.py`, `router.py`, `LINEAGE_RULES_VERSION = "1.0.0"`) y endpoint `GET /api/v1/lineage/graph` aislado por `WorkspaceManager`.
  - Grafo dirigido en 4 columnas (`RAT` → `Proveedores Art. 28` → `Subencargados` → `Jurisdicciones`), clasificación determinista de países (`eea`, `adequate_or_dpf`, `non_adequate_third_country`) y propagación de `risk_level` / `is_international_transfer`.
  - Nuevo componente React + SVG puro `frontend/src/components/DataLineageMap.tsx` (cero CDNs, cero librerías externas), selector segmentado **`Tabla | Mapa de Flujos`** dentro de `RAT Vivo` (**sin modificar `HeaderBar.tsx`**), filtros rápidos (`Todos`, `Solo con alertas`, `Transferencias fuera del EEE`, `Con IA / EIPD`), cálculo interactivo de *blast radius* y exportación local **`Descargar SVG`** con colores hex resueltos.

## [5.4.0] - 2026-12-25

### Added
- **Clasificación Determinista de Riesgo de IA (Reglamento UE de IA 2024/1689 + FRIA Art. 27):**
  - Modelos Pydantic v2 (`backend/modules/rat_grc/ai_act.py`) y motor puro (`backend/modules/rat_grc/ai_act_rules.py`, `AI_ACT_RULES_VERSION = "1.0.0"`): reglas `R-AIA-01..05` (`not_applicable`, prácticas prohibidas Art. 5, alto riesgo Anexo III con anulación de excepción Art. 6.3 por perfilado, FRIA Art. 27, transparencia Art. 50 y cruce con EIPD Art. 35 RGPD).
  - Tabla append-only `rat_ai_act_assessments` en `SQLiteRATRepository` (registrada en `WorkspaceManager` / backup-restore) y endpoints `POST /api/v1/rat/activities/{id}/ai-act`, `GET /ai-act` y `POST /ai-act/{assessment_id}/decision`.
  - Analítica ejecutiva (`rat_ai_act_prohibited`, `rat_ai_act_high_risk`, `rat_ai_act_fria_pending`), columna `EU AI Act` en el PDF del RAT y resumen en el PDF ejecutivo.
  - Seed idempotente `AIA-DEMO-RAT-001` sobre `RAT-001` (`TriajeClínico IA (Ficticio)`, alto riesgo + `fria_required = True`).
  - UI integrada en **`RAT Vivo`** (`AiActAssessmentSection.tsx`, 3.ª pestaña interna en `ActivityDetailDrawer.tsx`, columna `EIPD / IA` en `ActivitiesTable.tsx` y contador en `DsarPanel.tsx`) **sin modificar `HeaderBar.tsx`**.

## [5.3.0] - 2026-12-25

### Added
- **Evaluador Determinista de TIA (*Transfer Impact Assessment* — *Schrems II* / Recomendaciones CEPD 01/2020):**
  - Modelos y catálogo Art. 45 RGPD (`backend/modules/vendors/tia.py`): `ADEQUACY_COUNTRY_CODES` (14 jurisdicciones con decisión de adecuación UE vigente; `US` evaluado solo si `eu_us_dpf_certified = True`), medidas técnicas y contractuales suplementarias CEPD 01/2020 y decisión motivada del DPO (`>= 15` caracteres).
  - Motor determinista (`backend/modules/vendors/tia_rules.py`, `TIA_RULES_VERSION = "1.0.0"`): herencia automática de países de proveedor, ubicaciones y subencargados + cruce con `RAT-*` sensibles (Art. 9 / menores), y reglas `R-TIA-01..04` (`requires_human_review = True`).
  - Tabla append-only `vendor_tia_assessments` en `SQLiteVendorRepository` (registrada en `WorkspaceManager` / backup-restore) y endpoints `POST /api/v1/vendors/processors/{id}/tia`, `GET /tias` y `POST /tias/{tia_id}/decision`.
  - Analítica ejecutiva (`vendors_tia_high_risk`, `vendors_tia_blocked`), columna `TIA` en el PDF de Proveedores y resumen TIA en el PDF ejecutivo.
  - Seed idempotente `TIA-DEMO-VND-003` para `VND-003` (`US`, sin DPF, riesgo alto → `R-TIA-02`).
  - UI integrada en **`Proveedores`** (`VendorTiaSection.tsx`, pestañas internas en `VendorDetailDrawer.tsx`, badge compacto en `VendorsPanel.tsx` y contador en el Pulso Ejecutivo de `DsarPanel.tsx`) **sin modificar `HeaderBar.tsx`**.

## [5.2.0] - 2026-12-25

### Added
- **Exportación Ejecutiva a PDF local (`reportlab>=4.2.0,<5.0.0`, sin GTK/Cairo):**
  - Motor base `backend/core/pdf_exporter.py` fiel a `frontend/design_tokens.json` (`#121316`, `#5C6066`, `#E5E3DC`, `#F7F6F2`, cero emojis) con cabecera corporativa (`Workspace`, `rules_version`, fecha/hora UTC), pie con numeración **`Página X de Y`**, hash **`SHA-256`** y aviso *Human-in-the-loop*.
  - 5 informes PDF en `backend/core/pdf_reports.py`: RAT oficial Art. 30/32 + EIPD Art. 35 (`/api/v1/rat/export?format=pdf`), Registro de Encargados Art. 28 (`/api/v1/vendors/export?format=pdf`), Dossier individual SOC ↔ DPO (`/api/v1/incidents/tickets/{id}/export?format=pdf`), Expediente ARSOPOL + borrador determinista (`/api/v1/dsar/requests/{id}/export?format=pdf`) y Resumen Ejecutivo de los 5 pilares (`/api/v1/dsar/analytics/export?format=pdf`).
  - Frontend: menú desplegable compacto **`Exportar`** (`PDF (Ejecutivo)`, `CSV`, `Markdown`, `JSON`) en `HeaderBar.tsx` manteniendo `1280×800` en 1 sola fila sin scroll horizontal, y botón **`PDF`** en `VendorsPanel`, `DsarPanel`, `DsarDetailDrawer` e `IncidentDetailDrawer`.

## [5.1.0] - 2026-12-25

### Added
- **Cribado Determinista de EIPD / DPIA (Art. 35 RGPD, CEPD WP248 y lista AEPD):**
  - Modelos Pydantic v2 (`backend/modules/rat_grc/dpia.py`): `DPIAScreeningInput`, `DPIAMatchedCriterion`, `DPIAScreeningResult` (`requires_human_review = True`) y `DPIADecisionRequest` (exención motivada `>= 15` caracteres).
  - Motor determinista (`backend/modules/rat_grc/dpia_rules.py`, `DPIA_RULES_VERSION = "1.0.0"`): 9 criterios WP248 (`WP248-01..09`), 4 disparadores obligatorios de la lista AEPD (`AEPD-01..04`), herencia automática desde el RAT (`has_special_categories`, `involves_minors`, `international_transfers`) y reglas `R-DPIA-01..03`.
  - Tabla append-only `rat_dpia_screenings` en `SQLiteRATRepository` (incluida en `WorkspaceManager` / backup-restore) y endpoints `/api/v1/rat/activities/{id}/dpia-screening`, `/dpia-screenings` y `/dpia-screenings/{screening_id}/decision`.
  - Pulso Ejecutivo (`dsar_ops/analytics.py`) enriquecido con `rat_dpia_required` y `rat_dpia_pending_decisions`.
  - Seed idempotente en `scripts/seed_demo_data.py` (`RAT-001` requerida por `AEPD-04`, `RAT-002` no requerida, `RAT-003` sin cribado).
  - UI integrada en `RAT Vivo` **sin modificar el header (`57 px`, 1 sola fila en `1280×800`)**: columna compacta `EIPD`, componente `DpiaScreeningSection.tsx` dentro de `ActivityDetailDrawer.tsx` e indicador EIPD en `DsarPanel.tsx`.

## [5.0.0] - 2026-12-24

### Added
- **Módulo 5 — Registro de Encargados del Tratamiento y TPRM ligero (Art. 28 RGPD):**
  - Modelos Pydantic v2 (`backend/modules/vendors/models.py`): `VendorProcessor`, `SubprocessorItem`, `Art28Checklist`, `VendorAssessmentEvent` (append-only) y `VendorSignal` (`requires_human_review = True`).
  - Utilidad de calendario compartida `backend/core/dates.py` (`add_calendar_months`) reutilizada en `dsar_ops` y `vendors`.
  - Motor determinista `backend/modules/vendors/rules.py` (`VENDOR_RULES_VERSION = "1.0.0"`): reglas `R-VND-01..06` (DPA ausente/vencido, checklist Art. 28.3 y ventana de brechas `> 48h`, transferencias internacionales fuera de `EEA_COUNTRY_CODES` sin salvaguarda/TIA, evaluación periódica vencida, impacto en cascada sobre `RAT-*` Art. 9/menores y subencargados sin autorización Art. 28.2).
  - `SQLiteVendorRepository` integrado con `WorkspaceManager` (`vendor_processors` y `vendor_events` añadidos a `init_all_module_schemas` y validación de restore de backups), API `/api/v1/vendors/*` y exportadores `CSV` (BOM + `sanitize_csv_cell`), `Markdown` y `JSON`.
  - Analítica ejecutiva ampliada a **5 pilares** (`vendors_total`, `vendors_dpa_gaps`, `vendors_critical_signals`, `vendors_rat_impacted`) y 3 encargados ficticios en `sample_data/demo_vendors.json` (`VND-001..003`).
  - 5.ª pestaña **`Proveedores`** en `/frontend` (`VendorsPanel`, `VendorDetailDrawer`, `VendorFormModal`), Pulso Ejecutivo de 5 pilares en `DSAR & KPIs` y header mantenido en 1 sola fila a `1280px`.
- **Arranque silencioso sin consola y parada limpia:**
  - `start_dpo_hub.ps1` detecta si `:8000/health` ya responde (evita duplicar `uvicorn`), añade modo `-Background` con `.dpo_hub.pid` (en `.gitignore`), wrapper `start_dpo_hub.vbs` sin consola visible y script `stop_dpo_hub.ps1`.
  - Endpoint local `POST /api/v1/system/shutdown` (restringido a loopback) y botón discreto **Apagar servidor** (confirmación en 2 clics) en `WorkspaceSwitcher`.

## [4.1.0] - 2026-12-24

### Added
- **Modo aplicación única (1 clic + ventana de escritorio):**
  - FastAPI (`mount_spa` en `backend/main.py`) sirve `frontend/dist/` con fallback SPA en `http://127.0.0.1:8000` sin interceptar `/api`, `/health`, `/docs`, `/redoc` ni `/openapi.json` y bloqueando *path traversal*.
  - `resolveApiBaseUrl()` en `frontend/src/api/ratClient.ts` usa ruta relativa (`""`) en build de producción (`same-origin`) manteniendo `http://127.0.0.1:8000` en desarrollo y tests.
  - Lanzador Windows `start_dpo_hub.ps1` (solo loopback, auto-compilación opcional si falta `frontend/dist/`, ventana `--app=` en Edge/Chrome con fallback a navegador por defecto, espera en consola con `Ctrl+C` y parada limpia de `uvicorn` en `finally`).
- **Workspaces aislados (Clientes) + Backup/Restore SQLite:**
  - `backend/core/workspaces.py` (`WorkspaceManager`) gestiona bases de datos SQLite independientes en `data/workspaces/` (`data/` añadido a `.gitignore`) con validación estricta anti-*path traversal* (`^[a-z0-9][a-z0-9_-]{1,39}$` y bloqueo de nombres reservados Windows) y migración inicial automática desde `dpo_ops_demo.db` hacia `data/workspaces/demo.db`.
  - API `/api/v1/workspaces` (`GET ""`, `POST ""`, `POST /{name}/activate`, `GET /{name}/backup`, `POST /{name}/restore`) con backup consistente vía `sqlite3.Connection.backup()` y restore validando límite `<= 25 MB`, cabecera mágica `SQLite format 3\x00`, `PRAGMA integrity_check == "ok"` y presencia del esquema DPO.
  - Los 4 repositorios (`rat_grc`, `shadow_data`, `incidents`, `dsar_ops`) resuelven dinámicamente el workspace activo vía `Depends(get_workspace_manager)`.
  - Nuevo componente `WorkspaceSwitcher.tsx` integrado en `HeaderBar.tsx` (1 sola fila a `1280px` incluso en `RAT Vivo`).
- **Verificación IA local (Ollama):**
  - Comprobado `scripts/setup_local_ai.py`: `Ollama` no estaba corriendo en `http://127.0.0.1:11434` en este entorno (`llmfit` opcional no instalado). El flujo `LocalAIClient` + fallback determinista se verificó con tests unitarios mockeados. `.env.example` mantiene `OLLAMA_ENABLED="false"`.

## [4.0.1] - 2026-12-24

### Fixed
- Header en `RAT Vivo` compactado a una sola fila en `1280px`.
- Etiquetas en español y `whitespace-nowrap` en IDs `INC-*` de la pestaña `SOC ↔ DPO`.
- Borrador determinista DSAR 100% en español con test TDD.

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
