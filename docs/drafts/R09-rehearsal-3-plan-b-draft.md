# R-09 (borrador) — Ensayo 3: preguntas difíciles, cambio de intervinientes y plan B

> **Estado:** BORRADOR. **Issue:** #101 · **Hito:** MG  
> **Aceptación:** equipo puede responder preguntas difíciles, cambiar intervinientes y ejecutar demo en modo sin LLM / plan B.

## Estado conocido (2026-11-30)
- Main en `4f01b99`; PRs abiertos #148/#147/#146/#145/#142/#140/#139/#144.
- Smoke local parcial OK; Q-04 pendiente de 3 corridas E2E/UI completas.
- Plan B local (Docker + seed v1) ya verificado parcialmente.

## 1) Preguntas difíciles (banco mínimo)

- [ ] ¿Por qué el score no es una probabilidad de contratación?
- [ ] ¿Cómo evitáis fuga de PII antes del match mutuo?
- [ ] ¿Qué pasa si el RAG no encuentra evidencia?
- [ ] ¿Qué hacéis ante prompt injection en CV/ofertas?
- [ ] ¿Qué parte es determinista y qué parte es asistida por IA?
- [ ] ¿Qué limitaciones tiene el dataset sintético/gold set?

## 2) Cambio de intervinientes

- [ ] Cada bloque tiene backup asignado.
- [ ] Guion y comandos compartidos en repo/docs.
- [ ] Ensayo con al menos un cambio de presentador.

## 3) Plan B (sin LLM / sin servicio externo)

- [ ] Demo local con Docker + seed sintético.
- [ ] Desactivar/omitir funciones LLM y mostrar fallback determinista.
- [ ] Capturas/video de respaldo por si falla red/despliegue.
- [ ] Checklist de rollback a imagen/tag anterior.

## Registro

| Fecha | Commit SHA | Escenario | Resultado | Incidencias | Acción |
|---|---|---|---|---|---|
| TBD | TBD | Cambio interviniente | TBD | TBD | TBD |
| TBD | TBD | Sin LLM / plan B | TBD | TBD | TBD |
