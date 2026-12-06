# [V-03] Sprint Review C — Preparación y Acta (`M4 · Release candidate`)

## 1. Propósito, alcance y cronología de la sesión

- **Issue:** `#94` (`[V-03] Sprint review C con stakeholders (30–45 min): demo del release candidate; preparación y acta (solo P0 y documentación tras el feedback)`)
- **Hito / Sprint:** `M4 · Release candidate` · Sprint C (30 nov – 4 dic 2026)
- **Revisor cruzado:** Javi · **Facilitación / PO:** Vanessa García Guadalupe
- **Duración prevista:** 30–45 minutos
- **Dependencia:** `#82` (`[P-07] Despliegue de demo accesible por URL (+ health, versión, rollback a imagen anterior)`)
- **Objetivo:** Presentar el *Release Candidate* de SkillMatch (flujo E2E candidato ↔ empresa, entrevista estructurada, dashboard de empresa por pestañas, persistencia real de intereses, privacidad/explicabilidad, auditoría legacy `R-02` y despliegue `P-07` / `ADR-0010` / `DEMO_RUNBOOK.md`), recoger el feedback de los stakeholders y clasificarlo en **P0 / no-P0 / backlog futuro**, aplicando la regla de que **tras el feedback solo entran cambios P0 y documentación/presentación**.

---

## 2. Seguimiento con Stakeholders (Eraneos) y contexto de entrega

| Línea de seguimiento | Stakeholder (Eraneos) | Contacto | Foco de revisión en `M4` |
| :--- | :--- | :--- | :--- |
| **1. Técnico** | **Jesús Parra** | `jesus.parra@eraneos.com` | Solidez del *Release Candidate*, persistencia en API, flujo de entrevistas, estabilidad de datos (`Q-04` / `#92`) y despliegue/rollback (`P-07` / `#82`, `ADR-0010`, `DEMO_RUNBOOK.md`). |
| **2. Transversal** | **Teresa Morón** | `teresa.moron@eraneos.com` | Privacidad desde el diseño, consentimiento en *mutual match*, explicabilidad basada en evidencias, gobernanza (`G-08` / `#93`) y cierre documental (`R-02` / `#88`, `R-04` / `#89`). |
| **3. Apoyo** | **Adriana Narváez** | `adriana.narvaez@eraneos.com` | Preparación de ensayos (7–9 dic), narrativa de presentación y defensa final, y coordinación de cierre del equipo. |

---

## 3. Preparación y guion de la demo del Release Candidate (30–45 min)

### Qué se presenta en `M4`

1. **Recorrido E2E del Release Candidate:** registro/acceso, perfil y dashboard de empresa por pestañas (`Perfil`, `Vacantes`, `Encaje`, `Solicitudes`), vacantes y encaje explicable, entrevista estructurada, persistencia real del interés del candidato en API (`#92` / `Q-04`) y *mutual match* con liberación de contacto consentida.
2. **Disponibilidad, despliegue y respaldo (`P-07` / `#82`):** comprobación de salud (`/health`), versión, configuración de despliegue/preview (`render.yaml`, `ADR-0010`) y operativa reproducible en `docs/DEMO_RUNBOOK.md`.
3. **Auditoría, calidad y documentación (`R-02`, `R-04`, `G-08`):** cierre documental de reutilización legacy (`#88`), mazo base de presentación (`#89`) y acuerdos de retrospectiva del Sprint C (`#93`) para los ensayos del 7–9 de diciembre.

### Límites honestos y regla tras el feedback

- **Límites honestos declarados:** los componentes de IA/asistencia/entrevista se presentan con supervisión humana, trazabilidad y garantías de privacidad sin presentar métricas de producción no declaradas ni automatización ciega.
- **Regla post-feedback (alcance estricto):** tras la Sprint Review C, **solo se abordan incidencias clasificadas como P0** (bloqueantes del flujo de demo o disponibilidad) y **mejoras de documentación/presentación** de cara a los ensayos del 7–9 de diciembre.

### Guion tipo de la sesión (35–40 minutos)

| Tramo | Duración | Contenido |
| :--- | :--- | :--- |
| **1. Contexto y alcance de `M4`** | 5 min | Estado del *Release Candidate*, estado de `#82` (`[P-07]`) y límites honestos de la entrega. |
| **2. Demo E2E del Release Candidate** | 15 min | Recorrido completo del flujo candidato ↔ empresa, entrevista, persistencia de interés y *mutual match*. |
| **3. Feedback y preguntas** | 12 min | Observaciones técnicas, transversales y de presentación por parte de los stakeholders. |
| **4. Clasificación y acuerdos de cierre** | 5–8 min | Etiquetado del feedback en **P0 / no-P0 / backlog futuro** y confirmación de que solo entran P0 y documentación. |

---

## 4. Feedback y Acta de Sprint Review C

### Resultado del feedback

No se registraron observaciones ni comentarios de los stakeholders durante la Sprint Review C. Por tanto, no hay elementos que clasificar o incorporar como P0, no-P0 o tareas futuras del backlog.

### Acta y acuerdos de cierre

- **Fecha de sesión / registro:** 2026-12-04 / 2026-12-05
- **Estado de dependencia `#82` (`[P-07]`):**
  - **Frontend:** desplegado en Railway — `https://skillmatch-web.up.railway.app`.
  - **Backend:** desplegado en Railway — `https://api-skillmatch.up.railway.app`.
  - **Health check:** verificado correctamente — el endpoint `/ready` devuelve `status: ok`.
  - **Base de datos:** incluida en la comprobación de readiness.
  - **Commit desplegado en Railway:** `344d890098132ebca531d5703ff357fba4b9fe0a`.
  - **Rollback/fallback:** procedimiento pendiente de documentar y verificar.
- **Regla confirmada:** Tras la revisión, el alcance queda limitado a incidencias P0 y actualizaciones de documentación y presentación.
- **Seguimiento:** No se identificaron acciones adicionales derivadas del feedback de los stakeholders.

_Nota: Este documento no contiene credenciales, tokens de acceso ni secretos de despliegue._
