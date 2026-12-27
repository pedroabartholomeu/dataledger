# Política de Seguridad — DataLedger

## Modelo de seguridad local-first

DataLedger está diseñado bajo un modelo *local-first* para minimizar la superficie de exposición de datos personales y documentación regulatoria:

- **Ejecución en loopback:** El servidor FastAPI escucha exclusivamente en `127.0.0.1`. No requiere conectividad a Internet ni envía datos a servicios externos.
- **Cero telemetría:** Backend y frontend operan sin rastreadores, analítica externa ni envío automático de errores (`TELEMETRY_ENABLED="false"`).
- **IA local opcional desactivada por defecto:** La integración con Ollama (`OLLAMA_ENABLED="false"`) está restringida a hosts loopback (`127.0.0.1` / `localhost`) y nunca interviene en decisiones legales ni en cálculos de cumplimiento.
- **Lógica 100 % determinista:** Los cálculos de plazos, detección de brechas, scoring de riesgo, Libro Mayor y Dossier AEPD residen en código Python auditable y cubierto por pruebas unitarias.

## Autenticación y gestión de la clave maestra

- En el primer arranque, el usuario configura una **contraseña maestra** (mínimo 8 caracteres) o una **llave local aleatoria** con formato `DL-XXXX-XXXX-XXXX-XXXX`.
- El secreto nunca se almacena en texto plano: se deriva y persiste únicamente su hash con **`PBKDF2-HMAC-SHA256`**, `310.000` iteraciones y sal aleatoria de 16 bytes por instalación en `.local_auth.db` (excluido de Git en `.gitignore`).
- La verificación usa comparación en tiempo constante (`hmac.compare_digest`).
- Las sesiones locales viven exclusivamente en memoria del proceso con expiración deslizante por inactividad (30 minutos por defecto), transmitidas mediante cookie `HttpOnly` o cabecera `Authorization: Bearer`.
- Un middleware global protege todas las rutas bajo `/api/v1/*` y responde `401` ante peticiones no autenticadas.

## Privacidad en logs y custodia de datos

- **Sin PII en logs:** El registrador sanitizado (`backend/core/logging_config.py`) evita registrar DNI/NIE, IBAN, correos electrónicos o nombres reales en consola o archivos de log.
- **Aislamiento por workspace:** Cada organización dispone de su propia base de datos SQLite en `data/workspaces/<slug>.db` (excluida del repositorio).
- **Bóveda de Evidencias SHA-256:** Los archivos adjuntos se guardan en `data/workspaces/<slug>/evidences/` (excluido de Git) con allowlist estricta de extensiones (`.pdf`, `.png`, `.jpg`, `.jpeg`, `.docx`, `.txt`, `.json`), tamaño máximo de 10 MB, saneamiento de nombres y bloqueo de *path traversal*.
- **Libro Mayor inmutable:** Las mutaciones relevantes se sellan mediante encadenamiento atómico `SHA-256` en `audit_ledger_events`, verificable en cualquier momento desde la interfaz o la API.

## Datos de demostración

El script `scripts/seed_demo_data.py` y el directorio `sample_data/` contienen únicamente datos ficticios. No subas bases de datos reales (`*.db`, `*.sqlite`), archivos `.env`, claves privadas ni carpetas de evidencias al repositorio.

## Reporte de vulnerabilidades

Si detectas un problema de seguridad en DataLedger:

1. **No abras un issue público** con detalles de explotación ni con datos personales reales.
2. Utiliza **GitHub Security Advisories** (pestaña *Security* -> *Report a vulnerability* del repositorio) para enviar un aviso privado.
3. Incluye una descripción breve del problema, commit o entorno afectado, pasos mínimos para reproducirlo y el impacto estimado.
4. El equipo responsable acusará recibo del reporte y coordinará una corrección antes de cualquier divulgación pública.
