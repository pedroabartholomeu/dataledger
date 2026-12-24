# Flujo de Trabajo en Antigravity

## Antes de empezar una fase o módulo
1. Redacta o revisa la especificación en `docs/specs/fase_X_*.md`.
2. Lanza `/plan` y `/grill-me` en Antigravity para detectar huecos legales o técnicos antes de escribir código.
3. Si necesitas contrastar artículos del RGPD, LOPDGDD, Guías AEPD, ENS o NIS2, consulta el cuaderno normativo vía `NotebookLM MCP`.

## Durante el desarrollo
1. **Rama dedicada:** Crea una rama por fase o funcionalidad (`feat/fase-1-rat-grc`).
2. **TDD en el núcleo legal:** Escribe primero los tests en `tests/` para cada regla de `rules.py`.
3. **Revisión en frío (`@auditor`):** Al cerrar una lógica importante, pasa una auditoría en frío verificando que no haya plazos rígidos sin condiciones, ni PII en logs, ni dependencias con telemetría.

## Al cerrar una Release (`v1.0`, `v2.0`...)
1. Ejecuta `pytest` y `ruff check .`.
2. Pasa el Pack de Seguridad (`StaticAnalysis`, `Supply Chain Risk Auditor`, `InsecureDefaults`).
3. Actualiza `CHANGELOG.md` y crea la release en GitHub (`GitHub MCP`).
4. **Difusión (Fases 1–2):** Graba una demo de 45 segundos con `Cap` sobre el Modo Demo y redacta el post con `LinkedIn Writing Skill`.
