# Sprint Planning B — G-04

> **Estado:** Cierre documental y seguimiento del Sprint B
> **Issue:** [#42](https://github.com/JCRbit/skillmatch/issues/42) · **Hito:** M2 — Demo v1 del flujo completo
> **Periodo:** 23–27 noviembre 2026 · **Cierre M2 previsto:** 29 noviembre 2026
> **Facilitador (SM):** Javi · **Product Owner (PO):** Vanessa
> **Revisión cruzada prevista:** Javi

## 1. Objetivo del Sprint B

Construir y conectar el flujo bidireccional completo entre talento y empresa para la demo v1, garantizando privacidad desde el diseño, consentimiento granular, proyección seudonimizada, explicabilidad verificable por requisito y trazabilidad de evidencias.

El trabajo incluye las dependencias de backend, frontend, matching, privacidad, contratos API y documentación necesarias para integrar el flujo end-to-end del hito M2.

## 2. Capacidad y distribución de horas

La estimación consolidada del backlog del milestone M2 es de **115 horas**, distribuidas de la siguiente forma:

| Responsable | Issues asignadas | Horas estimadas |
|---|---:|---:|
| Vanessa (PO) | 7 | 26,5 h |
| Juan Manuel | 5 | 29,5 h |
| Luis | 4 | 24 h |
| Isabela | 3 | 13 h |
| JCRbit | 4 | 22 h |
| **Total** | **23** | **115 h** |

Estas cifras representan la suma de las estimaciones de las issues asignadas, no una medición de disponibilidad individual ni una garantía de capacidad efectiva.

### Responsabilidades

- **Vanessa (PO):** priorización del alcance M2, validación funcional y ética/GDPR, frontend de vacantes y gobierno del producto.
- **Javi (SM):** facilitación de ceremonias, seguimiento de dependencias, control de WIP y revisión cruzada.
- **Juan Manuel:** skills, evidencias, motor de encaje y evaluación.
- **Isabela:** journeys frontend de candidato y empresa, comparador de role cards e integración con endpoints.
- **Luis:** endpoints, persistencia, contratos API, privacidad y consentimiento.
- **JCRbit:** tareas asignadas de backend, frontend e infraestructura, según las issues correspondientes.

## 3. Backlog individual del Sprint B

Todas las issues de esta tabla están asignadas a **Sprint B (23–27 nov)** según el metadato de planificación de sus descripciones.

| Issue | Entregable | Responsable | Estimación | Prioridad | Estado |
|---|---|---|---:|---|---|
| [#42](https://github.com/JCRbit/skillmatch/issues/42) | Sprint Planning B | Vanessa | 0,5 h | MUST | Abierta |
| [#43](https://github.com/JCRbit/skillmatch/issues/43) | B-05 — Consentimiento granular y control de visibilidad | Luis | 6 h | MUST | Cerrada |
| [#44](https://github.com/JCRbit/skillmatch/issues/44) | B-06 — Proyección seudonimizada y tests de no filtración | Luis | 6 h | MUST | Cerrada |
| [#45](https://github.com/JCRbit/skillmatch/issues/45) | C-01 — Congelar contrato OpenAPI v1 | Luis | 2 h | MUST | Cerrada |
| [#46](https://github.com/JCRbit/skillmatch/issues/46) | S-06 — Alta manual de proyectos y propuesta de evidencias | Juan Manuel | 8 h | MUST | Cerrada |
| [#47](https://github.com/JCRbit/skillmatch/issues/47) | M-01 — Motor de ficha de encaje por requisito | Juan Manuel | 12 h | MUST | Cerrada |
| [#48](https://github.com/JCRbit/skillmatch/issues/48) | F-05 — Comparación de tres role cards | Vanessa | 6 h | MUST | Abierta |
| [#49](https://github.com/JCRbit/skillmatch/issues/49) | B-07 — Interés idempotente, match mutuo y liberación de contacto | Luis | 10 h | MUST | Cerrada |
| [#50](https://github.com/JCRbit/skillmatch/issues/50) | F-08 — Descubrimiento de perfiles seudonimizados | Vanessa | 6 h | MUST | Abierta |
| [#51](https://github.com/JCRbit/skillmatch/issues/51) | A-04 — Banco de preguntas, rúbrica y prompts versionados | Isabela | 4 h | MUST | Abierta |
| [#52](https://github.com/JCRbit/skillmatch/issues/52) | E-01 — Adaptador de embeddings e índice vectorial | Juan Manuel | 6 h | MUST | Cerrada |
| [#53](https://github.com/JCRbit/skillmatch/issues/53) | B-08 — Auditoría de acciones y borrado de índices derivados | JCRbit | 6 h | MUST | Cerrada |
| [#55](https://github.com/JCRbit/skillmatch/issues/55) | F-04 — Proyecto y revisión de evidencias | JCRbit | 6 h | MUST | Cerrada |
| [#56](https://github.com/JCRbit/skillmatch/issues/56) | F-06 — Descubrimiento de oportunidades y expresión de interés | Vanessa | 7 h | MUST | Abierta |
| [#57](https://github.com/JCRbit/skillmatch/issues/57) | R-05 — Guion cronometrado y storytelling de demo | Vanessa | 4 h | MUST | Abierta |
| [#58](https://github.com/JCRbit/skillmatch/issues/58) | P-06 — Dockerfile de producción y publicación Docker Hub | JCRbit | 5 h | MUST | Cerrada |
| [#59](https://github.com/JCRbit/skillmatch/issues/59) | S-07 — API de revisión de evidencias | Juan Manuel | 3 h | MUST | Cerrada |
| [#60](https://github.com/JCRbit/skillmatch/issues/60) | M-02 — API de matching y persistencia de match_runs | Isabela | 4 h | MUST | Abierta |
| [#61](https://github.com/JCRbit/skillmatch/issues/61) | F-07 — Ficha de encaje para empresa y candidato | Isabela | 5 h | MUST | Abierta |
| [#62](https://github.com/JCRbit/skillmatch/issues/62) | F-09 — Match mutuo y liberación de contacto | JCRbit | 5 h | MUST | Abierta |
| [#63](https://github.com/JCRbit/skillmatch/issues/63) | G-07 — Retrospectiva Sprint B | Juan Manuel | 0,5 h | MUST | Abierta |
| [#64](https://github.com/JCRbit/skillmatch/issues/64) | F-11 — Estado de solicitudes y matches para empresa | Vanessa | 2 h | SHOULD | Abierta |
| [#65](https://github.com/JCRbit/skillmatch/issues/65) | V-02 — Sprint Review B con stakeholders | Vanessa | 1 h | MUST | Cerrada |

**Totales según el estado consultado del backlog:**

- 23 issues: 115 horas estimadas.
- 12 issues cerradas: 71 horas.
- 11 issues abiertas: 44 horas.

El estado de cada issue debe interpretarse como estado de GitHub, no como prueba independiente de que todos sus criterios de aceptación estén satisfechos.

## 4. Dependencias

Las dependencias registradas en las issues son:

| Issue | Bloqueada por |
|---|---|
| #42 — G-04 | #41 — V-01 |
| #43 — B-05 | #30 — B-03 |
| #44 — B-06 | #43 — B-05 |
| #45 — C-01 | #23, #26 |
| #46 — S-06 | #27, #30 |
| #47 — M-01 | #32, #31 |
| #48 — F-05 | #32 — S-03 |
| #49 — B-07 | #43, #44 |
| #50 — F-08 | #44, #45 |
| #51 — A-04 | #32 |
| #52 — E-01 | #27 |
| #53 — B-08 | #43 |
| #55 — F-04 | #46, #59 |
| #56 — F-06 | #49, #60, #45 |
| #57 — R-05 | #35 |
| #58 — P-06 | #29 |
| #59 — S-07 | #46 |
| #60 — M-02 | #47 |
| #61 — F-07 | #60, #45 |
| #62 — F-09 | #49, #45 |
| #63 — G-07 | #65 |
| #64 — F-11 | #49 |
| #65 — V-02 | #49, #62 |

Las dependencias se mantienen como relaciones registradas en GitHub. Una issue cerrada no elimina la necesidad de comprobar que su entregable satisface los criterios requeridos por las tareas dependientes.

## 5. Riesgos y reglas de seguimiento

1. **Contratos API:** los cambios en esquemas y rutas deben mantenerse sincronizados con OpenAPI y con los consumidores frontend.
2. **Privacidad:** no debe exponerse información identificativa antes de que exista autorización y match mutuo conforme a las reglas del producto.
3. **Dependencias:** las tareas frontend que dependen de matching, consentimiento o contratos API deben validarse contra sus entregables reales.
4. **Revisión cruzada:** las issues deben conservar la revisión humana indicada en sus descripciones.
5. **Capacidad:** las estimaciones reflejan esfuerzo previsto; no deben confundirse con disponibilidad efectiva o esfuerzo realmente consumido.

## 6. Seguimiento del cierre de M2

El periodo planificado terminó el 27 de noviembre de 2026 y el cierre de M2 estaba previsto para el 29 de noviembre.

En la consulta del backlog utilizada para este documento, a 2 de diciembre de 2026, permanecían abiertas 11 issues por un total estimado de 44 horas. Por tanto, el cierre del periodo planificado no implica que todo el alcance esté terminado.

Las tareas abiertas deben mantenerse visibles en GitHub y priorizarse según sus dependencias, impacto en el flujo end-to-end y criterios de aceptación de M2.

## 7. Criterios de aceptación de G-04 (#42)

- [x] Objetivo del Sprint B alineado con el hito M2.
- [x] Backlog individualizado con issue, responsable, estimación, prioridad e iteración.
- [x] Resumen de horas estimadas por responsable.
- [x] Dependencias registradas por issue.
- [x] Distinción entre trabajo cerrado y abierto en la consulta del backlog.
- [ ] Acta y acuerdos de Sprint Planning revisados por el equipo.
- [ ] Revisión cruzada humana de Javi acreditada.
- [ ] Enlace desde `docs/INDEX.md` comprobado en la rama final del PR.

## 8. Referencias

- [Issue G-04 — Sprint Planning B (#42)](https://github.com/JCRbit/skillmatch/issues/42)
- [Milestone M2 — Demo v1 del flujo completo](https://github.com/JCRbit/skillmatch/milestone/2)
- [Roadmap de seis semanas](ROADMAP_6_WEEKS.md)
- [Definition of Done](DEFINITION_OF_DONE.md)
- [Índice de documentación](INDEX.md)

---

*Documento de planificación y seguimiento. Las estimaciones proceden de las issues de GitHub; los estados reflejan la consulta del backlog indicada y no sustituyen la validación individual de los criterios de aceptación.*
