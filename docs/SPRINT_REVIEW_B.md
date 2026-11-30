# [V-02] Sprint Review B — Preparación y Acta (`M2 · Demo v1 del flujo completo`)

## 1. Propósito, alcance y cronología de la sesión

- **Hito:** `M2 · Demo v1 del flujo completo` (periodo de desarrollo del 23 al 29 de noviembre de 2026)
- **Duración prevista:** 30–45 minutos por bloque de revisión
- **Asistencia:** Equipo completo de SkillMatch junto con los *stakeholders* de **Eraneos** (técnico, transversal y apoyo)
- **Contexto cronológico (`M1` → `M2` → `M3`):** Tras consolidar el esqueleto funcional en Sprint A (`M1`, semana del 16 al 22 de noviembre) y celebrar las sesiones de cierre y transición del **23–24/11/2026 (`S4`)**, el equipo ejecutó el desarrollo de Sprint B (`M2`, del **23 al 29 de noviembre**) enfocado en el flujo bidireccional candidato ↔ empresa. Las sesiones de seguimiento de los días **30/11/2026 y 01/12/2026 (`S5`)** consolidan el cierre de `M2` y marcan el arranque de `M3` rumbo al *feature freeze* del **7 de diciembre (`D-10`)**.
- **Objetivo:** Presentar los avances de la demo `v1` del flujo completo, validar los controles de privacidad por diseño (consentimiento granular y proyección seudonimizada), contrastar la explicabilidad por requisito y evidencia frente a los límites honestos pendientes para `M3`, y recoger el *feedback* para su formalización en el refinamiento de *backlog*.

---

## 2. Calendario oficial de seguimiento con Stakeholders (Eraneos)

Las revisiones y seguimientos se organizan en **tres líneas diferenciadas**:

| Línea de seguimiento | Stakeholder (Eraneos) | Contacto | Franja horaria | Sesiones de transición y revisión `M2` | Próximas sesiones previstas (`M3`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Técnico** | **Jesús Parra** | `jesus.parra@eraneos.com` | 09:30 – 10:30 | S4 (`M1`→`M2`): `23/11/2026`<br>S5 (`M2`→`M3`): `30/11/2026` | S6 (`M3`): `07/12/2026` *(si es necesario)* |
| **2. Transversal** | **Teresa Morón** | `teresa.moron@eraneos.com` | 13:30 – 14:30 | S4 (`M1`→`M2`): `24/11/2026`<br>S5 (`M2`→`M3`): `01/12/2026` | S6 (`M3`): `07/12/2026` *(si es necesario)* |
| **3. Apoyo** | **Adriana Narváez** | `adriana.narvaez@eraneos.com` | 09:00 – 10:00 | S4 (`M1`→`M2`): `24/11/2026`<br>S5 (`M2`→`M3`): `01/12/2026` *(figura como `01NOV26` en calendario original)* | Seguimiento continuo hasta defensa final |

---

## 3. Preparación y guion común de la demo (`M2 · Demo v1 del flujo completo`)

### Qué se presenta en `M2`
1. **Bloque Técnico (Jesús Parra):**
   - Consolidación de CRUDs (`[B-03]`, `[B-04]`, `[F-03]`), alta manual de proyectos y revisión de evidencias (`[S-06]`, `[S-07]`, `[F-04]`).
   - Motor de ficha de encaje por requisito y API de *matching* con cobertura de evidencia (`[M-01]`, `[M-02]`), más comparador de 3 *role cards* (`[F-05]`).
   - Consentimiento granular (`[B-05]`), proyección seudonimizada por *allowlist* (`[B-06]`), interés idempotente, match mutuo y liberación de contacto verificada en servidor (`[B-07]`, `[F-06]`–`[F-09]`).
2. **Bloque Transversal (Teresa Morón):**
   - Garantías de privacidad desde el diseño (*blind hiring*, cero fuga de PII antes del match mutuo) y explicabilidad basada en requisitos y evidencias sin decisión automatizada ni promesas de contratación.
   - Banco de preguntas y rúbrica estructurada de entrevista (`[A-04]`) y guion reproducible de demo `v1` (`[R-05]`).
3. **Bloque de Apoyo (Adriana Narváez):**
   - Coordinación del equipo en el paso de `M2` a `M3`, gestión de cargas de revisión cruzada (*WIP* de PRs) y enfoque de narrativa para los *portfolios* individuales.

### Límites honestos declarados en `M2`
- Se demuestra el flujo bidireccional candidato ↔ empresa con privacidad y explicabilidad determinista/estructurada **sin IA generativa obligatoria**.
- Quedan fuera de `M2` (planificados para `M3`, 30 nov.–7 dic.): índice vectorial embebido (`[E-01]`, `[M-03]`), *dataset* sintético v2 y *Gold set* con métricas `Recall@k / NDCG / MRR` (`[S-08]`, `[E-02]`), auditoría de sesgo contrafactual (`[E-04]`), RAG acotado con citas (`[A-01]`, `[A-02]`) y flujo de entrevista en LangGraph con supervisión humana (`[A-03]`, `[A-05]`).
- Cualquier pendiente crítico de los flujos P0 de `M2` activa la **regla de *gating*** (`ROADMAP_6_WEEKS.md`), recortando tareas `SHOULD`/`COULD` (`[S-09]`, `[S-10]`, `[E-03]`, `[A-07]`) para proteger el *feature freeze* del 7 de diciembre (`D-10`).

### Guion tipo por sesión (35–40 minutos)

| Tramo | Duración | Contenido |
| :--- | :--- | :--- |
| **1. Contexto y alcance de `M2`** | 5 min | Evolución desde el esqueleto de `M1` hasta la demo `v1` de `M2` y límites honestos respecto a `M3`. |
| **2. Demo / revisión focalizada** | 15 min | Recorrido práctico adaptado al foco del stakeholder (técnico, transversal o apoyo). |
| **3. Feedback y preguntas** | 12 min | Observaciones, riesgos detectados y recomendaciones antes del *feature freeze*. |
| **4. Acuerdos y trazabilidad al backlog** | 5–8 min | Priorización (`MUST` / `SHOULD`) y registro de acciones para su apertura como *issues* en el siguiente *backlog refinement* y planificación de `M3`. |

---

## 4. Actas por Stakeholder (`M2 · Demo v1 del flujo completo`)

> **Nota de trazabilidad:** Las acciones propuestas en las tablas siguientes recogen los acuerdos alcanzados en cada sesión. Su desglose y apertura formal como *issues* de GitHub se ejecuta en la sesión posterior de **refinamiento de backlog (*backlog refinement*)** y en la planificación del Sprint C (`M3`), evitando referencias a *issues* aún no creados en el momento de la reunión.

### 4.1. Bloque 1 — Stakeholder Técnico: Jesús Parra (`jesus.parra@eraneos.com`)

- **Fechas registradas:** `23/11/2026` (`S4` · transición `M1`→`M2`) y `30/11/2026` (`S5` · cierre `M2` / arranque `M3`)
- **Franja:** 09:30 – 10:30
- **Asistentes:** Equipo SkillMatch + Jesús Parra (Eraneos)
- **Temas revisados:**
  - Sincronización de contratos entre *backend* (`openapi.json`) y *frontend* (`[F-03]`, `[F-04]`–`[F-09]`), migraciones Alembic y cobertura de pruebas unitarias y de API.
  - Orden de revisión de PRs abiertas y criterios de estabilización antes del *feature freeze* del 7 de diciembre (`D-10`).
- **Acuerdos y feedback técnico para refinamiento de backlog:**

| ID | Feedback / Observación técnica | Prioridad | Acción propuesta para *backlog refinement* | Responsable | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `V02-TEC-01` | Consolidar contratos OpenAPI y pruebas E2E/integración de los flujos `M2` antes de añadir capas de IA en `M3` | MUST | Priorizar cierre de PRs de integración `M2` y abrir *issues* de validación de contrato en el refinamiento de backlog | Equipo técnico SkillMatch | En curso |

---

### 4.2. Bloque 2 — Stakeholder Transversal: Teresa Morón (`teresa.moron@eraneos.com`)

- **Fechas registradas:** `24/11/2026` (`S4` · transición `M1`→`M2`) y `01/12/2026` (`S5` · cierre `M2` / arranque `M3`)
- **Franja:** 13:30 – 14:30
- **Asistentes:** Equipo SkillMatch + Teresa Morón (Eraneos)
- **Temas revisados:**
  - Verificación de privacidad por diseño: consentimiento granular (`[B-05]`), proyección seudonimizada sin PII (`[B-06]`) y liberación de contacto solo tras match mutuo confirmado (`[B-07]`).
  - Claridad en la explicación del encaje por requisito/evidencia y alineación con el marco `GDPR` / `EU AI Act` (`[R-01]`).
- **Acuerdos y feedback transversal para refinamiento de backlog:**

| ID | Feedback / Observación transversal | Prioridad | Acción propuesta para *backlog refinement* | Responsable | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `V02-TRV-01` | Asegurar que la demo `v1` y la documentación expliquen con total transparencia qué hace el *matching* y qué queda sujeto a supervisión humana | MUST | Incorporar criterios de explicabilidad y límites del *score* en el guion de demo (`[R-05]`) y en `[R-01]` durante el refinamiento de backlog | Equipo SkillMatch | En curso |

---

### 4.3. Bloque 3 — Stakeholder de Apoyo: Adriana Narváez (`adriana.narvaez@eraneos.com`)

- **Fechas registradas:** `24/11/2026` (`S4` · transición `M1`→`M2`) y `01/12/2026` (`S5` · cierre `M2` / arranque `M3`)
- **Franja:** 09:00 – 10:00
- **Asistentes:** Equipo SkillMatch + Adriana Narváez (Eraneos)
- **Temas revisados:**
  - Gestión de ritmo de trabajo y bloqueos del equipo en la transición de `M2` hacia la recta final de `M3`–`M4`.
  - Enfoque de presentación individual y puesta en valor del trabajo técnico y de gobernanza en *portfolios*.
- **Acuerdos y acciones de seguimiento:**

| ID | Observación / Punto de apoyo | Prioridad | Acción propuesta para *backlog refinement* | Responsable | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `V02-APO-01` | Mantener el control semanal de bloqueos/carga de PRs y estructurar evidencias clave para los *portfolios* individuales | SHOULD | Registrar acuerdos de cadencia y material de apoyo de *portfolio* en el refinamiento de backlog y retrospectiva (`[G-07]`) | Equipo SkillMatch | En curso |

---

## 5. Síntesis de cierre de `M2` y paso a `M3`

- Todos los hallazgos de las tres líneas de *stakeholders* (**Jesús Parra**, **Teresa Morón** y **Adriana Narváez**) quedan consolidados para su formalización como *issues* durante el **refinamiento de backlog** y para alimentar la planificación del **Sprint C (`M3 · Evaluación de IA, RAG y feature freeze`)**, manteniendo activa la regla de *gating* del cierre de `M2` para proteger la fecha de corte del **7 de diciembre (`D-10`)**.