# PROJECT_STATUS.md — DPO Ops Hub

## Fase actual
- **Rama activa:** `feat/fase-3-incidents` (creada desde `main` / tag `v2.0.0`).
- **Fase 3 (`v3.0`):** Triaje Técnico-Legal SOC ↔ DPO (RGPD + NIS2) — **Especificación redactada**.

## Tareas pendientes
- [x] Redactar especificación `docs/specs/fase_3_incidents.md`.
- [ ] Planificar e implementar **Fase 3 (`v3.0`)** Bloque 1 (Backend TDD) y Bloque 2 (Frontend pestaña `SOC ↔ DPO`).

## Notas conocidas
- Aviso informativo no bloqueante de Starlette: `Using httpx with starlette.testclient is deprecated; install httpx2 instead.`
- En Windows, `with sqlite3.connect(...)` hace commit/rollback sin cerrar el descriptor de archivo; en tests se usa `tmp_path` de pytest sin problema.

## Próxima acción exacta
Planificar el Bloque 1 TDD del backend de `incidents` a partir de `docs/specs/fase_3_incidents.md`.
