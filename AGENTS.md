# AGENTS.md — Reglas Operativas para Antigravity

Antes de proponer cambios o escribir código en este repositorio, respeta estas reglas estrictas:

1. **Lectura obligatoria:** Lee `ARCHITECTURE.md` y el archivo de especificación correspondiente en `docs/specs/` de la fase activa antes de planificar.
2. **Determinismo legal primero:** Toda regla de negocio (cálculo de plazos, detección de PII, alertas de controles Art. 32, scoring base) debe implementarse en Python determinista puro. **Prohibido** delegar decisiones de cumplimiento a un prompt de IA.
3. **TDD en reglas de negocio:** Antes de implementar o modificar cualquier función en `backend/modules/*/rules.py`, escribe o actualiza los tests unitarios en `tests/`.
4. **Privacidad local-first:**
   - No añadas llamadas a APIs externas ni telemetría.
   - No imprimas ni guardes PII en logs. Usa el logger sanitizado de `backend/core/logging_config.py`.
   - Utiliza únicamente datos ficticios de `sample_data/` para pruebas y demos.
5. **Desacoplamiento:** No accedas a SQLite directamente desde los routers ni desde `rules.py`. Usa siempre `repository.py`.
6. **Diseño UI limpio:** Sin emojis en la interfaz, sin gradientes genéricos, respetando `frontend/design_tokens.json` (blanco hueso / negro asfalto) y `tabular-nums` en contadores y tablas.
7. **Verificación antes de cerrar:** Todo cambio debe pasar `pytest` sin errores y mantener los archivos modulares y legibles (evitar archivos monolíticos).
