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

SkillMatch es una plataforma de matching profesional bidireccional para perfiles junior, basada en **competencias demostrables**, **explicabilidad**, **privacidad** y **supervisión humana**.

SkillMatch is a bidirectional professional matching platform for junior profiles, based on **demonstrable competencies**, **explainability**, **privacy**, and **human oversight**.

---

## Qué es / What it is

**ES**  
SkillMatch conecta talento junior y empresas a partir de evidencias de competencias: perfil, skills declaradas, proyectos, evidencias revisadas, vacantes y consentimiento. El objetivo no es “decidir por la empresa”, sino mostrar un encaje explicable por requisito, con control de visibilidad y enfoque privacy-by-design.

**EN**  
SkillMatch connects junior talent and companies through competency evidence: profiles, declared skills, projects, reviewed evidence, vacancies, and consent. The goal is not to “decide for the company”, but to provide explainable requirement-level matching with visibility control and a privacy-by-design approach.

## Estado actual / Current status

### Implementado en `main` (resumen)

- **Backend** (FastAPI, Python 3.12, SQLAlchemy async, Alembic, PostgreSQL)
  - App factory, configuración por entorno, health/readiness/version.
  - Auth: registro/login, roles y autorización base.
  - Candidatos: perfil, skills declaradas, preferencias, visibilidad.
  - Consentimiento granular por finalidad (B-05).
  - Proyectos manuales y propuestas de evidencias (`S-06`) + revisión de evidencias con audit trail y snapshots sanitizados (`S-07`, #137).
  - Empresas y vacantes CRUD (B-04).
  - Proyección seudonimizada de candidatos (B-06).
  - Observabilidad/logging y manejo de errores RFC 9457.
  - Taxonomía de skills S-01 y normalización de alias.
- **Datos / tooling**
  - Dataset sintético v1 + seed CLI idempotente.
  - Migraciones Alembic y validaciones en CI.
- **Frontend** (React + TypeScript + Vite)
  - Shell inicial, flujo auth base y rutas protegidas.
  - Panel de empresa (`/empresa`) con creación de vacantes y validación salarial estricta (`F-03`, #115).
- **Calidad / CI**
  - Tests backend, ruff, mypy, GitHub Actions CI, checks de seguridad/docs/infra.

### En curso / Pending (PRs abiertos)

- **#132** S-08 dataset sintético v2 (en revisión).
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
- `POSTGRES_PASSWORD`: contraseña local de desarrollo.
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

### 4. Seed de datos sintéticos

Desde `backend/` (con `DATABASE_URL` configurada):

```bash
uv run python -m skillmatch.cli.seed --dataset ../data/synthetic/v1 --dry-run
uv run python -m skillmatch.cli.seed --dataset ../data/synthetic/v1
```

Usa solo datos sintéticos. **No uses CVs reales, secretos ni datos personales.**

## Estructura del repositorio

```text
.
├── .github/                 # CI, templates, assets
├── backend/                 # FastAPI + módulos de dominio
│   ├── alembic/             # Migraciones
│   ├── src/skillmatch/      # Código fuente
│   └── tests/               # unit/api/architecture
├── frontend/                # React + TypeScript + Vite
├── data/synthetic/          # Datasets sintéticos
├── docs/                    # Requisitos, arquitectura, ADRs, runbooks
├── scripts/                 # Scripts de soporte
├── compose.yaml             # Stack local
├── .env.example             # Plantilla de entorno
├── AGENTS.md                # Reglas para agentes/contribución
└── START_HERE.md            # Contexto fundacional
```

## Documentación clave

- [`docs/INDEX.md`](docs/INDEX.md) — índice maestro
- [`docs/PROJECT_CHARTER.md`](docs/PROJECT_CHARTER.md) — misión y alcance
- [`docs/REQUIREMENTS.md`](docs/REQUIREMENTS.md) — requisitos trazables
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — arquitectura
- [`docs/DECISION_LOG.md`](docs/DECISION_LOG.md) / [`docs/decisions/`](docs/decisions/) — decisiones
- [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) — modelo de datos
- [`docs/SECURITY_PRIVACY.md`](docs/SECURITY_PRIVACY.md) — seguridad y privacidad
- [`docs/LOCAL_DEVELOPMENT.md`](docs/LOCAL_DEVELOPMENT.md) — desarrollo local
- [`docs/OBSERVABILITY_RUNBOOK.md`](docs/OBSERVABILITY_RUNBOOK.md) — observabilidad
- [`docs/NARRATIVE_V0.md`](docs/NARRATIVE_V0.md) — narrativa funcional y propuesta de valor
- [`docs/AI_GOVERNANCE.md`](docs/AI_GOVERNANCE.md) — gobernanza de IA, explicabilidad y supervisión humana
- [`docs/ROADMAP_6_WEEKS.md`](docs/ROADMAP_6_WEEKS.md) — hoja de ruta de 6 semanas e hitos (M1–M4)
- [`docs/RACI.md`](docs/RACI.md) — matriz de responsabilidades del equipo
- [`docs/QUALITY_GATES.md`](docs/QUALITY_GATES.md) y [`docs/DEFINITION_OF_DONE.md`](docs/DEFINITION_OF_DONE.md) — puertas de calidad y definición de terminado
- [`docs/SPRINT_REVIEW_A.md`](docs/SPRINT_REVIEW_A.md) — acta de Sprint Review A (Hito M1)

## Assets / branding (GitHub + React)

| Uso | Archivo recomendado | Proporción | Implementación recomendada |
|---|---|---:|---|
| GitHub README | `.github/assets/banner-github.jpg` | 21:9 | Usar en la cabecera del README con `<img ... width="100%" />`. |
| Hero / Landing Page | `.github/assets/banner-hero.jpg` | 16:9 | Exportar también a WebP para optimizar carga y usar en `src/assets/` con `object-fit: cover` o `aspect-video`. |
| Navbar / Header | `.github/assets/banner-navbar.jpg` | 4:1 | Ideal para `<header>` con altura fija (`h-10`/`h-12` en Tailwind) y fondo controlado. |
| Logo | `.github/assets/skillmatch-logo.png` | — | Para favicon/social/avatar o componentes de marca. |

**Consejo React/Tailwind:** si colocas el logo sobre un fondo no blanco y quieres evitar recortar el fondo blanco manualmente, prueba `mix-blend-mode: multiply` (Tailwind: `mix-blend-multiply`) en la etiqueta `<img>`.

## Reglas importantes

- **Sin datos reales:** no subir CVs reales, secretos, tokens ni datos personales a Git, issues, PRs o logs.
- **Legacy read-only:** `TinderJob_Fork` se audita en modo read-only hasta aprobación explícita de PO (ver `AGENTS.md`).
- **IA con supervisión humana:** el matching/afinidad no es decisión automática de contratación; requiere explicabilidad y supervisión humana.
- **Privacidad por diseño:** el contacto se revela solo tras interés mutuo verificado por servidor.

## Seguridad

- Reporte de vulnerabilidades: [`SECURITY.md`](SECURITY.md)
- Política de privacidad/seguridad del proyecto: [`docs/SECURITY_PRIVACY.md`](docs/SECURITY_PRIVACY.md)
