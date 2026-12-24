# Especificación Fase 1 (`v1.0`): RAT Vivo + Controles Art. 32 (ISO 27001 / ENS)

## 1. Objetivo del Módulo
Construir un **Registro de Actividades de Tratamiento (RAT)** conforme al artículo 30 del RGPD y artículo 31 de la LOPDGDD, enriquecido con una capa técnica de **medidas de seguridad (Art. 32 RGPD)** mapeadas a controles concretos de **ISO/IEC 27001:2022** y el **Esquema Nacional de Seguridad (ENS)**.

El módulo debe detectar automáticamente **brechas de control** cuando un tratamiento maneja datos de riesgo (ej. categorías especiales Art. 9, datos financieros o menores) sin tener implementados los controles técnicos mínimos exigibles.

---

## 2. Modelo de Datos

### Entidad `TreatmentActivity` (Actividad de Tratamiento - Art. 30 RGPD)
- `id`: UUID / identificador único.
- `name`: Nombre del tratamiento (ej. *"Gestión de Historiales Clínicos"*).
- `department`: Área responsable (RRHH, Médico, IT, Marketing, Finanzas).
- `purpose`: Finalidad concreta del tratamiento.
- `legal_basis`: Base legitimadora (Art. 6.1 RGPD: consentimiento, contrato, obligación legal, interés vital, interés público, interés legítimo).
- `special_category_basis`: Excepción Art. 9.2 RGPD (obligatoria si `has_special_categories = True`).
- `data_subjects`: Colectivos afectados (pacientes, empleados, clientes, menores, proveedores).
- `data_categories`: Categorías de datos (identificativos, contacto, financieros, salud, biométricos, menores, credenciales).
- `has_special_categories`: Booleano (Art. 9 RGPD).
- `involves_minors`: Booleano.
- `involves_financial_data`: Booleano.
- `international_transfers`: Booleano + país/mecanismo si aplica (adecuación, CCT, DPF).
- `retention_period`: Plazo de conservación definido + referencia normativa (prohibido dejar vacío o usar solo "indefinido").
- `review_cycle_months`: Periodicidad de revisión (por defecto 12 meses; 6 meses si hay datos Art. 9).
- `last_reviewed_at`: Fecha de última revisión.
- `implemented_controls`: Lista de IDs de controles técnicos implementados (`ControlMapping.id`).
- `dpo_validated`: Booleano + `validated_by` + `validated_at` (trazabilidad de juicio humano).

### Entidad `TechnicalControl` (Catálogo Art. 32 ↔ ISO 27001 ↔ ENS)
- `id`: Código interno (ej. `CTRL-ENC-REST`).
- `name`: Nombre del control (ej. *"Cifrado en reposo AES-256"*).
- `category`: `access_control`, `cryptography`, `resilience`, `monitoring`, `network`.
- `gdpr_ref`: Referencia Art. 32.1 RGPD (ej. `Art. 32.1.a`).
- `iso27001_ref`: Control Anexo A ISO 27001:2022 (ej. `A.8.24`).
- `ens_ref`: Medida ENS (ej. `mp.si.2`).
- `mandatory_for`: Reglas de exigibilidad (`all`, `special_categories`, `financial`, `international_transfers`).

### Entidad `ControlGapFinding` (Hallazgo determinista explicable)
- `treatment_id`: ID del tratamiento evaluado.
- `control_id`: ID del control ausente.
- `severity`: `critical`, `high`, `medium`.
- `rule_triggered`: Identificador exacto de la regla determinista disparada.
- `explanation`: Explicación legible de por qué falta el control y qué normativa afecta.
- `requires_human_review`: Siempre `True` para aceptación de riesgo o plan de mitigación.

---

## 3. Reglas Deterministas Iniciales (`backend/modules/rat_grc/rules.py`)

1. **R-RAT-01 (Excepción Art. 9 obligatoria):** Si `has_special_categories` es `True` y `special_category_basis` está vacío → hallazgo `critical` de cumplimiento legal.
2. **R-RAT-02 (Controles mínimos universales):** Todo tratamiento activo debe tener al menos control de acceso basado en roles (`CTRL-RBAC`) y copias de seguridad periódicas (`CTRL-BACKUP`). Si faltan → hallazgo `high`.
3. **R-RAT-03 (Blindaje Art. 9 / Datos de salud o biométricos):** Si `has_special_categories` es `True`, exige obligatoriamente:
   - Cifrado en reposo (`CTRL-ENC-REST`)
   - Cifrado en tránsito (`CTRL-ENC-TRANSIT`)
   - Autenticación multifactor (`CTRL-MFA`)
   - Registro de accesos / trazabilidad (`CTRL-AUDIT-LOG`)
   Si falta alguno → hallazgo `critical`.
4. **R-RAT-04 (Datos financieros):** Si `involves_financial_data` es `True`, exige `CTRL-MFA`, `CTRL-ENC-TRANSIT` y `CTRL-AUDIT-LOG`. Si falta alguno → hallazgo `high`.
5. **R-RAT-05 (Vigencia y caducidad del RAT):** Si la fecha actual supera `last_reviewed_at + review_cycle_months` → alerta `medium` de tratamiento desactualizado.
6. **R-RAT-06 (Plazo de conservación vago):** Si `retention_period` está vacío o contiene fórmulas vagas sin plazo (ej. *"el tiempo necesario"*, *"indefinido"*) → hallazgo `medium` (Art. 5.1.e RGPD).

---

## 4. Evidencia Exportable
- **Exportación JSON estructurado:** Volcado completo del RAT + hallazgos de brechas con timestamp y versión de reglas.
- **Exportación CSV/Excel o Informe Markdown/PDF:** Tabla oficial del RAT (Art. 30 RGPD) + anexo de brechas técnicas (Art. 32 / ISO 27001 / ENS) listo para presentar en auditoría.

---

## 5. Criterios de Cierre de la Release `v1.0`
- [x] CRUD completo de tratamientos sobre SQLite usando patrón repositorio (`repository.py`).
- [x] Motor de reglas `rules.py` 100% determinista cubierto por tests unitarios (`pytest`) incluyendo casos límite y excepciones.
- [x] Script `scripts/seed_demo_data.py` cargando empresa ficticia realista con tratamientos conformes y tratamientos con brechas intencionadas.
- [x] Exportación reproducible de evidencia del RAT + informe de brechas (JSON, CSV y Markdown).
- [x] Interfaz limpia (modo claro blanco hueso / modo oscuro negro asfalto, sin emojis, `tabular-nums`).
- [x] Revisión de seguridad de dependencias (`npm audit`: 0 vulnerabilidades) y verificación de cero telemetría / cero PII en logs.
