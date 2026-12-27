# Módulo Fase 3: Triaje Técnico-Legal SOC ↔ DPO (RGPD + NIS2)

Estado: **Especificación redactada en `docs/specs/fase_3_incidents.md`** (pendiente de implementación sobre la base `v2.0.0`).
Alcance definido:
- Ingesta estructurada de tickets técnicos del SOC (tríada CIA) sin PII individual.
- Matriz determinista y explicable ENISA/AEPD (`Score = DPC * EI + CB`) con validación humana obligatoria.
- Relojes normativos condicionales (`24h` NIS2/CSIRT, `72h` NIS2, `72h` AEPD Art. 33, Art. 34 y registro interno Art. 33.5) con cruce Art. 32 del RAT y borradores ejecutivos deterministas.
