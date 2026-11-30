# [V-01] Sprint Review A — Preparación y Acta (`M1 · Esqueleto andante`)

## 1. Propósito, alcance y cronología de la sesión

- **Hito:** `M1 · Esqueleto andante` (semana de desarrollo del 16 al 22 de noviembre de 2026)
- **Duración prevista:** 30–45 minutos por bloque de revisión
- **Asistencia:** Equipo completo de SkillMatch junto con los *stakeholders* de **Eraneos** (técnico, transversal y apoyo)
- **Contexto cronológico (`M0` vs. arranque de `M1`):** Las sesiones iniciales de los días **03/11/2026 (S1)** y **10/11/2026 (S2)** correspondieron a la fase previa de definición de producto, auditoría *legacy* y reorientación del alcance (`M0`), varias semanas antes de escribir código de producto. El **desarrollo efectivo de Sprint A (`M1`)** arrancó la semana del **16/11/2026**, revisándose su esqueleto funcional en la sesión del **17/11/2026 (S3)** y cerrando su transición hacia `M2` en las sesiones del **23–24/11/2026 (S4)**.
- **Objetivo:** Presentar el esqueleto funcional del sistema, contrastar la arquitectura, el enfoque ético/transversal y la organización del equipo frente a los límites honestos de `M1`, y recoger el feedback recibido para su posterior formalización en el backlog antes de avanzar hacia `M2 · Demo v1 del flujo completo`.

---

## 2. Calendario oficial de seguimiento con Stakeholders (Eraneos)

Las revisiones y seguimientos se organizan en **tres líneas diferenciadas**:

| Línea de seguimiento | Stakeholder (Eraneos) | Contacto | Franja horaria | Sesiones `M0` (definición) y `M1` (Sprint A) | Próximas sesiones previstas (`M2`–`M3`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Técnico** | **Jesús Parra** | `jesus.parra@eraneos.com` | 09:30 – 10:30 | S1 (`M0`): `03/11/2026`<br>S2 (`M0`): `10/11/2026`<br>S3 (`M1`): `17/11/2026`<br>S4 (`M1`→`M2`): `23/11/2026` | S5: `30/11/2026`<br>S6: `07/12/2026` *(si es necesario)* |
| **2. Transversal** | **Teresa Morón** | `teresa.moron@eraneos.com` | 13:30 – 14:30 | S1 (`M0`): `03/11/2026`<br>S2 (`M0`): `10/11/2026`<br>S3 (`M1`): `17/11/2026`<br>S4 (`M1`→`M2`): `24/11/2026` | S5: `01/12/2026`<br>S6: `07/12/2026` *(si es necesario)* |
| **3. Apoyo** | **Adriana Narváez** | `adriana.narvaez@eraneos.com` | 09:00 – 10:00 | S1 (`M0`): `03/11/2026`<br>S2 (`M0`): `10/11/2026`<br>S3 (`M1`): `17/11/2026`<br>S4 (`M1`→`M2`): `24/11/2026` | S5: `01/12/2026` *(figura como `01NOV26` en calendario original)* |

---

## 3. Preparación y guion común de la demo (`M1 · Esqueleto andante`)

### Qué se presenta en `M1`
1. **Bloque Técnico (Jesús Parra):** Estructura del repositorio (`backend` + `frontend`), modelo de datos inicial, contratos OpenAPI, autenticación/rutas protegidas y validaciones/checks de calidad. Organización del equipo, roles/RACI, ritmo de entrega por hitos (`M1` → `M4`), gestión de bloqueos y seguimiento de avances.
2. **Bloque Transversal (Teresa Morón):** Problema y propuesta de valor, narrativa `v0`, separación estricta entre requisitos esenciales, deseables y condiciones objetivas, privacidad por diseño y gobernanza IA (`GDPR` / `EU AI Act`).
3. **Bloque de Apoyo (Adriana Narváez):** Apoyo a las sesiones de Jesús Parra y Teresa Morón, y soporte para la posterior presentación del proyecto en nuestros portfolios.

### Límites honestos declarados en `M1`
- Se muestra un **esqueleto andante** y la base arquitectónica/documental, no el flujo completo extremo a extremo ni el motor definitivo de *matching* y evaluación de evidencia.

### Guion tipo por sesión (35–40 minutos)

| Tramo | Duración | Contenido |
| :--- | :--- | :--- |
| **1. Contexto y alcance de `M1`** | 5 min | Objetivo del hito, distinción entre definición inicial (`M0`) y avances técnicos de Sprint A (`M1`), y límites honestos actuales. |
| **2. Demo / revisión focalizada** | 15 min | Muestra práctica adaptada al foco del stakeholder (técnico, transversal o apoyo). |
| **3. Feedback y preguntas** | 12 min | Observaciones, riesgos detectados y recomendaciones del stakeholder. |
| **4. Acuerdos y trazabilidad al backlog** | 5–8 min | Priorización (`MUST` / `SHOULD`) y registro de acciones para su creación como *issues* en el siguiente *backlog refinement* y `[G-04]`. |

---

## 4. Actas por Stakeholder (`M0` y `M1 · Esqueleto andante`)

> **Nota de trazabilidad:** Las acciones propuestas en las tablas siguientes recogen los acuerdos alcanzados en cada sesión. Su desglose y apertura formal como *issues* de GitHub se ejecuta en la sesión posterior de **refinamiento de backlog (*backlog refinement*)** y en la planificación del siguiente sprint (`[G-04]`), evitando referencias a *issues* aún no creados en el momento de la reunión.

### 4.1. Bloque 1 — Stakeholder Técnico: Jesús Parra (`jesus.parra@eraneos.com`)

- **Fechas registradas:** `03/11/2026` (S1 · `M0`) · `10/11/2026` (S2 · `M0`) · `17/11/2026` (S3 · `M1`)
- **Franja:** 09:30 – 10:30
- **Asistentes:** Equipo SkillMatch + Jesús Parra (Eraneos)
- **Temas revisados:**
  - En S1–S2 (`M0`): replanteamiento del enfoque del proyecto, acotación de alcance MVP y definición de hitos esenciales (`MUST`).
  - En S3 (`M1`): arquitectura base del esqueleto (`backend` y `frontend`), contratos de API y autenticación/autorización por rol (`talento` / `empresa`).
- **Acuerdos y feedback técnico para refinamiento de backlog:**

| ID | Feedback / Observación técnica | Prioridad | Acción propuesta para *backlog refinement* | Responsable | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `TEC-01` | Se replantea el proyecto durante la fase inicial (`M0`) antes del arranque del código | MUST | Redefinición de alcance e hitos `M1` (*Esqueleto andante*) y apertura de *issues* base en refinamiento de backlog | Equipo SkillMatch | En curso |

---

### 4.2. Bloque 2 — Stakeholder Transversal: Teresa Morón (`teresa.moron@eraneos.com`)

- **Fechas registradas:** `03/11/2026` (S1 · `M0`) · `10/11/2026` (S2 · `M0`) · `17/11/2026` (S3 · `M1`)
- **Franja:** 13:30 – 14:30
- **Asistentes:** Equipo SkillMatch + Teresa Morón (Eraneos)
- **Temas revisados:**
  - En S1–S2 (`M0`): revisión del nuevo enfoque del proyecto y validación de la viabilidad de la nueva dirección.
  - En S3 (`M1`): claridad del problema y propuesta de valor, enfoque junior, explicabilidad sin caja negra y límites éticos/legales (`GDPR` / `EU AI Act`).
- **Acuerdos y feedback transversal para refinamiento de backlog:**

| ID | Feedback / Observación transversal | Prioridad | Acción propuesta para *backlog refinement* | Responsable | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `TRV-01` | Se emplaza a próximas reuniones tras el cambio de dirección del proyecto en `M0` | MUST | Ajuste de narrativa `v0` (`[R-03]`) y criterios transversales de `M1` (*Esqueleto andante*) en el refinamiento de backlog | Equipo SkillMatch | En curso |

---

### 4.3. Bloque 3 — Stakeholder de Apoyo: Adriana Narváez (`adriana.narvaez@eraneos.com`)

- **Fechas registradas:** `03/11/2026` (S1 · `M0`) · `10/11/2026` (S2 · `M0`) · `17/11/2026` (S3 · `M1`)
- **Franja:** 09:00 – 10:00
- **Asistentes:** Equipo SkillMatch + Adriana Narváez (Eraneos)
- **Temas revisados:**
  - Dinámica del equipo, organización por hitos (`M1` → `M4`), gestión de dependencias y seguimiento de avances.
  - Concretamos que la dirección correcta de estas sesiones será dar soporte a las otras partes del proyecto y apoyo en la parte emocional del mismo, revisando semanalmente la estabilidad del proyecto y los posibles inconvenientes.
- **Acuerdos y acciones de seguimiento:**

| ID | Observación / Punto de apoyo | Prioridad | Acción propuesta para *backlog refinement* | Responsable | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `APO-01` | Aparte del soporte al proyecto, nos reforzará la parte de exposición y gestión en nuestros portfolios | SHOULD | Seguimiento semanal de estabilidad, bloqueos y preparación de portfolio (a formalizar en `[G-04]` / *backlog refinement*) | Equipo SkillMatch | En curso |

---

## 5. Síntesis de cierre de `M1` y paso a `M2`

- Todos los hallazgos de las tres líneas de *stakeholders* (**Jesús Parra**, **Teresa Morón** y **Adriana Narváez**) quedan consolidados para su formalización como *issues* durante el **refinamiento de backlog** y para alimentar **`[G-04]` (`Sprint Planning B`)**, orientando el alcance de **`M2 · Demo v1 del flujo completo`**.