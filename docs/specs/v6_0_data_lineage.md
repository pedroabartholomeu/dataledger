# Especificación Técnica — Release `v6.0.0`: Mapa Visual de Flujo de Datos (*Data Lineage / Data Map*)

## 1. Objetivo
Incorporar un **Mapa Visual de Flujo de Datos** determinista, interactivo y 100% local (React + SVG puro, sin CDNs ni librerías gráficas externas) dentro de la pestaña `RAT Vivo` mediante un selector de vista **`Tabla | Mapa de Flujos`**, manteniendo intacto el `<header>` de 5 pestañas en una sola fila a `1280×800`.

## 2. Invariantes
- Construcción **100% determinista** en Python (`LINEAGE_RULES_VERSION = "1.0.0"`), reutilizando `EEA_COUNTRY_CODES`, `ADEQUACY_COUNTRY_CODES` y los motores de cumplimiento de `rat_grc` y `vendors`.
- `requires_human_review = True` en el grafo devuelto.
- Cero telemetría, cero CDNs, cero nuevas dependencias y cero PII real.
- Proyección de solo lectura aislada por `WorkspaceManager` (sin nuevas tablas SQLite).

## 3. Arquitectura del Grafo Dirigido (4 Columnas)
| Columna | Tipo (`node_type`) | ID | Metadatos clave |
| :--- | :--- | :--- | :--- |
| 1 | `rat` | `RAT-*` | `name`, `department`, `has_special_categories`, `involves_minors`, `dpia_outcome`, `dpia_decision`, `ai_act_risk_tier`, `fria_required`, `open_signals_count` |
| 2 | `vendor` | `VND-*` | `name`, `service_category`, `dpa_status`, `tia_outcome`, `tia_dpo_decision`, `criticality`, `country`, `open_signals_count` |
| 3 | `subprocessor` | `SUB-{vendor_id}-{idx:02d}` | `name`, `country`, `purpose`, `vendor_id` |
| 4 | `country` | `COUNTRY-{ISO2}` | `country_code`, `tier` (`eea` \| `adequate_or_dpf` \| `non_adequate_third_country`) |

### Clasificación de Jurisdicciones
- `eea`: código incluido en `EEA_COUNTRY_CODES`.
- `adequate_or_dpf`: código en `ADEQUACY_COUNTRY_CODES`, o `US` únicamente cuando **todos** los proveedores que referencian `US` tienen último TIA con `eu_us_dpf_certified = True`.
- `non_adequate_third_country`: resto de jurisdicciones fuera del EEE.

### Aristas y Propagación de Riesgo
- Relaciones: `uses_processor` (`RAT → VND`), `delegates_subprocessor` (`VND → SUB`), `processes_in_country` (`SUB → COUNTRY` y `VND → COUNTRY`).
- `is_international_transfer = True` cuando el destino o país del nodo es distinto del EEE.
- `risk_level` propagado: `max(source.risk_level, target.risk_level)` con orden `low < medium < high < critical`.

## 4. Interacción Frontend y *Blast Radius*
- Selector segmentado compacto **`Tabla | Mapa de Flujos`** debajo de `KpiStrip` en `RAT Vivo`.
- Filtros rápidos: **`Todos`**, **`Solo con alertas`**, **`Transferencias fuera del EEE`**, **`Con IA / EIPD`**.
- Al hacer clic en cualquier nodo, recorrido BFS aguas arriba y aguas abajo para resaltar su cadena conectada (*blast radius*), atenuar el resto y mostrar la tarjeta inferior de impacto con `RAT-*` afectados, proveedores/países y alertas agregadas.
- Exportación local **`Descargar SVG`** con colores hex resueltos (sin variables `var(--`).

## 5. Endpoint
- `GET /api/v1/lineage/graph` — devuelve el sobre de auditoría (`module = "lineage"`, `rules_version = "1.0.0"`, `deterministic_engine = True`, `data = LineageGraph`).

## 6. Checklist de Cierre
- [ ] Especificación `docs/specs/v6_0_data_lineage.md` creada y commiteada en `feat/v6.0-data-lineage`.
- [ ] Modelos `backend/modules/lineage/models.py`, constructor `builder.py` y `router.py` implementados con TDD y registrados en `backend/main.py`.
- [ ] Frontend `lineageClient.ts`, `lineageGraph.ts`, `DataLineageMap.tsx` y selector `Tabla | Mapa de Flujos` en `App.tsx` sin modificar `HeaderBar.tsx`.
- [ ] Tests backend (`pytest`, `ruff check .`) y frontend (`npm test`, `npm run typecheck`, `npm run build`, `npm audit`) en verde.
- [ ] Revisión visual `1280×800` sobre `http://127.0.0.1:8000` completada sin errores.
- [ ] Bump a `6.0.0`, `CHANGELOG.md`, `README.md`, `PROJECT_STATUS.md`, merge `--no-ff` a `main` y tag `v6.0.0`.
