# Especificación `v5.2.0` — Exportación Ejecutiva a PDF (`reportlab`)

## 1. Objetivo
Añadir exportación local a **PDF** maquetado para Dirección, clientes o la AEPD en los **5 pilares** y el **cribado EIPD (Art. 35 RGPD)** sin dependencias nativas GTK/Cairo en Windows, manteniendo 100% de ejecución local, determinismo e integridad verificable.

---

## 2. Dependencia y Motor Base (`backend/core/pdf_exporter.py`)
- **Dependencia:** `reportlab>=4.2.0,<5.0.0` (BSD License, Python puro en Windows).
- **Estética (`frontend/design_tokens.json`):** tinta `#121316`, texto secundario `#5C6066`, bordes `#E5E3DC`, superficie `#F7F6F2`, semánticos `#16A34A` / `#D97706` / `#DC2626`, cero emojis.
- **Cabecera corporativa (en todas las páginas):** `DPO Ops Hub · Workspace: <nombre>`, `Reglas v<version> · <fecha/hora UTC>`.
- **Pie de página (en todas las páginas):** aviso *Human-in-the-loop* (`Requiere validacion humana (DPO/CISO)`), hash `SHA-256` del contenido JSON canónico y numeración **`Página X de Y`** (`NumberedCanvas`).
- **Sanitización XML/WinAnsi:** `safe_pdf_text()` normaliza símbolos no WinAnsi (`↔` → `<->`, comillas tipográficas, guiones largos) y escapa `<`, `>`, `&` preservando tildes y `ñ`/`ü`/`¿`/`¡`.

---

## 3. Los 5 Informes PDF (`backend/core/pdf_reports.py`)
1. **`GET /api/v1/rat/export?format=pdf`** (`rat_art30_export.pdf`): Registro Art. 30, señales Art. 32 y estado del cribado EIPD Art. 35.
2. **`GET /api/v1/vendors/export?format=pdf`** (`encargados_art28.pdf`): Encargados Art. 28, país, DPA, subencargados, transferencias/TIA, `RAT-*` vinculados y señales `R-VND-*`.
3. **`GET /api/v1/incidents/tickets/{id}/export?format=pdf`** (`incident_{id}.pdf`): Dossier individual SOC ↔ DPO con scoring ENISA/AEPD, relojes condicionales (24h/72h), cruce RAT y decisiones append-only.
4. **`GET /api/v1/dsar/requests/{id}/export?format=pdf`** (`dsar_{id}.pdf`): Ficha seudonimizada ARSOPOL, SLA Art. 12.3, alertas, eventos append-only y borrador determinista de contestación.
5. **`GET /api/v1/dsar/analytics/export?format=pdf`** (`privacy_ops_analytics.pdf`): Resumen ejecutivo de los 5 pilares, EIPD requeridas/pendientes, proveedores críticos y cuellos de botella por departamento.

---

## 4. Frontend y Restricción de `1280×800`
- `ExportFormat = "csv" | "markdown" | "json" | "pdf"`.
- `HeaderBar.tsx`: reemplaza `CSV | MD | JSON` inline por menú desplegable compacto **`Exportar`** (`PDF (Ejecutivo)`, `CSV`, `Markdown`, `JSON`), manteniendo `<header>` en **1 sola fila (`57 px`, cero scroll horizontal)** a `1280×800`.
- Botón **`PDF`** añadido en `VendorsPanel.tsx`, `DsarPanel.tsx`, `DsarDetailDrawer.tsx` e `IncidentDetailDrawer.tsx`.

---

## 5. Criterios de Cierre de la Release `v5.2.0`
- [x] `reportlab>=4.2.0,<5.0.0` añadido a `pyproject.toml` e instalado en `.venv`.
- [x] `tests/test_pdf_export.py` verifica los 5 endpoints PDF (`200`, `application/pdf`, `%PDF-`, tildes/XML, aislamiento por workspace y `404`).
- [x] Menú `Exportar` compacto y botones `PDF` integrados y probados en `vitest`, `tsc --noEmit`, `vite build` y `npm audit` (**0 vulnerabilities**).
- [x] Revisión visual `1280×800` en `http://127.0.0.1:8000` (header en 1 fila, menú `Exportar`, HTTP `200 application/pdf` al descargar PDF).
- [x] `pytest`, `ruff check .`, `CHANGELOG.md`, `README.md`, `PROJECT_STATUS.md`, merge `--no-ff` a `main` y tag `v5.2.0`.
