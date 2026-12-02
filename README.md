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

## Problema y propuesta de valor / Problem & Value Proposition

### El problema / The problem

**ES**
SkillMatch conecta talento junior y empresas a partir de evidencias de competencias: perfil, skills declaradas, proyectos, evidencias revisadas, vacantes y consentimiento. El objetivo no es “decidir por la empresa”, sino mostrar un encaje explicable por requisito, con control de visibilidad y enfoque privacy-by-design.

**EN**
SkillMatch connects junior talent and companies through competency evidence: profiles, declared skills, projects, reviewed evidence, vacancies, and consent. The goal is not to “decide for the company”, but to provide explainable requirement-level matching with visibility control and a privacy-by-design approach.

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

> Para el estado operativo real, revisa Issues/PRs y `docs/DECISION_LOG.md`.
> For the real operational status, check Issues/PRs and `docs/DECISION_LOG.md`.

**ES**
- **Diseño consciente de los riesgos de la IA en empleo:** los usos de IA relacionados con selección y empleo pueden estar sujetos a obligaciones reforzadas en el marco del Reglamento europeo de IA (incluido su Anexo III, según el uso y la clasificación aplicables). SkillMatch adopta como principios de diseño la transparencia, la trazabilidad, la gobernanza de datos y la supervisión humana. **No toma decisiones automatizadas de contratación ni de rechazo** (NFR-008); las decisiones finales corresponden siempre a personas. Esta descripción no constituye un dictamen jurídico sobre la clasificación regulatoria del producto.
- **Qué significa «cobertura de evidencia»:** mide la proporción de requisitos de una vacante respaldados por evidencias confirmadas por el candidato (requisitos cubiertos / requisitos evaluados). **No** es una puntuación global de idoneidad ni una probabilidad de contratación.
- **Sin porcentajes opacos de afinidad:** la interfaz evita etiquetas como «92 % de encaje» y muestra coincidencias por requisito, brechas y evidencias de respaldo.
- **Sin scraping externo, análisis automatizado de PDF ni solicitud automática de empleo:** las vacantes se introducen mediante formularios estructurados y las evidencias proceden de proyectos revisados por las personas usuarias. La plataforma no presenta solicitudes externas en nombre del candidato. Apply Copilot queda fuera del alcance actual.
- **Datos 100 % sintéticos:** los perfiles, empresas, vacantes y conjuntos de evaluación (incluidas las auditorías de sesgo contrafactual y las mediciones de tiempo de filtrado) utilizan conjuntos de datos sintéticos controlados. El objetivo inicial de reducir un 60 % el tiempo de filtrado es una hipótesis experimental, no un resultado demostrado ni una garantía.

**EN**
- **Risk-aware AI design for employment:** AI uses related to recruitment and employment may be subject to enhanced obligations under the EU AI Act (including Annex III, depending on the applicable use and classification). SkillMatch adopts transparency, traceability, data governance, and human oversight as design principles. It **does not make automated hiring or rejection decisions** (NFR-008); final decisions always rest with people. This description is not a legal opinion on the product's regulatory classification.
- **What “evidence coverage” means:** it measures the share of vacancy requirements backed by candidate-confirmed evidence (covered requirements / evaluated requirements). It is **not** an overall suitability score or a hiring probability.
- **No opaque affinity percentages:** the UI avoids labels such as “92% match” and exposes requirement-level matches, gaps, and supporting evidence.
- **No external scraping, automated PDF parsing, or auto-apply:** vacancies are entered through structured forms, evidence comes from user-reviewed projects, and the platform never submits external applications on a candidate's behalf. Apply Copilot is outside the current scope.
- **100% synthetic data:** profiles, companies, vacancies, and evaluation suites (including counterfactual bias audits and screening-time measurements) use controlled synthetic datasets. The initial 60% screening-time reduction target is an experimental hypothesis, not a demonstrated result or guarantee.

---

## Guion de la demo en 5 minutos / 5-Minute Tribunal Demo Script

| Tiempo | Bloque | Qué mostrar en pantalla / API | Mensaje clave para el tribunal |
|---|---|---|---|
| **0:00 – 0:45** | **1. Problema y enfoque** | Portada / vista general y reglas de privacidad | El talento junior se filtra por años/títulos y expone datos antes de tiempo. SkillMatch invierte el orden: evidencia primero, identidad después. |
| **0:45 – 2:00** | **2. Perfil junior y evidencia** | Alta/edición de candidato, skills normalizadas (S-01) y confirmación explícita de señales de proyecto (S-06/S-07) | Ninguna habilidad inferida entra sin revisión humana del candidato; todo cambio deja traza auditada. |
| **2:00 – 3:15** | **3. Vacante y matching explicable** | Creación de vacante estructurada (F-03/B-04), vista seudonimizada (B-06) y ficha de encaje por requisito | La empresa ve competencias y **cobertura de evidencia** sin nombre ni correo. El candidato recibe 3 pasos accionables. |
| **3:15 – 4:15** | **4. Interés mutuo y privacidad** | Expresión de interés unilateral (contacto oculto) → interés mutuo + consentimiento (B-05) → liberación de contacto | El contacto solo se desbloquea cuando ambas partes confirman interés en servidor, con registro transaccional (B-08). |
| **4:15 – 5:00** | **5. IA acotada y límites honestos** | Consulta RAG con citas y rechazo ante consulta sin contexto (A-01), más cierre de gobernanza | IA sin decisiones autónomas, aislamiento estricto por tenant, datos 100 % sintéticos y supervisión humana obligatoria. |

## Quickstart / Inicio rápido

### Requisitos previos

- Git.
- Docker Desktop (Windows/macOS) o Docker Engine con Docker Compose v2 (Linux).

No necesitas instalar Python, Node.js ni PostgreSQL en el host para ejecutar el stack completo: Compose construye y ejecuta los servicios en contenedores.

### Arranque local con Docker Compose

Desde la raíz del repositorio:

```powershell
Copy-Item .env.example .env
```

Edita `.env` y sustituye, como mínimo, `POSTGRES_PASSWORD` por una contraseña local de desarrollo. Utiliza caracteres seguros para URL, ya que Compose incorpora este valor a la URL de conexión de PostgreSQL.

Para habilitar el inicio de sesión local, configura también `SKILLMATCH_AUTH_SERVICE_SECRET` con un secreto aleatorio. Puedes generar uno con:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copia el resultado en `.env`. Si lo dejas vacío, el stack puede arrancar, pero el login responderá `503` y no emitirá tokens.

Construye e inicia los servicios:

```powershell
docker compose up --build
```

Compose inicia PostgreSQL, la API, el worker de ciclo de vida y el servidor de desarrollo frontend. Los puertos publicados se enlazan a `127.0.0.1`.

Cuando los servicios estén listos, puedes comprobarlos aquí:

| Servicio | Dirección |
|---|---|
| Frontend | http://127.0.0.1:5173 |
| API | http://127.0.0.1:8000 |
| Documentación interactiva de la API | http://127.0.0.1:8000/docs |
| Health check | http://127.0.0.1:8000/health |

En PowerShell, el health check se puede consultar con:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

Para detener los servicios:

```powershell
docker compose down
```

Este comando conserva el volumen de datos de PostgreSQL. **No añadas `-v` salvo que quieras eliminar también los datos locales de la base de datos.**

### Desarrollo y validaciones del backend

Para trabajar directamente con el backend desde el host, necesitas Python 3.12 y `uv`. Ejecuta desde la raíz:

```powershell
Set-Location backend
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

Para ejecutar los tests con cobertura:

```powershell
uv run pytest --cov --cov-report=term-missing
```

Consulta [`backend/README.md`](backend/README.md) para los comandos adicionales y las convenciones del backend.

## Estructura del repositorio

```text
.
|-- .github/                 # CI, plantillas y recursos
|-- backend/                 # FastAPI y módulos de dominio
|   |-- alembic/             # Migraciones de base de datos
|   |-- src/skillmatch/      # Código fuente
|   `-- tests/               # Tests unitarios, API y arquitectura
|-- frontend/                # React, TypeScript y Vite
|-- data/synthetic/          # Datasets sintéticos
|-- docs/                    # Requisitos, arquitectura, ADRs y runbooks
|-- scripts/                 # Scripts de soporte
|-- compose.yaml             # Stack local de desarrollo
|-- .env.example             # Plantilla de variables de entorno
|-- AGENTS.md                # Reglas para agentes y contribución
`-- START_HERE.md            # Contexto fundacional
```

## Documentación clave

- [`docs/INDEX.md`](docs/INDEX.md) — índice maestro.
- [`docs/PROJECT_CHARTER.md`](docs/PROJECT_CHARTER.md) — misión y alcance.
- [`docs/REQUIREMENTS.md`](docs/REQUIREMENTS.md) — requisitos trazables.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — arquitectura.
- [`docs/DECISION_LOG.md`](docs/DECISION_LOG.md) y [`docs/decisions/`](docs/decisions/) — registro de decisiones y ADRs.
- [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) — modelo de datos.
- [`docs/SECURITY_PRIVACY.md`](docs/SECURITY_PRIVACY.md) — seguridad y privacidad.
- [`docs/LOCAL_DEVELOPMENT.md`](docs/LOCAL_DEVELOPMENT.md) — desarrollo local.
- [`docs/OBSERVABILITY_RUNBOOK.md`](docs/OBSERVABILITY_RUNBOOK.md) — observabilidad.
- [`docs/NARRATIVE_V0.md`](docs/NARRATIVE_V0.md) — narrativa funcional y propuesta de valor.
- [`docs/AI_GOVERNANCE.md`](docs/AI_GOVERNANCE.md) — gobernanza de IA, explicabilidad y supervisión humana.
- [`docs/ROADMAP_6_WEEKS.md`](docs/ROADMAP_6_WEEKS.md) — hoja de ruta e hitos M1–M4.
- [`docs/RACI.md`](docs/RACI.md) — matriz de responsabilidades del equipo.
- [`docs/QUALITY_GATES.md`](docs/QUALITY_GATES.md) y [`docs/DEFINITION_OF_DONE.md`](docs/DEFINITION_OF_DONE.md) — puertas de calidad y definición de terminado.
- [`docs/SPRINT_REVIEW_A.md`](docs/SPRINT_REVIEW_A.md) — acta de Sprint Review A (hito M1).

## Assets / branding (GitHub + React)

| Uso | Archivo recomendado | Proporción | Implementación recomendada |
|---|---|---:|---|
| GitHub README | `.github/assets/banner-github.jpg` | 21:9 | Cabecera del README con `<img ... width="100%" />`. |
| Hero / Landing Page | `.github/assets/banner-hero.jpg` | 16:9 | Exportar también a WebP para optimizar la carga y usar en `src/assets/` con `object-fit: cover` o `aspect-video`. |
| Navbar / Header | `.github/assets/banner-navbar.jpg` | 4:1 | Para un `<header>` con altura fija (`h-10` / `h-12` en Tailwind) y fondo controlado. |
| Logo | `.github/assets/skillmatch-logo.png` | — | Favicon, redes sociales, avatar o componentes de marca. |

**Consejo React/Tailwind:** si colocas el logo sobre un fondo que no sea blanco y quieres evitar recortar manualmente el fondo blanco, prueba `mix-blend-mode: multiply` (Tailwind: `mix-blend-multiply`) en la etiqueta `<img>`.

## Reglas importantes

- **Sin datos reales:** no subas CVs reales, secretos, tokens ni datos personales a Git, issues, PRs o logs.
- **Legacy read-only:** `TinderJob_Fork` se audita en modo de solo lectura hasta la aprobación explícita del PO (ver `AGENTS.md`).
- **IA con supervisión humana:** el matching no toma decisiones automatizadas de contratación; requiere explicabilidad y supervisión humana.
- **Privacidad por diseño:** el contacto se revela solo tras interés mutuo verificado por el servidor y consentimiento explícito.

## Seguridad

- Reporte de vulnerabilidades: [`SECURITY.md`](SECURITY.md).
- Política de privacidad y seguridad del proyecto: [`docs/SECURITY_PRIVACY.md`](docs/SECURITY_PRIVACY.md).

## Licencia

**ES:** Actualmente no existe un archivo `LICENSE` en la raíz del repositorio. La elección de licencia está pendiente de definición por el equipo antes de cualquier distribución pública. El código y la documentación se mantienen en el marco del desarrollo del proyecto y conforme a las reglas de privacidad y uso de datos sintéticos descritas en [`docs/PROJECT_CHARTER.md`](docs/PROJECT_CHARTER.md).

**EN:** No `LICENSE` file is currently present at the repository root. The team must decide on a license before any public distribution. Code and documentation are maintained for project development under the privacy and synthetic-data rules described in [`docs/PROJECT_CHARTER.md`](docs/PROJECT_CHARTER.md).
