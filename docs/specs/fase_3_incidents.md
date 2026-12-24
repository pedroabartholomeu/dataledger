# Especificación Fase 3 (`v3.0`): Triaje Técnico-Legal SOC ↔ DPO (RGPD + NIS2)

## 1. Objetivo del Módulo
Construir un **módulo local-first de triaje técnico-legal de incidentes** que traduzca tickets técnicos del SOC (evaluados sobre la **tríada CIA**: Confidencialidad, Integridad y Disponibilidad) a:
- Una **matriz de riesgo explicable ENISA / AEPD** con desglose auditable de factores.
- **Relojes normativos condicionales** para **NIS2 / CSIRT** (**24h** alerta temprana y **72h** notificación) y **RGPD** (**72h** AEPD Art. 33, comunicación a interesados Art. 34 y documentación interna Art. 33.5).
- Un **cruce automático con el RAT oficial (`rat_grc`)** para señalar controles Art. 32 ausentes en los tratamientos afectados.

---

## 2. Invariantes Jurídico-Técnicas (Reglas de Auditoría)
1. **Cero plazos ciegos:** ningún plazo (`24h`/`72h`) se calcula como constante desconectada del hecho causante. Cada `RegulatoryDeadline` registra obligatoriamente:
   - `trigger_event` (hecho causante concreto),
   - `trigger_timestamp_utc` (fecha/hora UTC de constancia formal),
   - `applicability_reason` (supuesto normativo aplicable),
   - `extension_or_exception_note` (ej. entrega por fases Art. 33.4 RGPD o exención candidata Art. 34.3),
   - `requires_human_validation = True`.
   Si no existe constancia formal (`trigger_timestamp_utc = None`), el reloj permanece en **`pending_awareness`** y **nunca** sustituye silenciosamente por `detected_at_utc`.
2. **Riesgo explicable ENISA / AEPD (determinista):**
   - Fórmula base determinista: **`Score = DPC * EI + CB`**, donde:
     - **`DPC`** (*Data Processing Context*, `1.0`–`4.0`): sensibilidad de los datos (identificativos, financieros, Art. 9, menores).
     - **`EI`** (*Ease of Identification*, `0.25`–`1.0`): facilidad de identificación de los afectados.
     - **`CB`** (*Circumstances of Breach*, `0.0`–`1.5`): tríada CIA afectada, intencionalidad maliciosa, estado del cifrado en reposo y recuperación de copias.
   - Umbrales: **`low`** (`< 2.0`), **`medium`** (`2.0`–`2.99`), **`high`** (`3.0`–`3.99`), **`very_high`** (`>= 4.0`).
   - Cada cálculo devuelve `factor_explanations` explicando cada componente numérico.
3. **Frontera estricta entre lógica determinista e IA:**
   - El cálculo de riesgo, la aplicabilidad normativa y los relojes se implementan en Python determinista puro (`risk.py` y `rules.py`).
   - `LocalAIClient` (Ollama loopback `127.0.0.1`) queda reservado exclusivamente para borradores opcionales de resumen ejecutivo cuando `OLLAMA_ENABLED=true`, con fallback determinista cuando está desactivada.
4. **Cero PII individual:** los tickets almacenan únicamente conteos agregados (`estimated_affected_subjects`), categorías de datos y metadatos técnicos. Prohibido almacenar DNI, correos o nombres de afectados individuales en SQLite o logs.
5. **Cero dependencias nuevas requeridas** en backend ni frontend.

---

## 3. Modelo de Datos (`backend/modules/incidents/models.py`)

### `CIABreachImpact`
- `confidentiality`: `bool`
- `integrity`: `bool`
- `availability`: `bool`
- `encryption_at_rest_intact`: `bool` (clave no comprometida)
- `backup_recovery_verified`: `bool`

### `ENISARiskBreakdown`
- `dpc_score`: `float` (`1.0`–`4.0`)
- `ei_score`: `float` (`0.25`–`1.0`)
- `cb_score`: `float` (`0.0`–`1.5`)
- `total_score`: `float`
- `risk_level`: `"low" | "medium" | "high" | "very_high"`
- `factor_explanations`: `list[str]`
- `methodology_ref`: `"ENISA Recommendations for a methodology of the assessment of severity of personal data breaches (v1.0) / Guía AEPD"`

### `RegulatoryDeadline`
- `clock_id`: `"NIS2-24H" | "NIS2-72H" | "RGPD-72H" | "RGPD-ART34" | "RGPD-ART33-5"`
- `regime`: `"NIS2" | "RGPD"`
- `obligation_name`: Nombre claro de la obligación.
- `applies`: `bool`
- `applicability_reason`: Justificación determinista.
- `trigger_event`: Descripción exacta del hecho causante.
- `trigger_timestamp_utc`: `datetime | None`
- `due_at_utc`: `datetime | None`
- `remaining_hours`: `float | None` (negativo si vencido)
- `status`: `"not_applicable" | "pending_awareness" | "active" | "due_soon" | "overdue" | "submitted" | "exempted"`
- `extension_or_exception_note`: `str | None`
- `requires_human_validation`: Siempre `True`.

### `IncidentDecisionRecord` (append-only)
- `decision_id`: `str`
- `incident_id`: `str`
- `decided_at_utc`: `datetime`
- `decided_by`: `str`
- `role`: `"DPO" | "CISO" | "Joint_SOC_DPO"`
- `notify_aepd`: `bool`
- `notify_csirt_nis2`: `bool`
- `notify_data_subjects`: `bool`
- `phased_delivery_art33_4`: `bool`
- `rationale`: `str` (mín. `15` caracteres)
- `rules_version`: `str`

### `SecurityIncidentTicket`
- `incident_id`: `str`
- `title`: `str`
- `source_system`: `str` (ej. `"SIEM"`, `"EDR"`, `"SOC-Ticket"`)
- `detected_at_utc`: `datetime` (detección técnica inicial)
- `controller_awareness_at_utc`: `datetime | None` (constancia formal RGPD Art. 33)
- `nis2_significant_awareness_at_utc`: `datetime | None` (constancia de incidente significativo NIS2)
- `entity_in_nis2_scope`: `bool`
- `is_significant_service_disruption`: `bool`
- `affects_personal_data`: `bool`
- `linked_rat_ids`: `list[str]`
- `affected_data_categories`: `list[str]`
- `has_special_categories_art9`: `bool`
- `involves_minors`: `bool`
- `involves_financial_data`: `bool`
- `estimated_affected_subjects`: `int` (`>= 0`)
- `cia_impact`: `CIABreachImpact`
- `malicious_intent`: `bool`
- `containment_status`: `"investigating" | "contained" | "eradicated" | "closed"`
- `technical_summary`: `str` (sin PII individual)
- `rules_version`: `str`

---

## 4. Reglas Deterministas (`backend/modules/incidents/rules.py`)
1. **`R-INC-01` (Alerta temprana NIS2 — 24h CSIRT):** aplica solo si `entity_in_nis2_scope = True` y `is_significant_service_disruption = True`. Cuenta `24h` desde `nis2_significant_awareness_at_utc` (`pending_awareness` si es `None`; `due_soon` si `< 6h`; `overdue` si `< 0h`).
2. **`R-INC-02` (Notificación incidente NIS2 — 72h CSIRT):** mismas condiciones NIS2; cuenta `72h` desde `nis2_significant_awareness_at_utc` (`due_soon` si `< 12h`).
3. **`R-INC-03` (Notificación AEPD — 72h Art. 33 RGPD):** aplica si `affects_personal_data = True` y `risk_level != "low"`. Cuenta `72h` desde `controller_awareness_at_utc` (`pending_awareness` si es `None`; `due_soon` si `< 12h`; `overdue` si `< 0h`).
4. **`R-INC-04` (Comunicación a interesados — Art. 34 RGPD):** aplica si `affects_personal_data = True` y `risk_level in {"high", "very_high"}`. Si la brecha es solo de confidencialidad y `encryption_at_rest_intact = True`, marca `status = "exempted"` con nota de **exención candidata Art. 34.3** pendiente de validación humana.
5. **`R-INC-05` (Cruce con controles Art. 32 del RAT):** evalúa `linked_rat_ids` contra `RATRepository` e informa de cualquier brecha `R-RAT-03` / `R-RAT-04` abierta en los tratamientos afectados.
6. **`R-INC-06` (Registro interno obligatorio Art. 33.5 RGPD):** aplica a **toda** brecha con `affects_personal_data = True`, incluso si `risk_level == "low"` y no procede notificar a la AEPD.

---

## 5. Arquitectura, API, Persistencia, Demo y Frontend

### Endpoints (`/api/v1/incidents`)
- `POST /tickets`: registra o actualiza ticket y devuelve evaluación ENISA/AEPD + relojes + cruce RAT.
- `GET /tickets`: listado evaluado con resumen de relojes activos/vencidos.
- `GET /tickets/{incident_id}`: detalle completo + historial `decisions` (`404` si no existe).
- `DELETE /tickets/{incident_id}`: elimina ticket y decisiones en cascada (`404` si no existe).
- `POST /tickets/{incident_id}/decisions`: añade `IncidentDecisionRecord` append-only (`201`).
- `GET /tickets/{incident_id}/export?format=json|csv|markdown`: evidencia auditable con mitigación *CSV Formula Injection*.
- `POST /tickets/{incident_id}/draft-summary`: borrador de resumen ejecutivo vía `LocalAIClient` (solo loopback; si Ollama está desactivado devuelve borrador determinista estructurado).

### Persistencia desacoplada (`backend/modules/incidents/repository.py`)
- `IncidentRepository(ABC)` + `SQLiteIncidentRepository` (`incidents_tickets` y `incidents_decisions` append-only con `FOREIGN KEY ... ON DELETE CASCADE`).
- Reutiliza `get_connection()` y `resolve_sqlite_target()` sin SQL cruzado hacia `rat_grc`.

### Datos ficticios (`sample_data/demo_incidents.json`)
1. **`INC-001` (Ransomware + exfiltración `RAT-001`):** Art. 9 + NIS2, relojes `24h` y `72h` activos.
2. **`INC-002` (Fuga de copia cifrada `RAT-002`):** confidencialidad con `encryption_at_rest_intact = True` → exención candidata Art. 34.3.
3. **`INC-003` (Alerta SIEM en investigación):** sin constancia formal aún (`controller_awareness_at_utc = None`) → `pending_awareness`.

### Frontend (`/frontend`)
- Tercera pestaña **`SOC ↔ DPO`** en `HeaderBar.tsx` respetando `frontend/design_tokens.json` (blanco hueso / negro asfalto, bordes finos `1px` estilo *Agenvolt*, `tabular-nums` en relojes `24h`/`72h` y scores, `@phosphor-icons/react`, cero emojis).
- Vista principal con 4 KPIs (`Tickets activos`, `Relojes < 12h / vencidos`, `Riesgo alto/muy alto`, `Sin constancia formal`), formulario de alta de ticket y tabla priorizada por urgencia de reloj.
- Drawer lateral con desglose numérico **ENISA/AEPD (`DPC * EI + CB`)**, tarjetas de relojes condicionales (`24h`/`72h`/Art. 34/Art. 33.5), cruce Art. 32 del RAT, exportación `CSV`/`MD`/`JSON`, botón de borrador ejecutivo opcional y registro append-only de decisiones SOC/DPO.

---

## 6. Criterios de Cierre de la Release `v3.0`
- [x] Cálculo determinista ENISA/AEPD (`risk.py`) y relojes condicionales (`rules.py`) cubiertos con TDD en `tests/`.
- [x] Verificación de que **ningún reloj inventa `controller_awareness_at_utc`** cuando es `None` (`pending_awareness`).
- [x] CRUD SQLite, decisiones append-only, cruce RAT y exportación segura (JSON/CSV/Markdown) probados con `TestClient`.
- [x] Datos ficticios `sample_data/demo_incidents.json` y verificación E2E backend + frontend (`INC-001`, `INC-002`, `INC-003`).
- [x] Tercera pestaña `SOC ↔ DPO` en `/frontend` con `vitest`, `tsc --noEmit`, `vite build` y `npm audit` (**0 vulnerabilities**).
- [x] `pytest` (**60 passed**), `ruff check .`, actualización de `CHANGELOG.md`, merge a `main` y tag `v3.0.0`.
