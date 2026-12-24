# Especificación `v5.1.0` — Cribado Determinista de EIPD / DPIA (Art. 35 RGPD)

## 1. Objetivo
Integrar un motor determinista de cribado previo de **Evaluación de Impacto relativa a la Protección de Datos (EIPD / DPIA)** conforme al **Art. 35 RGPD**, las directrices **CEPD WP248** y los supuestos obligatorios de la **lista AEPD**, directamente dentro del módulo `rat_grc` (sin añadir una 6.ª pestaña al header para preservar la fila única a `1280×800`).

---

## 2. Invariantes
1. **Determinismo legal puro:** La evaluación `R-DPIA-01..03` se ejecuta en Python puro (`backend/modules/rat_grc/dpia_rules.py`). Prohibido delegar el veredicto a IA.
2. **Revisión humana obligatoria:** Todo resultado lleva `requires_human_review = True`.
3. **Persistencia append-only por workspace:** Tabla `rat_dpia_screenings` con `FOREIGN KEY(activity_id) REFERENCES rat_activities(id) ON DELETE CASCADE` dentro de `SQLiteRATRepository` y validada en `WorkspaceManager` (`EXPECTED_SCHEMA_TABLES`).
4. **Cero falsos positivos en nóminas ordinarias:** `WP248-04` hereda `has_special_categories` (Art. 9 RGPD) o biometría/genética, no `involves_financial_data`.

---

## 3. Criterios CEPD WP248 (9) y Disparadores AEPD (4)

| Código | Criterio | Fuente |
| :--- | :--- | :--- |
| `WP248-01` | Evaluación o puntuación (*scoring* / perfilado) | `evaluation_or_scoring` |
| `WP248-02` | Decisiones automatizadas con efectos jurídicos o similares | `automated_decision_legal_effect` |
| `WP248-03` | Observación sistemática (incluida geolocalización) | `systematic_monitoring` o `geolocation_tracking` |
| `WP248-04` | Datos sensibles o muy personales (Art. 9 / biométricos / genéticos) | `activity.has_special_categories` o `biometric_or_genetic_identification` |
| `WP248-05` | Tratamiento de datos a gran escala | `large_scale` |
| `WP248-06` | Asociación o combinación de conjuntos de datos | `dataset_matching_or_combining` |
| `WP248-07` | Datos relativos a interesados vulnerables (incluidos menores) | `activity.involves_minors` o `vulnerable_subjects` |
| `WP248-08` | Uso innovador o nuevas soluciones tecnológicas / IA | `innovative_tech_or_ai` |
| `WP248-09` | Impedimento de ejercicio de derecho, servicio o contrato | `prevents_right_or_service` |

*Contexto heredado adicional:* `activity.international_transfers` se expone en `inherited_rat_signals` sin alterar el cómputo de los 9 criterios WP248.

### Disparadores obligatorios AEPD (`mandatory_aepd_trigger = True`)
- **`AEPD-01`:** `automated_decision_legal_effect` y `evaluation_or_scoring`.
- **`AEPD-02`:** `biometric_or_genetic_identification` y `large_scale`.
- **`AEPD-03`:** `geolocation_tracking` y `systematic_monitoring`.
- **`AEPD-04`:** `activity.has_special_categories` y `large_scale`.

### Reglas deterministas (`DPIA_RULES_VERSION = "1.0.0"`)
- **`R-DPIA-01` (`dpia_required`):** `criteria_count >= 2` **o** `mandatory_aepd_trigger == True`.
- **`R-DPIA-02` (`dpia_recommended`):** exactamente `1` criterio WP248 sin disparador AEPD.
- **`R-DPIA-03` (`dpia_not_required`):** `0` criterios WP248 (evidencia de cribado negativo).

---

## 4. API y Persistencia
- `POST /api/v1/rat/activities/{activity_id}/dpia-screening` (`201`): evalúa y persiste nuevo cribado.
- `GET /api/v1/rat/activities/{activity_id}/dpia-screenings`: historial append-only (más reciente primero).
- `POST /api/v1/rat/activities/{activity_id}/dpia-screenings/{screening_id}/decision`: registra decisión DPO (`pending`, `confirmed_required`, `exempted_with_rationale` exigiendo `>= 15` caracteres de motivación).
- `GET /api/v1/rat/activities`: añade `latest_dpia_screening` en cada entrada.
- `GET /api/v1/rat/activities/{activity_id}/audit`: añade `dpia_screenings`.
- `GET /api/v1/dsar/analytics`: añade `rat_dpia_required` y `rat_dpia_pending_decisions`.

---

## 5. Criterios de Cierre de la Release `v5.1.0`
- [ ] Reglas `R-DPIA-01..03`, disparadores `AEPD-01..04`, herencia del RAT y exención motivada verificados en `tests/test_dpia_screening.py`.
- [ ] Persistencia `rat_dpia_screenings`, aislamiento entre workspaces, backup/restore y analítica verificados.
- [ ] Columna `EIPD` en `RAT Vivo`, `DpiaScreeningSection.tsx` en `ActivityDetailDrawer.tsx` e indicador EIPD en `DsarPanel.tsx` verificados con `vitest`, `tsc --noEmit`, `vite build` y `npm audit` (**0 vulnerabilities**).
- [ ] Revisión visual `1280×800` en `http://127.0.0.1:8000` (header intacto `57 px` en 1 fila, sin scroll horizontal, 0 errores consola/red).
- [ ] `pytest`, `ruff check .`, actualización de `CHANGELOG.md`, `README.md`, `PROJECT_STATUS.md`, merge `--no-ff` a `main` y tag `v5.1.0`.
