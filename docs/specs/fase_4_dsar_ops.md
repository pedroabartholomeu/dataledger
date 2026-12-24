# Especificación Fase 4 (`v4.0`): Gestor DSAR (ARSOPOL) + Analítica Privacy Ops (KPIs)

## 1. Objetivo del Módulo
Construir el cuarto y último pilar de **DPO Ops Hub**: un **Gestor de Derechos ARSOPOL (Art. 15–22 RGPD)** combinado con un motor determinista de **Analítica Privacy Ops (KPIs y cuellos de botella por departamento)** para reportes ejecutivos de Dirección.

El módulo unifica la trazabilidad transversal de las 4 fases (`RAT Vivo`, `Shadow Data`, `SOC ↔ DPO` y `DSAR`) sin perder privacidad local-first ni determinismo jurídico.

---

## 2. Invariantes Jurídico-Técnicas
1. **Cero plazos ciegos (Art. 12.3 RGPD):**
   - El plazo base es **1 mes natural** desde `received_at` (cómputo por calendario exacto usando el último día válido del mes siguiente, no "30 días ciegos").
   - La **prórroga de hasta +2 meses** (`extended_due_date`) solo es válida si existe justificación (`extension_reason`) y aviso formal al solicitante **dentro del primer mes** (`extension_notified_at <= base_due_date`).
2. **Minimización y cero PII en logs/analítica:**
   - Las solicitudes se identifican mediante referencia seudonimizada (`requester_ref`, ej. `"TIT-2026-0041"`).
   - Prohibido almacenar o loguear DNI, correos o nombres reales en `dsar_ops`, métricas agregadas o exportaciones ejecutivas.
3. **Analítica 100% determinista:**
   - Todos los KPIs (cumplimiento SLA, tiempo medio de respuesta, tasa de prórroga, cuellos de botella por departamento y pulso ejecutivo transversal de las 4 fases) se calculan en Python determinista puro (`analytics.py`).
4. **Frontera estricta con IA local:**
   - `LocalAIClient` (Ollama loopback `127.0.0.1`) solo puede redactar borradores de contestación si `OLLAMA_ENABLED=true`. Siempre dispone de fallback determinista estructurado y `requires_human_review = True`.
5. **Cero dependencias nuevas** en backend y frontend.

---

## 3. Modelo de Datos (`backend/modules/dsar_ops/models.py`)

### Enums
- **`DSARRightType`**: `access`, `rectification`, `erasure`, `restriction`, `portability`, `objection`, `automated_decision`.
- **`DSARStatus`**: `received`, `identity_check`, `in_progress`, `extended`, `responded`, `refused`, `closed`.
- **`IdentityStatus`**: `not_required`, `pending`, `verified`, `failed`.

### `DSARRequest`
- `request_id`: `str` (ej. `"DSAR-001"`).
- `requester_ref`: `str` (referencia seudonimizada sin PII).
- `right_type`: `DSARRightType`.
- `department_assigned`: `str` (ej. `"Dirección Médica"`, `"Recursos Humanos"`, `"Marketing"`).
- `channel`: `"email" | "web_form" | "postal" | "in_person"`.
- `received_at`: `date`.
- `identity_status`: `IdentityStatus`.
- `identity_verified_at`: `date | None`.
- `status`: `DSARStatus`.
- `extended`: `bool`.
- `extension_notified_at`: `date | None`.
- `extension_reason`: `str | None`.
- `responded_at`: `date | None`.
- `refusal_basis`: `str | None` (Art. 12.5 / Art. 17.3 RGPD si `status == "refused"`).
- `linked_rat_ids`: `list[str]`.
- `lodge_lock_art32_lopdgdd`: `bool` (bloqueo legal en supresiones con plazo de conservación obligatorio).
- `summary_note`: `str` (sin PII individual).
- `rules_version`: `str`.

### `DSARDeadlineEvaluation`
- `base_due_date`: `date` (`received_at + 1 mes` natural).
- `effective_due_date`: `date` (`+2 meses` adicionales si `extended=True` y prórroga válida; si es irregular mantiene alerta `R-DSAR-02`).
- `days_elapsed`: `int`.
- `days_remaining`: `int | None` (negativo si vencida).
- `sla_status`: `"on_track" | "due_soon" | "overdue" | "met" | "breached"`.
- `extension_valid`: `bool | None`.
- `legal_basis_note`: `str`.

### `DSARRuleAlert`
- `rule_triggered`: `"R-DSAR-01" | "R-DSAR-02" | "R-DSAR-03" | "R-DSAR-04" | "R-DSAR-05"`.
- `severity`: `"critical" | "high" | "medium"`.
- `legal_ref`: `str`.
- `explanation`: `str`.
- `requires_human_review`: Siempre `True`.

### `DSAREventRecord` (append-only)
- `event_id`: `str`.
- `request_id`: `str`.
- `event_at_utc`: `datetime`.
- `actor`: `str`.
- `action`: `str` (ej. `"identity_verified"`, `"extended_art12_3"`, `"responded"`, `"rat_lock_applied"`).
- `note`: `str` (mín. `10` caracteres).

### `DepartmentBottleneckMetric` y `PrivacyOpsExecutiveKPIs`
- Por departamento: `department`, `total_requests`, `open_requests`, `overdue_count`, `extended_count`, `avg_resolution_days`, `sla_compliance_pct`, `is_bottleneck` (`overdue_count > 0` o `avg_resolution_days > 20`).
- Pulso ejecutivo transversal (4 fases):
  - `rat_total_activities`, `rat_critical_findings`, `rat_validated_pct`
  - `shadow_total_scans`, `shadow_critical_findings`, `shadow_pending_dispositions`
  - `incidents_total_tickets`, `incidents_urgent_clocks`, `incidents_high_risk`
  - `dsar_total_requests`, `dsar_open_requests`, `dsar_overdue_count`, `dsar_sla_compliance_pct`, `dsar_avg_resolution_days`, `dsar_extension_rate_pct`
  - `department_bottlenecks`: `list[DepartmentBottleneckMetric]`.

---

## 4. Reglas Deterministas (`backend/modules/dsar_ops/rules.py`)
1. **`R-DSAR-01` (Plazo SLA Art. 12.3 RGPD):** abierta con `days_remaining < 0` → `overdue` (`critical`); abierta con `0 <= days_remaining <= 5` → `due_soon` (`high`); cerrada/respondida después del `effective_due_date` → `breached` (`high`).
2. **`R-DSAR-02` (Prórroga irregular Art. 12.3 RGPD):** si `extended = True` y falta `extension_notified_at`, o `extension_notified_at > base_due_date`, o `extension_reason` tiene `< 15` caracteres → `high`.
3. **`R-DSAR-03` (Verificación de identidad estancada Art. 12.6 RGPD):** si `identity_status == "pending"` y `days_elapsed > 10` (solicitud abierta) → `medium`.
4. **`R-DSAR-04` (Denegación sin base legal):** si `status == "refused"` y falta `refusal_basis` → `high` (Art. 12.5 / Art. 17.3 RGPD).
5. **`R-DSAR-05` (Cruce RAT y bloqueo Art. 32 LOPDGDD):** verifica `linked_rat_ids` en `RATRepository` (alerta `medium` si algún ID no existe) y advierte obligación de **bloqueo Art. 32 LOPDGDD** cuando `right_type == "erasure"` sobre un tratamiento con plazo de conservación legal y `lodge_lock_art32_lopdgdd == False`.

---

## 5. Arquitectura, API, Persistencia, Demo y Frontend

### Endpoints (`/api/v1/dsar`)
- `POST /requests`: alta o actualización de solicitud ARSOPOL.
- `GET /requests`: listado evaluado con `deadline` y `alerts`.
- `GET /requests/{request_id}`: detalle completo + historial `events` (`404` si no existe).
- `DELETE /requests/{request_id}`: borrado en cascada (`404` si no existe).
- `POST /requests/{request_id}/events`: registra hito append-only (`201`).
- `POST /requests/{request_id}/draft-response`: borrador de contestación vía `LocalAIClient` (solo loopback) con fallback determinista.
- `GET /requests/{request_id}/export?format=json|csv|markdown`: evidencia auditable con mitigación *CSV Formula Injection*.
- `GET /analytics`: `PrivacyOpsExecutiveKPIs` (pulso transversal de las 4 fases + cuellos de botella por departamento).
- `GET /analytics/export?format=json|csv|markdown`: informe ejecutivo de Dirección listo para comité.

### Persistencia desacoplada (`backend/modules/dsar_ops/repository.py`)
- `DSARRepository(ABC)` + `SQLiteDSARRepository` (`dsar_requests` + `dsar_events` con `ON DELETE CASCADE`).
- `/analytics` consume `RATRepository`, `ShadowDataRepository` e `IncidentRepository` vía inyección `Depends` (cero SQL cruzado).

### Datos ficticios (`sample_data/demo_dsar.json`)
1. `DSAR-001`: Acceso (`access`) en `Dirección Médica` vinculado a `RAT-001` (en plazo).
2. `DSAR-002`: Supresión (`erasure`) en `Recursos Humanos` vinculado a `RAT-002` (prórroga válida Art. 12.3 + bloqueo Art. 32 LOPDGDD).
3. `DSAR-003`: Oposición (`objection`) en `Marketing` vinculado a `RAT-003` (SLA vencido → cuello de botella).
4. `DSAR-004`: Portabilidad (`portability`) en `Dirección Médica` (respondida en plazo).

### Frontend (`/frontend`)
- Cuarta pestaña **`DSAR & KPIs`** en `HeaderBar.tsx` respetando `design_tokens.json` (`tabular-nums`, `@phosphor-icons/react`, cero emojis, cero dependencias npm nuevas).
- Subvista **Resumen Ejecutivo Privacy Ops** (4 KPIs transversales de las 4 fases + tabla de cuellos de botella por departamento + descarga de informe `CSV`/`MD`/`JSON`).
- Subvista **Cola ARSOPOL** (tabla con filtros por derecho/estado, drawer de detalle/eventos/borrador de contestación y modal de alta/edición).

---

## 6. Criterios de Cierre de la Release `v4.0`
- [ ] Cómputo de calendario (1 mes natural / prórroga 2 meses Art. 12.3) y reglas `R-DSAR-01`..`R-DSAR-05` cubiertos con TDD en `tests/`.
- [ ] Motor determinista de analítica transversal (`analytics.py`) y cuellos de botella por departamento probados con tests unitarios.
- [ ] API `/api/v1/dsar/*` (CRUD, eventos append-only, borrador determinista, exportaciones seguras y `/analytics`) probada con `TestClient`.
- [ ] Datos ficticios `sample_data/demo_dsar.json` integrados en `scripts/seed_demo_data.py` y verificados E2E.
- [ ] Cuarta pestaña `DSAR & KPIs` en `/frontend` verificada con `vitest`, `tsc --noEmit`, `vite build` y `npm audit` (**0 vulnerabilities**).
- [ ] `pytest`, `ruff check .`, actualización de `CHANGELOG.md`, `README.md`, merge a `main` y tag `v4.0.0`.
