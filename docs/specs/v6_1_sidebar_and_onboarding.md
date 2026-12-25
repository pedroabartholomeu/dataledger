# Especificación Técnica — Release `v6.1.0`: Sidebar Colapsable, Refactor de Vistas y Plantillas de Onboarding

## 1. Objetivo
Reestructurar la navegación de **DataLedger** hacia un **Sidebar izquierdo colapsable** + **TopBar ultralimpia (`52 px`)**, desacoplar **`Pulso Ejecutivo`** y **`DSAR / ARSOPOL`**, promover **`Mapa de Flujos`** a vista propia de ancho completo, ampliar el drawer de **`RAT Vivo`** (`780 px`) y añadir plantillas deterministas de onboarding al crear workspaces (`empty` | `spain_sme_baseline`).

## 2. Arquitectura de Navegación (5 Secciones / 8 Vistas)
| Sección | Vista (`AppViewId`) | Etiqueta |
| :--- | :--- | :--- |
| **Gobierno y Dirección** | `pulse` *(home)* | Pulso Ejecutivo |
| **Inventario y Flujos** | `rat` | RAT Vivo (Art. 30) |
| **Inventario y Flujos** | `lineage` | Mapa de Flujos |
| **Inventario y Flujos** | `shadow` | Shadow Data |
| **Terceros y Transferencias** | `vendors` | Proveedores Art. 28 |
| **Operaciones y Derechos** | `dsar` | DSAR / ARSOPOL |
| **Operaciones y Derechos** | `incidents` | SOC ↔ DPO |
| **Auditoría y Evidencias** | `audit` | Centro de Evidencias |

- **Sidebar:** `224 px` expandido / `64 px` colapsado (con `title` tooltips), estado persistido en `localStorage` (`dataledger-sidebar-collapsed`). Icono reactivo de **DataLedger** en el encabezado.
- **TopBar (`52 px`):** breadcrumb de sección + título de vista, acciones contextuales (`Exportar` / `Nuevo ...`), `WorkspaceSwitcher` (`right-0`), tema claro/oscuro y apagado seguro local.
- **Drawer RAT Vivo:** ancho ampliado a `780 px` con pestañas `General Art. 30` | `Cribado EIPD (Art. 35)` | `EU AI Act (IA)`.

## 3. Plantillas Deterministas de Workspace
Endpoint `POST /api/v1/workspaces` acepta `template: "empty" | "spain_sme_baseline"` (`"empty"` por defecto para retrocompatibilidad total):

- **`empty`:** workspace limpio (`0` RAT, `0` proveedores).
- **`spain_sme_baseline` (Pyme España — RGPD / LOPDGDD / Ley 2/2023 / LSSI):**
  - **6 tratamientos RAT (`RAT-BASE-01..06`):** RRHH y Nóminas, Selección de Personal, Clientes y Facturación, Videovigilancia (Art. 22 LOPDGDD), Comunicaciones Comerciales (LSSI) y Canal Ético / Informante (Ley 2/2023).
  - **2 proveedores Art. 28 (`VND-BASE-01..02`):** Asesoría Laboral Iberia S.L. (`ES`, DPA firmado) y CloudCRM & Mailer Global Inc. (`US` + subencargado `US`, transferencia internacional en negociación).

## 4. Checklist de Cierre
- [x] Especificación `docs/specs/v6_1_sidebar_and_onboarding.md` creada y commiteada en `feat/v6.1-sidebar-onboarding`.
- [x] `backend/core/workspace_templates.py` e integración en `workspaces.py` / `workspaces_router.py` implementados con TDD (`tests/test_workspace_templates.py`).
- [x] `SidebarNav.tsx`, `TopBar.tsx`, `AppShell.tsx`, `ExecutivePulseView.tsx`, `AuditEvidencesView.tsx`, `DsarPanel.tsx` desacoplado, `ActivityDetailDrawer.tsx` (`780 px`), `WorkspaceSwitcher.tsx` con selector de plantilla y eliminación de `HeaderBar.tsx`.
- [x] Tests backend (`pytest`, `ruff check .`) y frontend (`npm test`, `npm run typecheck`, `npm run build`, `npm audit`) en verde.
- [x] Revisión visual `1280×800` (claro/oscuro, sidebar abierto/colapsado, `WorkspaceSwitcher`, `Mapa de Flujos`, `DSAR`, `RAT Vivo` drawer y `Centro de Evidencias`).
- [x] Bump a `6.1.0`, `CHANGELOG.md`, `README.md`, `PROJECT_STATUS.md`, merge `--no-ff` a `main` y tag `v6.1.0`.
