# Frontend — DPO Ops Hub

## Dirección visual
- **Base:** Paridad Claro/Oscuro limpia inspirada en *Skymetrics / Mandate-Aviro*, con bordes finos de 1px tipo *Agenvolt* para la vista de incidentes SOC–DPO.
- **Tokens:** Definidos en `frontend/design_tokens.json` (blanco hueso `#F7F6F2` en modo claro y negro asfalto `#121316` en modo oscuro).
- **Tipografía:** Poppins / Josefin Sans y `font-variant-numeric: tabular-nums` en todas las tablas, contadores y relojes de plazos.
- **Reglas estrictas:** Sin emojis como iconos (usar `Phosphor Icons`), sin gradientes morados genéricos, con *skeleton loaders* y estados vacíos accionables.

## Inicialización sugerida (Fase 1)
Cuando inicies la capa visual en Antigravity:
```bash
npm create vite@latest frontend -- --template react-ts
```
