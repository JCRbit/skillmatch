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
