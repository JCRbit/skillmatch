<p align="center">
  <img src=".github/assets/banner-github.jpg" alt="SkillMatch banner" width="100%" />
</p>

# SkillMatch

[![CI](https://github.com/JCRbit/skillmatch/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/JCRbit/skillmatch/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-frontend-61DAFB?logo=react&logoColor=111827)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-local%20dev-2496ED?logo=docker&logoColor=white)

> **Codename provisional / Provisional codename:** `SkillMatch`.  
> **Estado / Status:** MVP en desarrollo activo / MVP in active development.

SkillMatch es una plataforma de matching profesional bidireccional para perfiles junior, basada en **competencias demostrables**, **explicabilidad**, **privacidad** y **supervisiÃ³n humana**.

SkillMatch is a bidirectional professional matching platform for junior profiles, based on **demonstrable competencies**, **explainability**, **privacy**, and **human oversight**.

---

## QuÃ© es / What it is

**ES**  
SkillMatch conecta talento junior y empresas a partir de evidencias de competencias: perfil, skills declaradas, proyectos, evidencias revisadas, vacantes y consentimiento. El objetivo no es â€œdecidir por la empresaâ€, sino mostrar un encaje explicable por requisito, con control de visibilidad y enfoque privacy-by-design.

**EN**  
SkillMatch connects junior talent and companies through competency evidence: profiles, declared skills, projects, reviewed evidence, vacancies, and consent. The goal is not to â€œdecide for the companyâ€, but to provide explainable requirement-level matching with visibility control and a privacy-by-design approach.

## Estado actual / Current status

### Implementado en `main` (resumen)

- **Backend** (FastAPI, Python 3.12, SQLAlchemy async, Alembic, PostgreSQL)
  - App factory, configuraciÃ³n por entorno, health/readiness/version.
  - Auth: registro/login, roles y autorizaciÃ³n base.
  - Candidatos: perfil, skills declaradas, preferencias, visibilidad.
  - Consentimiento granular por finalidad (B-05).
  - Proyectos manuales y propuestas de evidencias (`S-06`) + revisiÃ³n de evidencias con audit trail y snapshots sanitizados (`S-07`, #137).
  - Empresas y vacantes CRUD (B-04).
  - ProyecciÃ³n seudonimizada de candidatos (B-06).
  - Observabilidad/logging y manejo de errores RFC 9457.
  - TaxonomÃ­a de skills S-01 y normalizaciÃ³n de alias.
- **Datos / tooling**
  - Dataset sintÃ©tico v1 + seed CLI idempotente.
  - Migraciones Alembic y validaciones en CI.
- **Frontend** (React + TypeScript + Vite)
  - Shell inicial, flujo auth base y rutas protegidas.
  - Panel de empresa (`/empresa`) con creaciÃ³n de vacantes y validaciÃ³n salarial estricta (`F-03`, #115).
- **Calidad / CI**
  - Tests backend, ruff, mypy, GitHub Actions CI, checks de seguridad/docs/infra.

### En curso / Pending (PRs abiertos)

- **#132** S-08 dataset sintÃ©tico v2 (en revisiÃ³n).
- **#136** follow-up fixes + drafts docs (mergeado recientemente; revisar estado del branch local si aplica).
- **#128** este README v1.

> Para el estado operativo real, revisa Issues/PRs y `docs/DECISION_LOG.md`.  
> For the real operational status, check Issues/PRs and `docs/DECISION_LOG.md`.

## Quickstart local

### Requisitos

- Docker + Docker Compose
- Git
- (Opcional) [uv](https://docs.astral.sh/uv/) para backend local
- (Opcional) Node.js 24+ / npm para frontend local

### 1. Clonar y configurar

```bash
git clone https://github.com/JCRbit/skillmatch.git
cd skillmatch
cp .env.example .env
```

Edita `.env`:
- `POSTGRES_PASSWORD`: contraseÃ±a local de desarrollo.
- `SKILLMATCH_AUTH_SERVICE_SECRET`: secreto para firmar tokens.  
  Generar: `python -c "import secrets; print(secrets.token_urlsafe(48))"`

### 2. Levantar con Docker Compose

```bash
docker compose up --build
```

Servicios locales:
- API: http://127.0.0.1:8000
- Docs API (non-prod): http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health
- Readiness: http://127.0.0.1:8000/ready
- Version: http://127.0.0.1:8000/version
- Frontend (Vite dev): http://127.0.0.1:5173

> `compose.yaml` es solo para desarrollo local; puertos publicados en `127.0.0.1`.

### 3. Tests backend

```bash
cd backend
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest -q
```

### 4. Seed de datos sintÃ©ticos

Desde `backend/` (con `DATABASE_URL` configurada):

```bash
uv run python -m skillmatch.cli.seed --dataset ../data/synthetic/v1 --dry-run
uv run python -m skillmatch.cli.seed --dataset ../data/synthetic/v1
```

Usa solo datos sintÃ©ticos. **No uses CVs reales, secretos ni datos personales.**


---

## Problema y propuesta de valor / Problem & Value Proposition

### El problema / The problem

**ES**  
El acceso al primer empleo tecnológico junior sufre tres fricciones estructurales:
1. **Filtro temprano por años y credenciales:** muchas vacantes descartan perfiles en transición profesional o egresados de bootcamps antes de evaluar competencias reales demostrables.
2. **Exposición prematura de identidad:** compartir nombre, correo y enlaces personales desde el primer contacto introduce riesgos de privacidad y sesgos inconscientes antes de saber si existe interés mutuo.
3. **Cajas negras algorítmicas:** reducir a una persona a un porcentaje opaco de afinidad impide saber qué requisito falta, qué evidencia lo respalda o cómo mejorar.

**EN**  
Entry-level tech hiring suffers from three structural frictions:
1. **Early credential/years filtering:** many vacancies filter out career-switchers and bootcamp graduates before evaluating demonstrable competencies.
2. **Premature identity exposure:** sharing names, emails, and personal links upfront creates privacy risks and unconscious bias before mutual interest exists.
3. **Algorithmic black boxes:** reducing candidates to an opaque match percentage hides which requirements are met, what evidence supports them, and how to close gaps.

### Propuesta de valor / Value proposition

**ES**  
SkillMatch articula un matching bilateral transparente para perfiles junior (**Backend**, **Frontend** y **QA Automation**) y empresas basado en cuatro garantías:
- **Evidencia verificable antes que CV tradicional:** habilidades normalizadas contra un catálogo local curado (~80 skills con referencia ESCO) y señales de proyecto **confirmadas o retiradas explícitamente por el candidato**.
- **Explicabilidad por requisito y cobertura de evidencia:** ficha desglosada por requisitos esenciales, deseables y condiciones objetivas, acompañada de **3 pasos accionables** para mejorar el encaje.
- **Privacidad desde el diseño (*blind hiring*):** las empresas exploran inicialmente una proyección seudonimizada por lista blanca (*allowlist*); el contacto se libera únicamente tras **interés mutuo verificado en servidor** y consentimiento explícito, con trazabilidad en auditoría.
- **IA acotada y supervisada por personas:** asistente RAG restringido a documentación autorizada del tenant (con citas y rechazo explícito ante falta de contexto) y preparador de entrevistas con revisión humana obligatoria.

**EN**  
SkillMatch provides transparent bilateral matching for junior talent (**Backend**, **Frontend**, and **QA Automation**) and companies built on four guarantees:
- **Verifiable evidence over traditional resumes:** skills normalized against a curated local catalog (~80 skills with ESCO reference) and project signals **explicitly confirmed or withdrawn by the candidate**.
- **Requirement-level explainability & evidence coverage:** structured breakdown across essential, desirable, and objective requirements, paired with **3 actionable next steps** to close gaps.
- **Privacy by design (blind hiring):** companies initially browse an allowlist-pseudonymized projection; contact details are released only after **server-verified mutual interest** and explicit consent, with audit logging.
- **Bounded, human-overseen AI:** RAG assistant strictly scoped to authorized tenant documentation (with citations and explicit refusal when context is missing) and an interview prep assistant requiring human review.

---

## Alcance y límites honestos / Scope & Honest Limits

**ES**
- **Alineación con regulación de IA de alto riesgo (EU AI Act, Anexo III):** los sistemas de apoyo en selección y empleabilidad requieren garantías reforzadas de transparencia, trazabilidad, calidad de datos y supervisión humana. SkillMatch **nunca toma decisiones automatizadas de contratación ni descarte** (NFR-008); toda decisión corresponde exclusivamente a personas.
- **Qué significa «cobertura de evidencia» (*Evidence Coverage*):** expresa la proporción de requisitos de una vacante respaldados por evidencias confirmadas por el candidato (equisitos cubiertos / requisitos evaluados). **No** es una nota global de idoneidad ni una probabilidad de contratación.
- **Sin porcentaje opaco de afinidad:** la interfaz evita puntuaciones tipo *"92 % de match"* y muestra el detalle por requisito junto con las carencias detectadas.
- **Sin scraping externo, parsing automático de PDF ni auto-envío (*Apply Copilot* diferido):** las vacantes se crean mediante formulario estructurado, las evidencias parten de proyectos revisados por el usuario y la plataforma nunca envía candidaturas externas en nombre del candidato.
- **Datos 100 % sintéticos:** todos los perfiles, empresas, vacantes y pruebas de evaluación (incluidas auditorías de sesgos contrafactuales y experimentos de tiempo de cribado) utilizan datos sintéticos controlados. La hipótesis de reducción del 60 % en tiempo de cribado inicial se trata como métrica experimental a validar, no como garantía.

**EN**
- **High-risk AI alignment (EU AI Act, Annex III):** recruitment and employability support tools require strong transparency, traceability, data governance, and human oversight. SkillMatch **never makes automated hiring or rejection decisions** (NFR-008); final decisions always rest with humans.
- **What “evidence coverage” means:** it measures the share of vacancy requirements backed by candidate-confirmed evidence (covered requirements / evaluated requirements). It is **not** an overall suitability score or a hiring probability.
- **No opaque affinity percentages:** the UI avoids *"92% match"* labels and exposes requirement-level matches, gaps, and supporting evidence.
- **No external scraping, automated PDF parsing, or auto-apply (Apply Copilot deferred):** vacancies are entered via structured forms, evidence comes from user-reviewed projects, and the platform never submits external applications on a user's behalf.
- **100% synthetic data:** all profiles, companies, vacancies, and evaluation suites (including counterfactual bias audits and screening-time benchmarks) run on controlled synthetic datasets. The 60% initial screening time reduction target is treated as an experimental hypothesis, not a guaranteed outcome.

---

## Guion de la demo en 5 minutos / 5-Minute Tribunal Demo Script

| Tiempo | Bloque | Qué mostrar en pantalla / API | Mensaje clave para el tribunal |
|---|---|---|---|
| **0:00 – 0:45** | **1. Problema y enfoque** | Portada / vista general y reglas de privacidad | El talento junior se filtra por años/títulos y expone datos antes de tiempo. SkillMatch invierte el orden: evidencia primero, identidad después. |
| **0:45 – 2:00** | **2. Perfil junior y evidencia** | Alta/edición de candidato, skills normalizadas (S-01) y confirmación explícita de señales de proyecto (S-06/S-07) | Ninguna habilidad inferida entra sin revisión humana del candidato; todo cambio deja traza auditada. |
| **2:00 – 3:15** | **3. Vacante y matching explicable** | Creación de vacante estructurada (F-03/B-04), vista seudonimizada (B-06) y ficha de encaje por requisito | La empresa ve competencias y **cobertura de evidencia** sin nombre ni correo. El candidato recibe 3 pasos accionables. |
| **3:15 – 4:15** | **4. Interés mutuo y privacidad** | Expresión de interés unilateral (contacto oculto) → interés mutuo + consentimiento (B-05) → liberación de contacto | El contacto solo se desbloquea cuando ambas partes confirman interés en servidor, con registro transaccional (B-08). |
| **4:15 – 5:00** | **5. IA acotada y límites honestos** | Consulta RAG con citas y rechazo ante consulta sin contexto (A-01), más cierre de gobernanza | IA sin decisiones autónomas, aislamiento estricto por tenant, datos 100 % sintéticos y supervisión humana obligatoria. |

## Estructura del repositorio

```text
.
â”œâ”€â”€ .github/                 # CI, templates, assets
â”œâ”€â”€ backend/                 # FastAPI + mÃ³dulos de dominio
â”‚   â”œâ”€â”€ alembic/             # Migraciones
â”‚   â”œâ”€â”€ src/skillmatch/      # CÃ³digo fuente
â”‚   â””â”€â”€ tests/               # unit/api/architecture
â”œâ”€â”€ frontend/                # React + TypeScript + Vite
â”œâ”€â”€ data/synthetic/          # Datasets sintÃ©ticos
â”œâ”€â”€ docs/                    # Requisitos, arquitectura, ADRs, runbooks
â”œâ”€â”€ scripts/                 # Scripts de soporte
â”œâ”€â”€ compose.yaml             # Stack local
â”œâ”€â”€ .env.example             # Plantilla de entorno
â”œâ”€â”€ AGENTS.md                # Reglas para agentes/contribuciÃ³n
â””â”€â”€ START_HERE.md            # Contexto fundacional
```

## DocumentaciÃ³n clave

- [`docs/INDEX.md`](docs/INDEX.md) â€” Ã­ndice maestro
- [`docs/PROJECT_CHARTER.md`](docs/PROJECT_CHARTER.md) â€” misiÃ³n y alcance
- [`docs/REQUIREMENTS.md`](docs/REQUIREMENTS.md) â€” requisitos trazables
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) â€” arquitectura
- [`docs/DECISION_LOG.md`](docs/DECISION_LOG.md) / [`docs/decisions/`](docs/decisions/) â€” decisiones
- [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) â€” modelo de datos
- [`docs/SECURITY_PRIVACY.md`](docs/SECURITY_PRIVACY.md) â€” seguridad y privacidad
- [`docs/LOCAL_DEVELOPMENT.md`](docs/LOCAL_DEVELOPMENT.md) â€” desarrollo local
- [`docs/OBSERVABILITY_RUNBOOK.md`](docs/OBSERVABILITY_RUNBOOK.md) â€” observabilidad
- [`docs/NARRATIVE_V0.md`](docs/NARRATIVE_V0.md) â€” narrativa funcional y propuesta de valor
- [`docs/AI_GOVERNANCE.md`](docs/AI_GOVERNANCE.md) â€” gobernanza de IA, explicabilidad y supervisiÃ³n humana
- [`docs/ROADMAP_6_WEEKS.md`](docs/ROADMAP_6_WEEKS.md) â€” hoja de ruta de 6 semanas e hitos (M1â€“M4)
- [`docs/RACI.md`](docs/RACI.md) â€” matriz de responsabilidades del equipo
- [`docs/QUALITY_GATES.md`](docs/QUALITY_GATES.md) y [`docs/DEFINITION_OF_DONE.md`](docs/DEFINITION_OF_DONE.md) â€” puertas de calidad y definiciÃ³n de terminado
- [`docs/SPRINT_REVIEW_A.md`](docs/SPRINT_REVIEW_A.md) â€” acta de Sprint Review A (Hito M1)

## Assets / branding (GitHub + React)

| Uso | Archivo recomendado | ProporciÃ³n | ImplementaciÃ³n recomendada |
|---|---|---:|---|
| GitHub README | `.github/assets/banner-github.jpg` | 21:9 | Usar en la cabecera del README con `<img ... width="100%" />`. |
| Hero / Landing Page | `.github/assets/banner-hero.jpg` | 16:9 | Exportar tambiÃ©n a WebP para optimizar carga y usar en `src/assets/` con `object-fit: cover` o `aspect-video`. |
| Navbar / Header | `.github/assets/banner-navbar.jpg` | 4:1 | Ideal para `<header>` con altura fija (`h-10`/`h-12` en Tailwind) y fondo controlado. |
| Logo | `.github/assets/skillmatch-logo.png` | â€” | Para favicon/social/avatar o componentes de marca. |

**Consejo React/Tailwind:** si colocas el logo sobre un fondo no blanco y quieres evitar recortar el fondo blanco manualmente, prueba `mix-blend-mode: multiply` (Tailwind: `mix-blend-multiply`) en la etiqueta `<img>`.

## Reglas importantes

- **Sin datos reales:** no subir CVs reales, secretos, tokens ni datos personales a Git, issues, PRs o logs.
- **Legacy read-only:** `TinderJob_Fork` se audita en modo read-only hasta aprobaciÃ³n explÃ­cita de PO (ver `AGENTS.md`).
- **IA con supervisiÃ³n humana:** el matching/afinidad no es decisiÃ³n automÃ¡tica de contrataciÃ³n; requiere explicabilidad y supervisiÃ³n humana.
- **Privacidad por diseÃ±o:** el contacto se revela solo tras interÃ©s mutuo verificado por servidor.

## Seguridad

- Reporte de vulnerabilidades: [`SECURITY.md`](SECURITY.md)
- PolÃ­tica de privacidad/seguridad del proyecto: [`docs/SECURITY_PRIVACY.md`](docs/SECURITY_PRIVACY.md)

---

## Licencia / License

**ES:** Actualmente no existe un archivo LICENSE en la raíz del repositorio (pendiente de definición por el equipo antes de cualquier distribución pública). El código y la documentación se utilizan en el marco académico del proyecto bajo las reglas de privacidad y uso de datos sintéticos descritas en [docs/PROJECT_CHARTER.md](docs/PROJECT_CHARTER.md).

**EN:** No LICENSE file is currently present at the repository root (pending team definition prior to any public distribution). Code and documentation are maintained for project development under the privacy and synthetic-data rules in [docs/PROJECT_CHARTER.md](docs/PROJECT_CHARTER.md).
