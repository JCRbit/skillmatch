<p align="center">
  <img src=".github/assets/banner-github.jpg" alt="SkillMatch banner" width="100%" />
</p>

<h1 align="center">SkillMatch</h1>

<p align="center">
  <strong>Matching profesional bidireccional basado en competencias demostrables</strong><br/>
  <em>Bidirectional professional matching based on demonstrable competencies</em>
</p>

<p align="center">
  <a href="https://github.com/JCRbit/skillmatch/actions/workflows/ci.yml"><img src="https://github.com/JCRbit/skillmatch/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI" /></a>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React_19-frontend-61DAFB?logo=react&logoColor=111827" alt="React" />
  <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/Docker-local_dev-2496ED?logo=docker&logoColor=white" alt="Docker" />
</p>

<p align="center">
  <a href="#visión--vision">Visión</a> •
  <a href="#problema-y-propuesta-de-valor--problem--value-proposition">Valor</a> •
  <a href="#alcance-y-límites-honestos--scope--honest-limits">Alcance</a> •
  <a href="#guion-de-demo-5-minutos--5-minute-demo-script">Demo</a> •
  <a href="#arquitectura--architecture">Arquitectura</a> •
  <a href="#equipo-y-forma-de-trabajo--team--workflow">Equipo</a> •
  <a href="#quickstart-local">Quickstart</a> •
  <a href="#documentación--documentation">Docs</a>
</p>

> **Codename provisional:** `SkillMatch` (validar nombre antes de uso comercial externo: `docs/PRODUCT_NAME_DECISION.md`).  
> **Estado:** MVP en desarrollo activo (pre-release).  
> **Datos:** demo y pruebas con **datos sintéticos**; no usar CVs reales, secretos ni PII en Git.

---

## Visión / Vision

**ES.** SkillMatch conecta talento junior y empresas mediante **evidencias de competencias**, no solo títulos o años de experiencia. El sistema genera un encaje explicable por requisito, con privacidad por diseño, consentimiento granular y supervisión humana. La IA asiste; no decide contrataciones.

**EN.** SkillMatch connects junior talent and companies through **competency evidence**, not just degrees or years of experience. The system produces requirement-level explainable fit, with privacy by design, granular consent, and human oversight. AI assists; it does not make hiring decisions.

---

## Problema y propuesta de valor / Problem & Value Proposition

### Problema / Problem
- **Filtrado por señales débiles:** perfiles junior descartados por años/títulos, no por competencias demostrables.
- **Opacidad:** candidatos sin feedback accionable; empresas con ruido y riesgo de sesgo.
- **Privacidad tardía:** exposición de datos personales antes de interés mutuo.
- **IA riesgosa:** automatización opaca puede amplificar sesgos o tomar decisiones indebidas.

### Propuesta de valor / Value proposition
| Pilar | ES | EN |
|---|---|---|
| **Evidencia verificable** | Skills normalizadas (catálogo curado + referencia ESCO) y evidencias confirmadas/retiradas por el candidato. | Normalized skills (curated catalog + ESCO reference) and candidate-confirmed/withdrawn evidence. |
| **Explicabilidad por requisito** | Ficha por requisito (cumplido/parcial/pendiente/no cumplido), cobertura de evidencia y 3 pasos accionables. | Requirement-level fit (met/partial/pending/not met), evidence coverage, and 3 actionable next steps. |
| **Privacidad por diseño** | Vista inicial seudonimizada (allowlist); contacto solo tras interés mutuo verificado en servidor + consentimiento. | Pseudonymized initial view (allowlist); contact revealed only after server-verified mutual interest + consent. |
| **IA acotada y supervisada** | RAG con ACL, citas y “no lo sé”; sin decisiones automatizadas de contratación/rechazo (NFR-008). | RAG with ACL, citations, and no-knowledge; no automated hiring/rejection decisions (NFR-008). |

---

## Alcance y límites honestos / Scope & Honest Limits

- **Cobertura de evidencia ≠ probabilidad de contratación:** mide requisitos cubiertos/evaluados con evidencia confirmada; no es score global opaco.
- **Sin porcentajes opacos de afinidad:** la UI muestra coincidencias por requisito, brechas y evidencias.
- **Sin scraping externo, parsing automático de CV PDF ni auto-apply:** vacantes por formulario estructurado; evidencias revisadas por usuarios; Apply Copilot fuera de alcance.
- **Datos 100% sintéticos en demo/tests:** perfiles, empresas, vacantes y evaluación usan datasets sintéticos controlados.
- **IA de empleo de alto riesgo (EU AI Act):** diseño con transparencia, trazabilidad, gobernanza de datos y supervisión humana. Esto no es dictamen jurídico.
- **Contacto solo con interés mutuo verificado en servidor** y consentimiento explícito, con auditoría.

---

## Guion de demo (5 minutos) / 5-Minute Demo Script

| Tiempo | Bloque | Qué mostrar | Mensaje clave |
|---|---|---|---|
| 0:00–0:45 | Problema y enfoque | Portada / reglas de privacidad | Evidencia primero, identidad después. |
| 0:45–2:00 | Perfil junior y evidencia | Candidato, skills normalizadas, confirmación de evidencia | Nada inferido entra sin revisión humana; audit trail. |
| 2:00–3:15 | Vacante y matching explicable | Vacante estructurada, vista seudonimizada, ficha por requisito | Cobertura de evidencia, sin nombre/correo inicial. |
| 3:15–4:15 | Interés mutuo y privacidad | Interés unilateral → mutuo + consentimiento → contacto | Contacto solo tras verificación server-side. |
| 4:15–5:00 | IA acotada y límites | RAG con citas/no-context refusal, cierre gobernanza | Sin decisiones autónomas, tenant isolation, datos sintéticos. |

---

## Estado del proyecto / Project Status

### Integrado en `main` (alto nivel)
- **Plataforma:** FastAPI + SQLAlchemy async + Alembic + PostgreSQL, Docker Compose, CI (lint/tests/mypy/migrations/contract/infra/security/docs).
- **Auth/RBAC:** registro/login, roles, autorización base.
- **Candidatos:** perfil, skills, preferencias, visibilidad, consentimiento granular.
- **Empresas/Vacantes:** CRUD empresa/vacante, validaciones.
- **Evidencias:** proyectos manuales, propuestas y revisión con audit trail/snapshots.
- **Matching/Evaluación:** M-01 fit card por requisito, M-03 señal semántica auxiliar, E-01 benchmark embeddings, E-02 gold set + harness (Recall@k/NDCG/MRR).
- **RAG (prep):** guardrails ACL/citas/no-knowledge; PR #163 en revisión (CI verde).
- **Frontend:** shell React+TS+Vite, auth base, rutas protegidas, panel empresa.

### En integración
Cola viva: [Pull Requests](https://github.com/JCRbit/skillmatch/pulls). Priorizar PRs aprobadas/mergeables y resolver conflictos de README/frontend.

### Fuera de MVP
Scraping, parsing automático CV PDF, auto-apply, portal centros formativos, publicación de prácticas sin marco legal validado, infra distribuida prematura (Kafka/Spark/K8s).

---

## Arquitectura / Architecture

```mermaid
flowchart LR
  subgraph Clients
    C[Candidate Web]
    CO[Company Web]
  end
  subgraph Frontend
    FE[React + TypeScript + Vite]
  end
  subgraph Backend[FastAPI Modular Monolith]
    API[REST API / OpenAPI]
    ID[identity]
    CAN[candidates]
    COM[companies/jobs]
    MAT[matching]
    RAG[rag]
    AUD[audit/lifecycle]
  end
  subgraph Data
    PG[(PostgreSQL\nSource of Truth)]
    V[(Vector Index\nembedded / future Qdrant)]
  end
  subgraph AI[AI Adapters]
    EMB[Embedding Adapter]
    LLM[LLM Adapter\noptional, guarded]
  end

  C --> FE
  CO --> FE
  FE --> API
  API --> ID
  API --> CAN
  API --> COM
  API --> MAT
  API --> RAG
  API --> AUD
  CAN --> PG
  COM --> PG
  MAT --> PG
  MAT --> V
  RAG --> V
  RAG --> PG
  MAT --> EMB
  RAG --> LLM
  AUD --> PG
```

**Principios:** PostgreSQL fuente de verdad; autorización en servidor; explicabilidad antes que opacidad; privacidad por diseño; AI guardrails (ACL antes de recuperar, citas, no-knowledge, datos externos no confiables).

---

## Equipo y forma de trabajo / Team & Workflow

| Persona | Rol | Foco principal |
|---|---|---|
| Vanessa (garciaguadalupevanessa-bit) | PO | Alcance, prioridad, criterios de aceptación, validación producto |
| Javier (JCRbit) | SM / técnico | Flujo, bloqueos, calidad de proceso, contribución técnica |
| Juan Manuel (juandelaf1) | Datos / Matching / IA eval | Embeddings, matching, evaluación, RAG guardrails, docs técnicos |
| Isabela (Isabela-Tellez) | Frontend / UX | Flujos candidato/empresa, UI, integración frontend |
| Luis (luiselallali18-hub) | Backend / integración | API, esquema/migraciones, permisos, integración |

**Forma de trabajo:** ramas cortas por issue, PR a `main`, CI verde, review humano, DoD (`docs/DEFINITION_OF_DONE.md`), trazabilidad `Refs/Closes #n`, sin PII/secretos.

---

## Quickstart local

### Requisitos
- Docker + Docker Compose
- Git
- (Opcional) Python 3.12 + uv (backend local)
- (Opcional) Node.js 24+ (frontend local)

### 1) Configurar
```bash
git clone https://github.com/JCRbit/skillmatch.git
cd skillmatch
cp .env.example .env
# Configura POSTGRES_PASSWORD y SKILLMATCH_AUTH_SERVICE_SECRET
```

### 2) Levantar stack
```bash
docker compose up --build -d
docker compose exec api alembic upgrade head
```

| Servicio | URL |
|---|---|
| Frontend | http://127.0.0.1:5173 |
| API | http://127.0.0.1:8000 |
| Docs API (non-prod) | http://127.0.0.1:8000/docs |
| Health | http://127.0.0.1:8000/health |
| Ready | http://127.0.0.1:8000/ready |
| Version | http://127.0.0.1:8000/version |

### 3) Calidad backend
```bash
cd backend
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest -q
```

### 3) Seed sintético (opcional)
```bash
docker compose exec api python -m skillmatch.cli.seed --dataset /app/data/synthetic/v1 --dry-run
docker compose exec api python -m skillmatch.cli.seed --dataset /app/data/synthetic/v1
```

### 4) Comprobar la instalación desde cero

Desde una máquina limpia, ejecuta `bash scripts/verify_clean_install.sh`. El script utiliza un
proyecto Compose aislado, aplica las migraciones, carga el dataset sintético dos veces, verifica
que la segunda carga no cree filas y comprueba la API y el frontend. Al terminar elimina solo los
contenedores y el volumen de ese proyecto temporal.

---

## Backend, autenticación y roles / Backend, Authentication & Roles

**Stack:** FastAPI sobre Python 3.12, SQLAlchemy async con PostgreSQL 16 (SQLite en pruebas), migraciones
Alembic, contrato OpenAPI versionado en `backend/openapi.json`. El backend vive en `backend/`, con la
lógica de dominio separada en `backend/src/skillmatch/modules/` (identidad, candidatos, empresas,
vacantes, matching, interacciones, entrevista, adversarial) y la capa HTTP en `backend/src/skillmatch/api/`.

### Endpoints de autenticación

| Endpoint | Acceso | Qué hace |
|---|---|---|
| `POST /api/v1/auth/register` | público | Crea una cuenta `talento` (candidato) o `empresa` |
| `POST /api/v1/auth/login` | público | Cambia email y contraseña por un token, la identidad y el rol |
| `GET /api/v1/auth/me` | cualquier cuenta con sesión | La cuenta detrás del token, leída de la base de datos |

Las contraseñas se guardan como hash y el token se firma con `SKILLMATCH_AUTH_SERVICE_SECRET`. En cada
petición protegida se verifica firma y caducidad y **se recarga la cuenta desde la base de datos**: tiene
que existir y estar `active`. La autorización usa el **rol guardado en la base de datos**, así que un rol
falseado en el token, aunque la firma sea válida, no escala permisos. Nada que el cliente envíe por su
cuenta (cabeceras, ids, roles en el cuerpo) se usa como identidad ni como permiso.

### Roles

Los nombres del modelo de datos son el vocabulario público: **Candidate = `talento`, Company = `empresa`,
Admin = `admin`**.

- **`talento`:** gestiona su propio perfil, skills, proyectos y matches.
- **`empresa`:** gestiona su propio perfil, sus vacantes y los matches asociados a sus vacantes.
- **`admin`:** rol reservado que no puede crearse mediante el registro público. Tiene acceso a las rutas
  administrativas protegidas para consultar la auditoría y supervisar o recuperar la cola de eliminación.
  Además, las comprobaciones de propiedad de recursos permiten el acceso administrativo cuando se aplica
  `verify_resource_ownership`.

Cada endpoint aplica sus propias restricciones de rol y autorización. La identidad y el rol se obtienen
de la cuenta almacenada en la base de datos; nunca se confía en los valores enviados por el cliente.

Los errores son documentos RFC 9457 (`application/problem+json`), con un identificador de correlación
pero sin detalles internos. Detalle completo en [`docs/AUTHENTICATION.md`](docs/AUTHENTICATION.md).

---

## Privacidad / Privacy

- **Vista seudonimizada:** en el estadio de descubrimiento la empresa ve un perfil sin identidad,
  contacto ni enlaces externos. Es *blind hiring* por diseño, no una opción del cliente.
- **Consentimiento explícito para el contacto:** el contacto de la empresa solo se comparte cuando el
  candidato lo autoriza para ese match concreto. Sin esa autorización, el campo no se sirve.
- **Visibilidad bajo control del candidato:** el perfil nace privado; el candidato decide si las empresas
  pueden descubrirlo y si se muestra su ubicación.
- **Recursos ajenos y recursos inexistentes responden igual:** así una respuesta no sirve para averiguar
  qué identificadores existen.
- **Minimización y borrado:** solo se recoge lo necesario para la finalidad, y la eliminación de cuenta
  pasa por un outbox con confirmaciones por destino (`docs/AUDIT_AND_LIFECYCLE.md`).

### Límites que conviene decir en voz alta

- La primera capa RGPD en el registro y la trazabilidad de consentimiento están documentadas como
  **pendiente post-MVP** en [`docs/SECURITY_PRIVACY.md`](docs/SECURITY_PRIVACY.md), no implementadas.
- El rate limiting es **por proceso**, no distribuido ([`docs/RATE_LIMITING.md`](docs/RATE_LIMITING.md)).
- El conjunto de pruebas mide lo que el código hace, no lo que un despliegue real haría bajo carga.

---

## Pruebas de seguridad / Security Tests

La suite ejecuta **118 pruebas de seguridad** agrupadas en ocho familias, cada una dentro del job
`Code · lint y tests` de CI, de modo que no pueden quedarse pendientes y olvidarse:

| Familia | Qué ataque cubre |
|---|---|
| IDOR / cross-tenant | Enumerar recursos ajenos por su identificador |
| Autenticación y autorización | Suplantar identidad, escalar rol, leer lo ajeno |
| Rate limiting | Fuerza bruta de credenciales y agotamiento del servicio |
| Inyección y fuga en RAG y entrevista | Cambiar la política con texto inyectado; citar datos de otro tenant |
| Errores que no filtran | Extraer información interna por los mensajes de error |
| Registros sin datos personales | Filtrar PII o secretos a los logs |
| Secretos y arranque seguro | Arrancar sin secreto de firma o con uno débil |
| Proyección seudonimizada | Ver campos de identidad en el estadio de descubrimiento |

El barrido de IDOR se **genera a partir del documento OpenAPI** y recorre 27 operaciones sobre seis
parámetros de recurso: si mañana se añade una ruta con un id, el barrido la incluye sin que nadie se
acuerde de añadirla a mano. Tres jobs de CI cubren lo que pytest no puede comprobar: escaneo heurístico
de secretos, `gitleaks` sobre el árbol y la historia, y auditoría de dependencias con `pip-audit` y
`npm audit`.

El informe completo, con cada familia enlazada a su fichero y al job que la ejecuta, y con lo que el
informe **no** demuestra, está en [`docs/SECURITY_TEST_REPORT.md`](docs/SECURITY_TEST_REPORT.md).

---

## Flujo de entrevista en LangGraph / Interview Flow on LangGraph

El flujo de entrevista inicial está implementado como un grafo de LangGraph en
`backend/src/skillmatch/modules/interview/`. El orden de los nodos es un dato del código
(`INTERVIEW_GRAPH`), y los tests lo comparan nodo a nodo: añadir o reordenar un paso rompe la suite en
lugar de colarse.

```
get_context ──▶ prepare_questions ──▶ collect_answers ──▶ generate_feedback
                                                              │
                                                              ▼
                                                          human_review
                                                              │
                                                              ▼
                                                          save_result

     (cualquier nodo que falle) ──▶ error_handling  [terminal]
```

- `get_context` etiqueta las fuentes que el resultado va a citar: perfiles de rol versionados y
  taxonomía de skills. No recupera documentos ni autoriza nada.
- `prepare_questions` construye las preguntas a partir de las skills esenciales del perfil de rol pedido.
- `collect_answers` guarda las respuestas y detecta las que intentan que el asistente decida por una
  persona.
- `generate_feedback` separa lo que el candidato **afirma** de sí mismo (afirmaciones sin verificar) de
  lo que conviene **preparar** (sugerencias).
- `human_review` registra la decisión de una persona sobre el borrador. Sin aprobación, el flujo se
  detiene aquí.
- `save_result` acepta el resultado y se niega si no hubo revisión humana.
- `error_handling` anota el fallo sin descartar lo recogido hasta ese momento.

Tres garantías del criterio de aceptación: las afirmaciones del candidato van marcadas como no
verificadas, la versión y las fuentes quedan registradas, y **ningún nodo decide por una persona**. Lo que
el flujo todavía no hace, y por qué, está en [`docs/INTERVIEW_AGENT_FLOW.md`](docs/INTERVIEW_AGENT_FLOW.md).

---

## Seguridad, privacidad y gobernanza IA / Security, Privacy & AI Governance

- **Privacidad por diseño:** minimización, consentimiento granular, seudonimización inicial, contacto solo tras match mutuo verificado.
- **Seguridad:** validación entrada/salida, RBAC servidor, logs sin secretos/PII, checks CI.
- **IA responsable:** no decisión automática; RAG con ACL/citas/no-knowledge; evaluación y auditoría según docs.
- **Datos:** solo sintéticos en demo/tests. Vulnerabilidades: `SECURITY.md`.

---

## Documentación / Documentation

| Área | Ruta |
|---|---|
| Índice | `docs/INDEX.md` |
| Charter | `docs/PROJECT_CHARTER.md` |
| Requisitos / trazabilidad | `docs/REQUIREMENTS.md`, `docs/REQUIREMENTS_TRACEABILITY.md` |
| Arquitectura / decisiones | `docs/ARCHITECTURE.md`, `docs/DECISION_LOG.md`, `docs/decisions/` |
| Datos / seguridad / IA | `docs/DATA_MODEL.md`, `docs/SECURITY_PRIVACY.md`, `docs/AI_GOVERNANCE.md` |
| Backend / autenticación / roles | `docs/AUTHENTICATION.md`, `backend/openapi.json` |
| Pruebas de seguridad | `docs/SECURITY_TEST_REPORT.md`, `docs/RATE_LIMITING.md`, `docs/ADVERSARIAL_AI_TESTS.md` |
| Entrevista (LangGraph) | `docs/INTERVIEW_AGENT_FLOW.md` |
| Local dev / CI / deploy | `docs/LOCAL_DEVELOPMENT.md`, `docs/CI.md`, `docs/DEPLOYMENT.md` |
| Guion de demo / Render | `docs/DEMO_RUNBOOK.md`, `render.yaml` |
| Calidad / DoD | `docs/QUALITY_GATES.md`, `docs/DEFINITION_OF_DONE.md` |
| Roadmap / equipo | `docs/ROADMAP_6_WEEKS.md`, `docs/RACI.md`, `docs/TEAM_WORKING_AGREEMENT.md` |

---

## Contribución / Contributing

- Lee `AGENTS.md` y `START_HERE.md` antes de cambiar código.
- PR pequeño, con tests, sin PII/secretos, con trazabilidad (`Refs/Closes #n` según DoD).
- No abrir PRs de ruido; consolidar cambios relacionados.

## Licencia / License

Pendiente de confirmación en el repositorio (añadir `LICENSE` si corresponde). / Pending repository confirmation (add `LICENSE` if applicable).
