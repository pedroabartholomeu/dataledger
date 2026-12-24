# PROJECT_STATUS.md — DPO Ops Hub

## Fase actual
- **Release `v2.0.0` COMPLETADA** en `main` (tag `v2.0.0`):
  - **Fase 1 (`v1.0.0`):** RAT Vivo + Controles Art. 32 (ISO 27001 / ENS).
  - **Fase 2 (`v2.0.0`):** Detector de *Shadow Data* (CSV / Excel frente al RAT).

## Último checkpoint válido
- `2026-12-24` — Release **`v2.0.0`** verificada:
  - Backend: `pytest -v` (**47 passed, 1 warning**), `ruff check .` (**All checks passed!**).
  - Frontend: `npm test` (**11 passed**, `vitest 5.1.2`), `npm run typecheck` (**0 errores**), `npm run build` (**OK**), `npm audit` (**found 0 vulnerabilities**), **0 CDNs externos**.
  - E2E 3 CSV demo (`sample_data/shadow_data/`):
    - `nominas_conforme.csv` → `201` (`['R-SHD-03', 'R-SHD-04']`: detecta con precisión `Contacto` ausente en `RAT-002` + IBAN en plano).
    - `clientes_scope_creep.csv` → `201` (`['R-SHD-03', 'R-SHD-04']`).
    - `encuesta_salud_no_declarada.csv` → `201` (`['R-SHD-01', 'R-SHD-02', 'R-SHD-05', 'R-SHD-06']`).
    - **Cero PII cruda** en bytes SQLite y exportaciones `CSV`/`Markdown`.

## Tareas completadas
- [x] Fase 1 (`v1.0.0`) cerrada y etiquetada.
- [x] Fase 2 (`v2.0.0`) completa: spec, backend determinista TDD, datasets demo, pestaña Frontend `Shadow Data` + puente **"Crear borrador en RAT"**, regresión completa, `CHANGELOG.md`, merge a `main` y tag `v2.0.0`.

## Tareas pendientes
- [ ] Redactar especificación `docs/specs/fase_3_incidents.md` para iniciar la **Fase 3 (`v3.0` — Triaje Técnico-Legal SOC ↔ DPO: RGPD 72h + NIS2 24h)**.

## Notas conocidas
- Aviso informativo no bloqueante de Starlette: `Using httpx with starlette.testclient is deprecated; install httpx2 instead.`
- En Windows, `with sqlite3.connect(...)` hace commit/rollback sin cerrar el descriptor de archivo; en tests se usa `tmp_path` de pytest sin problema.

## Próxima acción exacta
Crear rama `feat/fase-3-incidents` desde `v2.0.0` y redactar `docs/specs/fase_3_incidents.md`.
