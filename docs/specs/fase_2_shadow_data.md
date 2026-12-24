# Especificación Fase 2 (`v2.0`): Detector de Shadow Data (CSV / Excel)

## 1. Objetivo del Módulo
Construir un **Detector de *Shadow Data* local-first** que analice archivos estructurados (`.csv` y `.xlsx`) mediante inspección de cabeceras y muestreo acotado para detectar **datos personales (PII)**, **categorías especiales (Art. 9 RGPD)** y **cuasi-identificadores**, y los cruce de forma determinista frente al **RAT oficial de la Fase 1 (`rat_grc`)**.

El módulo debe identificar automáticamente:
- **Tratamientos no declarados (*Shadow Data*):** archivos con PII sin vínculo válido a una actividad del RAT ni cobertura en el departamento responsable.
- **Desviaciones de alcance (*Scope Creep*):** archivos vinculados a un tratamiento existente del RAT que contienen categorías de datos o indicadores de riesgo no declarados en dicho registro.

---

## 2. Invariantes de Seguridad y Privacidad (*Hard Limits*)
1. **Cero almacenamiento de filas crudas ni muestras de PII:**
   - El análisis se realiza exclusivamente en memoria sobre una muestra acotada.
   - Prohibido guardar filas, celdas reales, valores coincidente ni archivos originales en SQLite, disco o logs.
   - Solo se persisten metadatos agregados: nombre de archivo saneado, hash `SHA-256`, tamaño, cabeceras, tipos PII inferidos, ratios de coincidencia y hallazgos.
2. **Formatos admitidos estrictamente:**
   - Permitidos: `.csv` y `.xlsx`.
   - Rechazados (`415` / `422`): `.xls`, `.xlsm` (macros), `.xlsb`, `.pdf`, ejecutables y binarios desconocidos.
3. **Límites duros de entrada (anti-DoS / anti-ZIP-bomb):**
   - Tamaño máximo de archivo: **`5 MB`**.
   - Máximo **`500` filas** muestreadas por hoja.
   - Máximo **`150` columnas** por hoja.
   - Máximo **`5` hojas** analizadas en `.xlsx`.
   - Verificación de firma mágica: `PK\x03\x04` para `.xlsx`; rechazo de bytes `NUL` (`\x00`) en `.csv`.
   - Protección anti-ZIP-bomb para `.xlsx`: tamaño total descomprimido máximo **`20 MB`** antes de abrir con `openpyxl`.
4. **Saneamiento de salida:**
   - Toda exportación CSV reutiliza `sanitize_csv_cell()` de `backend/core/exporters.py` para neutralizar *CSV Formula Injection*.
5. **Determinismo legal primero:**
   - Toda detección de PII y cruce contra el RAT vive en Python determinista puro (`detector.py` y `rules.py`). Prohibido delegar clasificación de riesgo o cumplimiento a un prompt de IA.

---

## 3. Modelo de Datos (`backend/modules/shadow_data/models.py`)

### Enum `PIIType`
Valores permitidos:
- Identificadores directos: `dni`, `nie`, `iban`, `email`, `phone_es`, `full_name`, `birth_date`, `ip_address`
- Indicadores de riesgo: `health_indicator`, `minor_indicator`, `financial_indicator`, `credentials`
- Reidentificación indirecta: `quasi_identifier`

### Entidad `ColumnFinding`
- `column_name`: Nombre de la cabecera normalizada (sin valores de celda).
- `sheet_name`: Nombre de la hoja (`"csv"` para archivos CSV).
- `detected_pii_types`: `list[PIIType]`.
- `inferred_rat_category`: Categoría RAT mapeada (ej. `"Identificativos"`, `"Contacto"`, `"Financieros"`, `"Salud"`, `"Menores"`, `"Credenciales"`).
- `detection_method`: `"header_keyword" | "value_pattern" | "both"`.
- `match_ratio`: Proporción de filas no vacías coincidentes (`0.0`–`1.0`).
- `sample_hits_count`: Conteo agregado de coincidencias (sin guardar los valores).
- `is_special_category_art9`: Booleano.
- `confidence`: `"high" | "medium"`.

### Entidad `ShadowDataFinding`
- `finding_id`: Identificador único del hallazgo.
- `scan_id`: Referencia al escaneo origen.
- `rule_triggered`: `R-SHD-01` .. `R-SHD-06`.
- `severity`: `"critical" | "high" | "medium"`.
- `column_name`: Columna implicada (o `null` para reglas combinadas de tabla como `R-SHD-05`).
- `inferred_category`: Categoría inferida del dato.
- `legal_ref`: Referencia RGPD / LOPDGDD / ISO 27001 / ENS.
- `explanation`: Explicación legible y trazable del hallazgo.
- `candidate_rat_ids`: Lista de IDs del RAT que podrían cubrir el tratamiento.
- `requires_human_review`: Siempre `True`.

### Entidad `ShadowDataScanRecord`
- `scan_id`: UUID / identificador único del escaneo.
- `scanned_at_utc`: Timestamp UTC ISO-8601.
- `filename_sanitized`: Nombre base del archivo saneado (sin ruta ni caracteres peligrosos).
- `file_format`: `"csv" | "xlsx"`.
- `file_size_bytes`: Entero (`<= 5_242_880`).
- `file_sha256`: Hash hexadecimal SHA-256 del contenido original (trazabilidad sin retener el archivo).
- `department_declared`: Departamento informado opcionalmente en el análisis.
- `linked_rat_id`: ID opcional de un tratamiento existente del RAT para comprobar cobertura.
- `rows_sampled`: Número total de filas inspeccionadas (`<= 500` por hoja).
- `columns_analyzed`: Número total de columnas analizadas.
- `rules_version`: Versión exacta del motor de reglas (`SHADOW_RULES_VERSION`).
- `column_findings`: `list[ColumnFinding]`.
- `shadow_findings`: `list[ShadowDataFinding]`.
- `dpo_disposition`: `"pending" | "confirmed_shadow_data" | "mapped_to_rat" | "false_positive"`.
- `reviewed_by`: Responsable de validación DPO (opcional).
- `review_note`: Justificación humana (opcional; obligatoria al cerrar disposición).

---

## 4. Reglas Deterministas Iniciales (`backend/modules/shadow_data/rules.py`)

1. **R-SHD-01 (Datos Art. 9 no declarados):** Si se detectan columnas con `is_special_category_art9 = True` y el `linked_rat_id` (o el RAT del departamento) no tiene `has_special_categories = True` → hallazgo `critical` (Art. 9 / Art. 30 RGPD).
2. **R-SHD-02 (*Shadow Data* sin cobertura RAT):** Si se detecta PII de confianza `high` sin `linked_rat_id` y ningún tratamiento activo del departamento cubre esas categorías → hallazgo `high` (Art. 30 RGPD).
3. **R-SHD-03 (Desviación de alcance / *Scope Creep*):** Si existe `linked_rat_id`, pero el archivo contiene categorías inferidas ausentes en `TreatmentActivity.data_categories` → hallazgo `high` (Art. 5.1.c / Art. 30 RGPD).
4. **R-SHD-04 (Datos financieros o credenciales en archivo plano):** Si se detectan `iban`, `financial_indicator` o `credentials` en CSV/Excel plano → hallazgo `high` (Art. 32 RGPD | ISO A.8.24 | ENS mp.si.2).
5. **R-SHD-05 (Riesgo de reidentificación por cuasi-identificadores):** Si coexisten **≥ 3** columnas clasificadas como `quasi_identifier` (ej. código postal + fecha de nacimiento + sexo + cargo) aunque no exista DNI/email → hallazgo `medium` (Considerando 26 RGPD / Guía AEPD de anonimización).
6. **R-SHD-06 (Indicadores de menores no declarados):** Si se detecta `minor_indicator` y el `linked_rat_id` tiene `involves_minors = False` → hallazgo `high` (Art. 8 RGPD / Art. 7 LOPDGDD).

---

## 5. Arquitectura, API, Persistencia y Frontend

### Dependencias nuevas previstas (requieren revisión de seguridad antes de instalar)
- `openpyxl` (`read_only=True`, `data_only=True`, sin ejecución de macros) para `.xlsx`.
- `python-multipart` para recepción `multipart/form-data` en FastAPI.
- Lectura `.csv` con `csv` de la biblioteca estándar de Python.

### Endpoints (`/api/v1/shadow-data`)
- `POST /scan`: recibe archivo (`.csv`/`.xlsx`), `department_declared` opcional y `linked_rat_id` opcional; valida límites duros, analiza en memoria, cruza contra `RATRepository` y persiste solo metadatos y hallazgos.
- `GET /scans`: lista histórica de escaneos (envuelta en `build_audit_json_payload`).
- `GET /scans/{scan_id}`: detalle completo de metadatos, hallazgos por columna y señales `R-SHD-*` (`404` si no existe).
- `POST /scans/{scan_id}/disposition`: registra decisión humana del DPO (`confirmed_shadow_data`, `mapped_to_rat`, `false_positive`) con justificación obligatoria.
- `GET /scans/{scan_id}/export?format=json|csv|markdown`: evidencia auditable del escaneo con metadatos y saneamiento anti-inyección CSV.

### Persistencia desacoplada (`backend/modules/shadow_data/repository.py`)
- Interfaz `ShadowDataRepository(ABC)` + implementación `SQLiteShadowDataRepository`.
- Tabla `shadow_data_scans` (`scan_id`, `scanned_at_utc`, `payload_json`) reutilizando `get_connection()` y `resolve_sqlite_target()`.
- El cruce contra el RAT consume `RATRepository` de Fase 1 vía inyección de dependencias (`Depends`), sin consultas SQL cruzadas.

### Datos ficticios de demostración (`sample_data/shadow_data/`)
1. `nominas_conforme.csv`: dataset RRHH cubierto por `RAT-002` (0 alertas `R-SHD-01/02/03`, señal informativa `R-SHD-04` si contiene IBAN ficticio).
2. `clientes_scope_creep.csv`: dataset vinculado a `RAT-003` con columnas de fecha de nacimiento y teléfono/IBAN no declarados en `RAT-003` (`R-SHD-03`, `R-SHD-04`).
3. `encuesta_salud_no_declarada.csv`: archivo sin `linked_rat_id` con indicadores clínicos y ≥ 3 cuasi-identificadores (`R-SHD-01`, `R-SHD-02`, `R-SHD-05`).

### Integración Frontend (`/frontend`)
- Pestaña de navegación `Shadow Data` junto a `RAT Vivo`, manteniendo paridad estricta con `frontend/design_tokens.json` (blanco hueso / negro asfalto, `Josefin Sans` / `Poppins`, `tabular-nums`, `@phosphor-icons/react`, cero emojis).
- Zona de carga local con selector de departamento y vínculo opcional a `RAT-*`, tabla de historial de escaneos y panel de hallazgos con acceso directo a **"Crear borrador en RAT"** para los casos `R-SHD-01/02`.

---

## 6. Criterios de Cierre de la Release `v2.0`
- [x] Validación estricta de entrada (`.csv`/`.xlsx`, `<= 5 MB`, `<= 500` filas/hoja, `<= 150` columnas, `<= 5` hojas, cabecera mágica, anti-ZIP-bomb `<= 20 MB`).
- [x] Verificación automatizada de **cero almacenamiento de filas crudas ni PII** en SQLite, disco o logs.
- [x] Motor determinista `detector.py` + `rules.py` (`R-SHD-01`..`R-SHD-06`) cubierto al 100% con TDD en `tests/`.
- [x] Endpoints `/api/v1/shadow-data/*` probados con `TestClient` sobre SQLite temporal y exportación segura (JSON/CSV/Markdown).
- [x] Datos ficticios `sample_data/shadow_data/` y verificación E2E de los 3 CSV demo frente al RAT (`frontend` + `backend`).
- [x] Auditoría de seguridad de `openpyxl` y `python-multipart`, `pytest`, `ruff check .`, `vitest`, `npm audit` (**0 vulnerabilities**) y actualización de `CHANGELOG.md`.
