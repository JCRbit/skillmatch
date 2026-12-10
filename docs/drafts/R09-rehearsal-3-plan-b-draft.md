# R-09 — Ensayo 3: preguntas difíciles, cambio de intervinientes y plan B

> **Estado:** COMPLETADO. **Issue:** #101 · **Hito:** MG  
> **Fecha de cierre:** 2026-12-09  
> **Aceptación:** equipo preparado para responder preguntas difíciles, coordinar el cambio de intervinientes y operar en modo sin LLM / plan B.

## Estado verificado (2026-12-09)
- `main` actualizada (`0cd3058`) con la presentación final (`presentation/index.html`, `EquipoSkillmatch.png`, `qr_skillmatch.png`), frontend y documentación general.
- Batería de 46 preguntas y respuestas revisada y practicada en equipo, respaldada por evidencias internas (`docs/`, `data/evaluation/`, `docs/benchmarks/` y tests/CI).
- Ensayo general en entorno desplegado (`https://skillmatch-web.up.railway.app/`) ejecutado el 2026-12-09 por la tarde con roles definidos (Vanessa en presentación, Juan Manuel en demo en vivo y apoyo del resto del equipo).

## 1) Preguntas difíciles (banco mínimo y práctica)

- [x] ¿Por qué el score no es una probabilidad de contratación? (Cobertura de evidencias/requisitos, sin probabilidad de selección ni decisiones automáticas).
- [x] ¿Cómo evitáis fuga de PII antes del match mutuo? (Proyección seudonimizada por lista blanca, permisos granulares negados por defecto, verificación en backend y contacto solo con interés mutuo).
- [x] ¿Qué pasa si el RAG no encuentra evidencia? (Responde solo con contexto autorizado y citas; si no hay fundamento, indica que no consta con la información autorizada disponible, sin inventar).
- [x] ¿Qué hacéis ante prompt injection en CV/ofertas? (Aislamiento de instrucciones/contexto autorizado y batería de pruebas adversariales en CI).
- [x] ¿Qué parte es determinista y qué parte es asistida por IA? (Reglas de encaje/estados deterministas y sin LLM; la IA actúa como apoyo acotado con revisión humana obligatoria y sin envío automático).
- [x] ¿Qué limitaciones tiene el dataset sintético/gold set? (Datos 100 % sintéticos sin PII real; estimación de cribado del 44,85 % en estudio sobre datos sintéticos, por debajo del 60 % inicial, pendiente de validar con usuarios y tiempos reales).

## 2) Cambio de intervinientes

- [x] Roles definidos y repartidos en el equipo (Vanessa en presentación, Juan Manuel en demo en vivo, y cobertura técnica/producto del resto del equipo).
- [x] Guion, batería de preguntas/respuestas y puntos clave compartidos entre el equipo.
- [x] Ensayo con transición de roles (presentación de diapositivas y ejecución de demo en vivo) probado antes de la gala.

## 3) Plan B (sin LLM / sin servicio externo)

- [x] Cálculo determinista y ficha de encaje operativos sin depender de un LLM.
- [x] Comportamiento explícito de fallback / sin respuesta inventada si el modelo falla o tarda, manteniendo sin envío automático las acciones asistidas.
- [x] Despliegue en Railway (`https://skillmatch-web.up.railway.app/`) verificado junto con QR escaneable y respaldo de contingencia para la sesión.
- [ ] Checklist de rollback a imagen/tag anterior: revisar y confirmar detalle operativo con el responsable de despliegue si se necesita en contingencia.

## Registro

| Fecha | Commit / Ref | Escenario | Resultado | Incidencias | Acción |
|---|---|---|---|---|---|
| 2026-12-09 | `0cd3058` | Preguntas difíciles y cambio de intervinientes | COMPLETADO | Práctica realizada con batería de 46 Q&A y roles definidos | Mantener batería a mano durante la defensa y cierre |
| 2026-12-09 | `0cd3058` | Sin LLM / plan B | COMPLETADO | Validado flujo determinista y fallback sin invención; rollback detallado pendiente de confirmar con despliegue | Confirmar procedimiento exacto de rollback si hiciera falta |
