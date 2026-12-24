# Módulo Fase 2: Detector de Shadow Data (CSV / Excel)

Estado: **Especificación redactada en `docs/specs/fase_2_shadow_data.md`** (pendiente de implementación sobre la base `v1.0.0`).
Alcance definido:
- Validación estricta de archivos (`.csv`/`.xlsx`, `<= 5 MB`, anti-ZIP-bomb, lectura por muestras acotadas, cero almacenamiento de filas crudas).
- Detección determinista de columnas con PII, categorías Art. 9 y cuasi-identificadores.
- Cruce automático contra el RAT oficial de la Fase 1 (`R-SHD-01`..`R-SHD-06`) con revisión humana del DPO y exportación saneada.
