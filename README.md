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
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License" />
</p>

<p align="center">
  <a href="#-visión--vision">Visión</a> •
  <a href="#-problema-y-propuesta-de-valor--problem--value-proposition">Valor</a> •
  <a href="#-estado-del-proyecto--project-status">Estado</a> •
  <a href="#-arquitectura--architecture">Arquitectura</a> •
  <a href="#-equipo-forma-de-trabajo-y-módulos--team-workflow--modules">Equipo</a> •
  <a href="#-quickstart-local">Quickstart</a> •
  <a href="#-documentación--documentation">Docs</a>
</p>

> **Codename provisional / Provisional codename:** `SkillMatch`. Antes de uso comercial externo, validar nombre/branding (ver `docs/PRODUCT_NAME_DECISION.md`).  
> **Estado / Status:** MVP en desarrollo activo (pre-release). / Active MVP development (pre-release).  
> **Datos / Data:** demo y pruebas con **datos sintéticos**; no usar CVs reales, secretos ni PII en Git.

---

## Visión / Vision

**ES.** SkillMatch conecta talento junior y empresas mediante **evidencias de competencias**, no solo títulos o años de experiencia. El sistema genera un encaje explicable por requisito, con privacidad por diseño, consentimiento granular y supervisión humana. La IA asiste; no decide contrataciones.

**EN.** SkillMatch connects junior talent and companies through **competency evidence**, not just degrees or years of experience. The system produces requirement-level explainable fit, with privacy by design, granular consent, and human oversight. AI assists; it does not make hiring decisions.

---

## Problema y propuesta de valor / Problem & Value Proposition

| Problema (ES) | Propuesta SkillMatch | Problem (EN) | SkillMatch approach |
|---|---|---|---|
| El filtrado junior se basa en señales débiles (título, años). | Matching por requisitos con evidencia y estado (`cumplido/parcial/pendiente/no cumplido`). | Junior screening relies on weak signals. | Requirement-level matching with evidence and status. |
| Los candidatos no entienden por qué no encajan. | Ficha de encaje explicable + siguientes pasos. | Candidates lack actionable feedback. | Explainable fit card + next steps. |
| Las empresas reciben ruido y riesgo de sesgo. | Vista seudonimizada inicial, condiciones objetivas separadas, revisión humana. | Companies get noisy/biased pipelines. | Pseudonymized initial view, objective conditions separated, human review. |
| La IA puede introducir opacidad y riesgos. | RAG acotado con citas, no-knowledge, ACL, evaluación y gobernanza. | AI can be opaque/risky. | Grounded RAG with citations, no-knowledge, ACL, evaluation and governance. |

---

## Modelo de negocio (Lean, hipótesis) / Business Model (Lean, hypotheses)

> **Nota:** sección de planificación de producto; **no contiene métricas reales de mercado/ingresos**. Validar con PO/mentores antes de usar fuera del contexto académico.  
> **Note:** product-planning section; **no real market/revenue metrics**. Validate with PO/mentors before external use.

| Bloque | Hipótesis (ES) | Hypothesis (EN) |
|---|---|---|
| **Segmentos** | Candidatos junior tech (backend/frontend/QA), empresas que contratan junior, centros formativos (futuro). | Junior tech candidates, companies hiring juniors, training centers (future). |
| **Propuesta de valor** | Reducir tiempo de cribado inicial con evidencia explicable; mejorar empleabilidad con feedback accionable. | Reduce initial screening time with explainable evidence; improve employability with actionable feedback. |
| **Canales** | Web app, pilotos con centros/empresas, demo académica. | Web app, pilots with schools/companies, academic demo. |
| **Relación** | Autoservicio guiado, soporte de onboarding, transparencia del algoritmo. | Guided self-service, onboarding support, algorithm transparency. |
| **Ingresos (hipótesis)** | Freemium candidato + suscripción empresa/equipo + pilotos B2B. | Candidate freemium + company/team subscription + B2B pilots. |
| **Costes** | Infra cloud, LLM/embeddings, observabilidad, cumplimiento/legal, soporte. | Cloud infra, LLM/embeddings, observability, compliance/legal, support. |
| **Métricas clave** | Tiempo a shortlist, calidad de encaje percibida, tasa de match mutuo, retención, coste por vacante. | Time-to-shortlist, perceived fit quality, mutual-match rate, retention, cost per vacancy. |
| **Ventaja** | Evidencia + explicabilidad + privacidad + control humano; no “caja negra”. | Evidence + explainability + privacy + human control; not a black box. |

---

## Estado del proyecto / Project Status

### Integrado en `main` (evidencia de alto nivel)
- **Plataforma:** FastAPI + SQLAlchemy async + Alembic + PostgreSQL, Docker Compose local, CI (lint/tests/migrations/contract/infra/security/docs).
- **Identidad/Auth:** registro/login, roles, autorización base.
- **Candidatos:** perfil, skills, preferencias, visibilidad, consentimiento granular.
- **Empresas/Vacantes:** CRUD empresa/vacante, validaciones.
- **Evidencias:** proyectos manuales, propuestas y revisión con audit trail/snapshots.
- **Matching/Evaluación:** M-01 ficha de encaje por requisito, M-03 señal semántica auxiliar, E-01 benchmark embeddings, E-02 gold set + harness.
- **RAG (prep):** guardrails ACL/citas/no-knowledge en servicio base; PR #163 en revisión con CI verde.
- **Frontend:** shell React+TS+Vite, auth base, rutas protegidas, panel empresa (F-03).

### En revisión / integración (PRs abiertas)
Ver la cola viva: [Pull Requests](https://github.com/JCRbit/skillmatch/pulls).  
Al momento de esta auditoría: 11 PRs abiertas (incluye #163 A-01 de Juan, #162, #161, #160, #154, #153, #152, #151, #150, #149, #142).

### Fuera del MVP (decisiones)
Scraping de portales, parsing automático CV PDF, Apply Copilot auto-submit, portal centros formativos, publicación de prácticas sin marco legal validado, infraestructura distribuida prematura (Kafka/Spark/K8s), Qdrant/Redis obligatorios en MVP (solo si ADR/need justifica).

---

## Arquitectura / Architecture

### Vista objetivo (propuesta, alineada a ADRs/docs)

```mermaid
flowchart LR
  subgraph Clients
    C[Candidate Web]
    CO[Company Web]
  end
  subgraph Edge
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
    V[(Vector Index\nembedded / Qdrant future)]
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

### Principios arquitectónicos
- **PostgreSQL = fuente de verdad**. Vectores/índices derivados son reconstruibles.
- **Autorización en servidor**. El frontend no es frontera de seguridad.
- **Explicabilidad antes que opacidad**. Sin score global opaco ni decisión automática.
- **Privacidad por diseño**. Seudonimización inicial, consentimiento, minimización, no PII en logs.
- **AI guardrails**. RAG con ACL antes de recuperar, citas, “no lo sé”, y datos externos tratados como contenido no confiable.

### Módulos (límite actual/objetivo)
`identity`, `candidates`, `companies/jobs`, `documents`, `matching`, `rag`, `audit/lifecycle`, `evaluation/embeddings`, `observability`. Ver `docs/ARCHITECTURE.md` y `docs/DECISION_LOG.md`.

---

## Equipo, forma de trabajo y módulos / Team, Workflow & Modules

### Roles (RACI/Acuerdo de equipo)
| Persona | Rol / foco principal | Responsabilidades clave |
|---|---|---|
| **Vanessa** | Product Owner (PO) | Prioridad, alcance, criterios de aceptación, aceptación/rechazo, decisiones de producto. |
| **Javier (Javi, JCRbit)** | Scrum Master / técnico | Facilitación de flujo, bloqueos, calidad de proceso; también contribuye técnicamente. |
| **Juan Manuel (juandelaf1)** | Datos / matching / evaluación / RAG prep | Embeddings, evaluación, matching explicable, RAG guardrails, docs/evidencia técnica. |
| **Isabela (Isabela-Tellez)** | Frontend / flujos usuario | UX/UI, rutas/vistas, integración frontend-backend, accesibilidad/flujo. |
| **Luis (luiselallali18-hub)** | Backend / persistencia / integración | API, esquema/migraciones, permisos, integración y revisión técnica. |

> Fuente: `docs/TEAM_WORKING_AGREEMENT.md`, `docs/RACI.md`. Reparto técnico es provisional y se ajusta por capacidad.

### Módulos / tareas por persona (evidencia visible)

| Persona | Áreas/módulos (evidencia) | Ejemplos (issues/PRs, no exhaustivo) |
|---|---|---|
| **Juan Manuel** | `embeddings`, `matching`, `evaluation`, `rag` prep, docs técnicos | #52 E-01, #47 M-01, #68 M-03, #78 E-02, #70 A-01 (PR #163), #92 Q-04, #100 R-14 |
| **Vanessa** | producto, frontend empresa/candidato, gobernanza/docs | PRs visibles: #150 R-01, #149 R-07, #151 F-06, #152 F-05, #153 F-08, #154 F-11, #142 G-04 |
| **Isabela** | frontend candidato/empresa, retrospectivas/docs | PRs visibles: #160 F-02, #161 G-06 (y otros según board) |
| **Luis** | backend/API, matching/interview, integraciones | PRs visibles: #162 A-03 (y contribuciones backend según board) |
| **Javi** | arquitectura/proceso, revisión, integración | contribuciones de coordinación/revisión y PRs técnicos según board |

> Para detalle vivo usar Issues/PRs por assignee/autor. Esta tabla es resumen de auditoría, no nómina cerrada.

### Forma de trabajo / Way of working
- **Trunk-based ligero**: ramas cortas por issue, PR a `main`, CI verde, review humano.
- **DoD**: tests/lint/typecheck, trazabilidad, docs/ADR si cambia comportamiento, sin secretos/PII.
- **Agentes IA**: un issue = unidad verificable; humano responsable del diff; no acciones irreversibles sin confirmación.
- **Ceremonias**: planning, check-in, review, retro (según `TEAM_WORKING_AGREEMENT.md` y `ROADMAP_6_WEEKS.md`).

---

## Quickstart local

### Requisitos
- Docker + Docker Compose
- Git
- (Opcional) Python 3.12 + [uv](https://docs.astral.sh/uv/) para backend local
- (Opcional) Node.js 24+ para frontend local

### 1) Clonar y configurar
```bash
git clone https://github.com/JCRbit/skillmatch.git
cd skillmatch
cp .env.example .env
```
Configura en `.env`:
- `POSTGRES_PASSWORD`
- `SKILLMATCH_AUTH_SERVICE_SECRET` (ej.: `python -c "import secrets; print(secrets.token_urlsafe(48))"`)

### 2) Levantar stack
```bash
docker compose up --build
```

| Servicio | URL |
|---|---|
| API | http://127.0.0.1:8000 |
| Docs (non-prod) | http://127.0.0.1:8000/docs |
| Health | http://127.0.0.1:8000/health |
| Ready | http://127.0.0.1:8000/ready |
| Version | http://127.0.0.1:8000/version |
| Frontend (dev) | http://127.0.0.1:5173 |

### 3) Calidad backend
```bash
cd backend
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest -q
```

### 4) Seed sintético (opcional)
```bash
cd backend
uv run python -m skillmatch.cli.seed --dataset ../data/synthetic/v1 --dry-run
uv run python -m skillmatch.cli.seed --dataset ../data/synthetic/v1
```

---

## Seguridad, privacidad y gobernanza IA / Security, Privacy & AI Governance

- **Privacidad por diseño**: minimización, consentimiento granular, seudonimización inicial, contacto solo tras match mutuo verificado en servidor.
- **Seguridad**: validación entrada/salida, RBAC servidor, logs sin secretos/PII, CI con checks de seguridad.
- **IA responsable**: no decisión automática de contratación; RAG con ACL/citas/no-knowledge; evaluación de matching (Recall@k/NDCG/MRR) y auditoría de sesgos/ética según docs.
- **Datos**: solo sintéticos en demo/tests. Reporte de vulnerabilidades: `SECURITY.md`.

---

## Documentación / Documentation

| Área | Ruta |
|---|---|
| Índice maestro | `docs/INDEX.md` |
| Charter / alcance | `docs/PROJECT_CHARTER.md` |
| Requisitos / trazabilidad | `docs/REQUIREMENTS.md`, `docs/REQUIREMENTS_TRACEABILITY.md` |
| Arquitectura / ADRs | `docs/ARCHITECTURE.md`, `docs/DECISION_LOG.md`, `docs/decisions/` |
| Modelo de datos | `docs/DATA_MODEL.md` |
| Seguridad / privacidad | `docs/SECURITY_PRIVACY.md`, `docs/AI_GOVERNANCE.md` |
| Desarrollo local / CI / deploy | `docs/LOCAL_DEVELOPMENT.md`, `docs/CI.md`, `docs/DEPLOYMENT.md` |
| Calidad / DoD | `docs/QUALITY_GATES.md`, `docs/DEFINITION_OF_DONE.md` |
| Roadmap / RACI / equipo | `docs/ROADMAP_6_WEEKS.md`, `docs/RACI.md`, `docs/TEAM_WORKING_AGREEMENT.md` |

---

## Contribución / Contributing

- Lee `AGENTS.md`, `START_HERE.md` y el issue antes de cambiar código.
- PR pequeño, con tests, sin PII/secretos, con trazabilidad (`Refs #n` / `Closes #n` según DoD).
- No abrir PRs de ruido; consolidar cambios relacionados cuando tenga sentido.

---

## Licencia / License

Pendiente de confirmación en el repositorio (añadir `LICENSE` si corresponde). / Pending repository confirmation (add `LICENSE` if applicable).
