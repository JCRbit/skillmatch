
<p align="center">
  <img src=".github/assets/banner-github.jpg" alt="SkillMatch banner" width="100%" />
</p>

<h1 align="center">SkillMatch</h1>

<p align="center">
  <a href="https://github.com/JCRbit/skillmatch/actions/workflows/ci.yml"><img src="https://github.com/JCRbit/skillmatch/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI" /></a>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React_19-frontend-61DAFB?logo=react&logoColor=111827" alt="React" />
  <img src="https://img.shields.io/badge/PostgreSQL-16_local_%C2%B7_18_Railway-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL 16 local, 18 Railway" />
  <img src="https://img.shields.io/badge/Docker-Compose_local-2496ED?logo=docker&logoColor=white" alt="Docker Compose local" />
  <img src="https://img.shields.io/badge/Deploy-Railway-0B0D0E?logo=railway&logoColor=white" alt="Desplegado en Railway" />
</p>

<p align="center">
  <a href="#1-visión--vision">Visión</a> •
  <a href="#2-problema-y-propuesta-de-valor--problem--value-proposition">Valor</a> •
  <a href="#3-alcance-y-límites-honestos--scope--honest-limits">Alcance</a> •
  <a href="#4-guion-de-demo-5-minutos--5-minute-demo-script">Demo</a> •
  <a href="#6-arquitectura--architecture">Arquitectura</a> •
  <a href="#7-despliegue-plataforma-y-operación--deployment-platform--operations">Despliegue</a> •
  <a href="#8-equipo-y-forma-de-trabajo--team--workflow">Equipo</a> •
  <a href="#9-quickstart-local">Quickstart</a> •
  <a href="#15-documentación--documentation">Docs</a>
</p>

## Índice / Contents

- [1. Visión / Vision](#1-visión--vision)
- [2. Problema y propuesta de valor / Problem & Value Proposition](#2-problema-y-propuesta-de-valor--problem--value-proposition)
  - [2.1. Problema / Problem](#21-problema--problem)
  - [2.2. Propuesta de valor / Value proposition](#22-propuesta-de-valor--value-proposition)
- [3. Alcance y límites honestos / Scope & Honest Limits](#3-alcance-y-límites-honestos--scope--honest-limits)
- [4. Guion de demo (5 minutos) / 5-Minute Demo Script](#4-guion-de-demo-5-minutos--5-minute-demo-script)
- [5. Estado del proyecto / Project Status](#5-estado-del-proyecto--project-status)
  - [5.1. Integrado en `main` (alto nivel)](#51-integrado-en-main-alto-nivel)
  - [5.2. En integración](#52-en-integración)
  - [5.3. Fuera de MVP](#53-fuera-de-mvp)
- [6. Arquitectura / Architecture](#6-arquitectura--architecture)
- [7. Despliegue, plataforma y operación / Deployment, Platform & Operations](#7-despliegue-plataforma-y-operación--deployment-platform--operations)
  - [7.1. Plataforma y topología desplegada](#71-plataforma-y-topología-desplegada)
  - [7.2. CI/CD y despliegues](#72-cicd-y-despliegues)
  - [7.3. Verificación de producción](#73-verificación-de-producción)
  - [7.4. Publicación de imágenes Docker](#74-publicación-de-imágenes-docker)
  - [7.5. Runbook operativo](#75-runbook-operativo)
  - [7.6. Alternativa de despliegue: host Docker con rollback](#76-alternativa-de-despliegue-host-docker-con-rollback)
  - [7.7. Límites conocidos y pendientes](#77-límites-conocidos-y-pendientes)
- [8. Equipo y forma de trabajo / Team & Workflow](#8-equipo-y-forma-de-trabajo--team--workflow)
- [9. Quickstart local](#9-quickstart-local)
  - [9.1. Requisitos](#91-requisitos)
  - [9.2. Configurar](#92-configurar)
  - [9.3. Levantar stack](#93-levantar-stack)
  - [9.4. Calidad backend](#94-calidad-backend)
  - [9.5. Seed sintético (opcional)](#95-seed-sintético-opcional)
  - [9.6. Comprobar la instalación desde cero](#96-comprobar-la-instalación-desde-cero)
- [10. Backend, autenticación y roles / Backend, Authentication & Roles](#10-backend-autenticación-y-roles--backend-authentication--roles)
  - [10.1. Endpoints de autenticación](#101-endpoints-de-autenticación)
  - [10.2. Roles](#102-roles)
- [11. Privacidad / Privacy](#11-privacidad--privacy)
  - [11.1. Límites que conviene decir en voz alta](#111-límites-que-conviene-decir-en-voz-alta)
- [12. Pruebas de seguridad / Security Tests](#12-pruebas-de-seguridad--security-tests)
- [13. Flujo de entrevista en LangGraph / Interview Flow on LangGraph](#13-flujo-de-entrevista-en-langgraph--interview-flow-on-langgraph)
- [14. Seguridad, privacidad y gobernanza IA / Security, Privacy & AI Governance](#14-seguridad-privacidad-y-gobernanza-ia--security-privacy--ai-governance)
- [15. Documentación / Documentation](#15-documentación--documentation)
- [16. Contribución / Contributing](#16-contribución--contributing)
- [17. Licencia / License](#17-licencia--license)

> **Codename provisional:** `SkillMatch` (validar nombre antes de uso comercial externo: `docs/PRODUCT_NAME_DECISION.md`).
>
> **Estado:** MVP en desarrollo activo (pre-release).
>
> **Datos:** demo y pruebas con **datos sintéticos**; no usar CVs reales, secretos ni PII en Git.

---

## 1. Visión / Vision

**ES.** SkillMatch conecta talento junior y empresas mediante **evidencias de competencias**, no solo títulos o años de experiencia. El sistema genera un encaje explicable por requisito, con privacidad por diseño, consentimiento granular y supervisión humana. La IA asiste; no decide contrataciones.

**EN.** SkillMatch connects junior talent and companies through **competency evidence**, not just degrees or years of experience. The system produces requirement-level explainable fit, with privacy by design, granular consent, and human oversight. AI assists; it does not make hiring decisions.

---

## 2. Problema y propuesta de valor / Problem & Value Proposition

### 2.1. Problema / Problem

- **Filtrado por señales débiles:** perfiles junior descartados por años/títulos, no por competencias demostrables.
- **Opacidad:** candidatos sin feedback accionable; empresas con ruido y riesgo de sesgo.
- **Privacidad tardía:** exposición de datos personales antes de interés mutuo.
- **IA riesgosa:** automatización opaca puede amplificar sesgos o tomar decisiones indebidas.

### 2.2. Propuesta de valor / Value proposition

| Pilar | ES | EN |
|---|---|---|
| **Evidencia verificable** | Skills normalizadas (catálogo curado + referencia ESCO) y evidencias confirmadas/retiradas por el candidato. | Normalized skills (curated catalog + ESCO reference) and candidate-confirmed/withdrawn evidence. |
| **Explicabilidad por requisito** | Ficha por requisito (cumplido/parcial/pendiente/no cumplido), cobertura de evidencia y 3 pasos accionables. | Requirement-level fit (met/partial/pending/not met), evidence coverage, and 3 actionable next steps. |
| **Privacidad por diseño** | Vista inicial seudonimizada (allowlist); contacto solo tras interés mutuo verificado en servidor + consentimiento. | Pseudonymized initial view (allowlist); contact revealed only after server-verified mutual interest + consent. |
| **IA acotada y supervisada** | RAG con ACL, citas y “no lo sé”; sin decisiones automatizadas de contratación/rechazo (NFR-008). | RAG with ACL, citations, and no-knowledge; no automated hiring/rejection decisions (NFR-008). |

---

## 3. Alcance y límites honestos / Scope & Honest Limits

- **Cobertura de evidencia ≠ probabilidad de contratación:** mide requisitos cubiertos/evaluados con evidencia confirmada; no es score global opaco.
- **Sin porcentajes opacos de afinidad:** la UI muestra coincidencias por requisito, brechas y evidencias.
- **Sin scraping externo, parsing automático de CV PDF ni auto-apply:** vacantes por formulario estructurado; evidencias revisadas por usuarios; Apply Copilot fuera de alcance.
- **Datos 100% sintéticos en demo/tests:** perfiles, empresas, vacantes y evaluación usan datasets sintéticos controlados.
- **IA de empleo de alto riesgo (EU AI Act):** diseño con transparencia, trazabilidad, gobernanza de datos y supervisión humana. Esto no es dictamen jurídico.
- **Contacto solo con interés mutuo verificado en servidor** y consentimiento explícito, con auditoría.

---

## 4. Guion de demo (5 minutos) / 5-Minute Demo Script

| Tiempo | Bloque | Qué mostrar | Mensaje clave |
|---|---|---|---|
| 0:00–0:45 | Problema y enfoque | Portada / reglas de privacidad | Evidencia primero, identidad después. |
| 0:45–2:00 | Perfil junior y evidencia | Candidato, skills normalizadas, confirmación de evidencia | Nada inferido entra sin revisión humana; audit trail. |
| 2:00–3:15 | Vacante y matching explicable | Vacante estructurada, vista seudonimizada, ficha por requisito | Cobertura de evidencia, sin nombre/correo inicial. |
| 3:15–4:15 | Interés mutuo y privacidad | Interés unilateral → mutuo + consentimiento → contacto | Contacto solo tras verificación server-side. |
| 4:15–5:00 | IA acotada y límites | RAG con citas/no-context refusal, cierre gobernanza | Sin decisiones autónomas, tenant isolation, datos sintéticos. |

---

## 5. Estado del proyecto / Project Status

### 5.1. Integrado en `main` (alto nivel)

- **Plataforma:** FastAPI + SQLAlchemy async + Alembic + PostgreSQL, Docker Compose, CI (lint/tests/mypy/migrations/contract/infra/security/docs). Despliegue en Railway (ver [7](#7-despliegue-plataforma-y-operación--deployment-platform--operations)).
- **Auth/RBAC:** registro/login, roles, autorización base.
- **Candidatos:** perfil, skills, preferencias, visibilidad, consentimiento granular.
- **Empresas/Vacantes:** CRUD empresa/vacante, validaciones.
- **Evidencias:** proyectos manuales, propuestas y revisión con audit trail/snapshots.
- **Matching/Evaluación:** M-01 fit card por requisito, M-03 señal semántica auxiliar, E-01 benchmark embeddings, E-02 gold set + harness (Recall@k/NDCG/MRR).
- **RAG:** guardrails ACL/citas/no-knowledge y generación extractiva con citas (PR #175).
- **Frontend:** shell React+TS+Vite, auth base, rutas protegidas, panel empresa.

### 5.2. En integración

Cola viva: [Pull Requests](https://github.com/JCRbit/skillmatch/pulls).

### 5.3. Fuera de MVP

Scraping, parsing automático CV PDF, auto-apply, portal centros formativos, publicación de prácticas sin marco legal validado, infra distribuida prematura (Kafka/Spark/K8s).

---

## 6. Arquitectura / Architecture

**Cómo leer el diagrama.** SkillMatch es un **monolito modular**: un único servicio FastAPI cuya lógica de dominio está separada en módulos con fronteras claras (`backend/src/skillmatch/modules/`) y cuya capa HTTP vive aparte (`backend/src/skillmatch/api/`). El frontend React es la única puerta de entrada de candidatos y empresas: no habla con la base de datos ni con los servicios de IA, solo con la API REST.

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

| Componente | Responsabilidad | Dónde |
|---|---|---|
| **Frontend** (React, TypeScript, Vite) | Interfaz de candidato y empresa, rutas protegidas y cliente de la API | `frontend/src/` |
| **API REST / OpenAPI** | Validación de entrada y salida, autenticación, autorización por rol, errores RFC 9457; contrato versionado en `backend/openapi.json` | `backend/src/skillmatch/api/` |
| **identity** | Registro, login, roles y autorización | `modules/identity` |
| **candidates** | Perfil, skills, preferencias, visibilidad, consentimiento granular y evidencias | `modules/candidates`, `modules/skills` |
| **companies / jobs** | Empresas y vacantes estructuradas | `modules/companies`, `modules/jobs` |
| **matching** | Ficha de encaje por requisito (cumplido / parcial / pendiente / no cumplido) y señal semántica auxiliar | `modules/matching`, `modules/embeddings` |
| **interactions** | Intereses, match mutuo y acceso al contacto | `modules/interactions` |
| **rag** | Recuperación con control de acceso, respuestas con citas y «no lo sé» | `modules/rag` |
| **audit / lifecycle** | Eventos de auditoría de solo inserción y cola de borrado de datos | `modules/audit`, `modules/lifecycle` |
| **PostgreSQL** | Fuente de verdad: cuentas, perfiles, vacantes, interacciones, consentimiento y auditoría | `backend/alembic/` (migraciones) |
| **Índice vectorial** | Índice derivado y recalculable; hoy **embebido**, con Qdrant como evolución prevista (ADR-0003) | `modules/embeddings`, `modules/rag` |
| **Adaptadores de IA** | Embeddings y LLM opcional detrás de interfaces propias, con guardrails | `modules/embeddings`, `modules/rag` |

**Qué pasa en una petición.**

1. El navegador carga el frontend y este llama a la API REST.
2. La API valida el token, **recarga la cuenta desde la base de datos** y aplica el rol guardado allí; nada que envíe el cliente (cabeceras, ids, roles) se usa como identidad ni como permiso (ver 10. Backend, autenticación y roles).
3. El módulo correspondiente ejecuta la lógica de dominio y lee o escribe en PostgreSQL.
4. Las operaciones sensibles escriben su evento de auditoría **en la misma transacción** que el cambio de negocio.
5. La respuesta devuelve solo lo que ese rol puede ver: la empresa recibe una vista seudonimizada hasta que hay interés mutuo verificado en servidor y consentimiento.

**Matching y RAG.** El matching filtra con criterios estructurados pertinentes, combina la evidencia de skills y proyectos confirmada por el candidato y construye la explicación a partir de factores deterministas: el LLM no puede inventar factores. El RAG aplica el control de acceso **antes** de recuperar contexto (el índice se filtra por tenant antes de calcular similitudes), responde con los identificadores de los fragmentos citados y contesta «No lo sé» si no hay evidencia suficiente. Los documentos recuperados se tratan como contenido, nunca como instrucciones. El embedder actual es un baseline determinista (hashing), no un modelo semántico preentrenado; cambiarlo o ajustar el umbral de similitud exige evaluarlo antes.

**Dependencias entre módulos.** Un test de arquitectura fija la dirección `audit` ← `lifecycle` ← `candidates`: `audit` es un módulo hoja que no importa a ningún otro.

**Qué es real hoy y qué es objetivo.** El diagrama describe lo que está implementado. La arquitectura objetivo de [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) (estado *propuesto*) añade piezas que **no forman parte del sistema desplegado**: Qdrant, cola Redis con *worker*, ingesta de fuentes, subida y parsing de documentos, y la extensión de navegador. En producción solo hay frontend, API y PostgreSQL (ver 7.1. Plataforma y topología desplegada).

**Principios de diseño:**

- **PostgreSQL como fuente de verdad;** lo derivado (vectores) se puede recalcular o borrar.
- **Autorización en el servidor:** ni la vista seudonimizada ni el interés mutuo dependen del frontend.
- **Explicabilidad antes que opacidad:** coincidencias por requisito, brechas y evidencias, sin porcentajes opacos.
- **Privacidad por diseño:** minimización, consentimiento granular y contacto solo tras interés mutuo.
- **IA acotada y supervisada:** ACL antes de recuperar, citas, abstención, datos externos no confiables y ninguna decisión automatizada de contratación o rechazo.
- **Sin complejidad prematura:** nada de microservicios hasta que exista una necesidad observada.

## 7. Despliegue, plataforma y operación / Deployment, Platform & Operations

> **Qué está verificado y qué no.** La aplicación está desplegada en Railway y las comprobaciones de 7.3 están registradas. Railway tiene habilitado el bloqueo de despliegue mediante CI y el healthcheck del backend está configurado en `/ready`. Las vías alternativas (publicación en Docker Hub y `deploy/deploy.sh`) existen en el repositorio y se prueban en CI, pero **no se han ejecutado contra infraestructura real**.

### 7.1. Plataforma y topología desplegada

La aplicación está desplegada en **Railway**, en el entorno `production`, región EU West, con una réplica por servicio. La topología de producción separa el frontend, la API y PostgreSQL:

```mermaid
flowchart LR
  U[Usuarios] --> FE[Frontend React]
  FE -->|HTTPS| API[Backend FastAPI]
  API -->|Red privada| PG[(PostgreSQL Railway)]
```

| Componente | Servicio | URL / acceso | Origen |
|---|---|---|---|
| Frontend | `skillmatch-frontend` | [https://skillmatch-web.up.railway.app](https://skillmatch-web.up.railway.app) | GitHub `JCRbit/skillmatch`, rama `main`, directorio raíz `/frontend`, Dockerfile `Dockerfile` relativo a esa raíz |
| Backend / API | `skillmatch-backend` | [https://api-skillmatch.up.railway.app](https://api-skillmatch.up.railway.app) (puerto 8000) | GitHub `JCRbit/skillmatch`, rama `main`, directorio raíz `/backend`, Dockerfile `/backend/Dockerfile` |
| PostgreSQL | `Postgres` | Solo red privada (`postgres.railway.internal`); sin acceso público | Plantilla de Railway `postgres-ssl:18` |

La web y la API son **dos orígenes**: la API debe permitir el origen del frontend con `SKILLMATCH_CORS_ALLOWED_ORIGINS` (lista JSON con el origen exacto, sin barra final; en producción no se admite `*`). La configuración de los servicios vive en Railway y **no está versionada en Git**.

**Stack:**

| Capa | Tecnología | Dónde se fija |
|---|---|---|
| API | Python 3.12, FastAPI, SQLAlchemy async (`asyncpg`), Alembic | `backend/pyproject.toml`, `backend/uv.lock` |
| Base de datos | PostgreSQL (fuente de verdad): 16 en local y CI, 18.7 en Railway | `compose.yaml`, `.github/workflows/ci.yml`; plantilla de Railway |
| Frontend | React 19, TypeScript, Vite | `frontend/package.json`, `frontend/package-lock.json` |
| Servidor web | Caddy 2 (`caddy:2-alpine`) sirviendo el frontend compilado | `frontend/Dockerfile`, `frontend/Caddyfile` |
| Imágenes | Dockerfile multietapa; etapa `production` con usuario no root (`app`, UID 10001), sin `uv` ni tests y con `HEALTHCHECK` en `/health` | `backend/Dockerfile` |
| CI | GitHub Actions (Python 3.12, Node 22) | `.github/workflows/ci.yml` |

### 7.2. CI/CD y despliegues

El repositorio utiliza GitHub Actions para validar cambios mediante el workflow de CI: `.github/workflows/ci.yml`. El único check que hay que exigir en `main` es `CI · gate`: solo es verde si todos los jobs lo son (un job fallido u omitido lo bloquea). Qué verifica cada job y cómo reproducirlo en local: [`docs/CI.md`](docs/CI.md).

Railway tiene habilitado el auto-deploy para los servicios de frontend y backend en el entorno `production`. También está habilitada y verificada la opción **Wait for CI** en ambos servicios, de modo que Railway espera al resultado de CI antes de continuar con el despliegue.

```mermaid
flowchart LR
  PR[Pull request] --> CI[CI · jobs]
  CI --> GATE[CI · gate]
  GATE -->|Verde| MERGE[Revisión humana y merge]
  MERGE --> RAILWAY[Railway · auto-deploy]
  RAILWAY --> FE[skillmatch-frontend]
  RAILWAY --> BE[skillmatch-backend]
```

**Importante:** el auto-deploy de Railway está habilitado en ambos servicios (backend y frontend). La opción **Wait for CI** también está habilitada y verificada en ambos. Esto permite que Railway espere a que CI finalice correctamente antes de continuar con el despliegue.

El despliegue de producción verificado tras las últimas actualizaciones corresponde a:

- **Backend:** commit `224a65e392739292cc8b8bddb79351325f893411`, desplegado en Railway.
- **Frontend:** commit `224a65e392739292cc8b8bddb79351325f893411`, desplegado en Railway.
- Ambos servicios reportaron ese mismo commit en sus endpoints de versión (`/version` y `/version.json`) durante la comprobación del 07/12/2026.

Los endpoints de versión exponen estos SHA: el backend mediante `/version` y el frontend mediante `/version.json`.

### 7.3. Verificación de producción

Las comprobaciones HTTP realizadas sobre el despliegue dieron estos resultados:

| Comprobación | Resultado |
|---|---|
| `GET https://api-skillmatch.up.railway.app/health` | HTTP 200; `{"status":"ok"}` |
| `GET https://api-skillmatch.up.railway.app/ready` | HTTP 200; base de datos `ok` |
| `GET https://api-skillmatch.up.railway.app/version` | HTTP 200; `git_sha` del backend verificado |
| `GET https://skillmatch-web.up.railway.app/` | HTTP 200; HTML servido |
| `GET https://skillmatch-web.up.railway.app/version.json` | HTTP 200; `git_sha` del frontend verificado |

Los endpoints `/version` y `/version.json` responden correctamente con HTTP 200 y exponen los SHA correspondientes a los commits desplegados.

**Healthcheck de Railway.** El servicio `skillmatch-backend` tiene configurado el healthcheck con estos valores:

| Ajuste | Valor |
|---|---|
| Healthcheck Path | `/ready` |
| Healthcheck Timeout | `30` segundos |
| Estado del deployment con la configuración aplicada | `SUCCESS` |

La configuración se verificó en los metadatos del deployment `3a2d8c1e-4da4-43d1-adae-ff51a2d8af77`, cuyo manifiesto refleja `healthcheckPath: "/ready"` y `healthcheckTimeout: 30`.

El endpoint `/ready` comprueba también la disponibilidad de la base de datos. La respuesta verificada fue:

```json
{
  "status": "ok",
  "checks": {
    "database": {
      "status": "ok"
    }
  }
}
```

### 7.4. Publicación de imágenes Docker

El repositorio incluye un workflow opcional (`.github/workflows/publish-image.yml`) para publicar las imágenes del backend y del frontend en Docker Hub.

Esta vía es independiente del despliegue de producción en Railway, que construye las imágenes directamente desde el repositorio mediante sus respectivos Dockerfiles.

La publicación en Docker Hub requiere configuración de repositorios, credenciales y aprobación del entorno correspondiente. No se considera una publicación realizada hasta verificar que las imágenes están disponibles en Docker Hub.

### 7.5. Runbook operativo

**Comprobar salud y disponibilidad desde Bash:**

```bash
API="https://api-skillmatch.up.railway.app"
WEB="https://skillmatch-web.up.railway.app"

curl -fsS "$API/health"
curl -fsS "$API/ready"
curl -fsS "$API/version"
curl -fsS "$WEB/"
curl -fsS "$WEB/version.json"
```

En **PowerShell**, `curl` es un alias de `Invoke-WebRequest` y no admite estas opciones: usar `curl.exe -fsS <url>` o `Invoke-RestMethod <url>`.

**Interpretación:**

- `/health` comprueba que la API responde.
- `/ready` comprueba también la disponibilidad de dependencias, incluida la base de datos.
- `/version` y `/version.json` exponen metadatos de versión, incluido el SHA del commit desplegado.
- Un frontend HTTP 200 confirma que se sirve la aplicación web, no que todos los flujos de usuario funcionen de extremo a extremo.
- Cada respuesta de la API lleva `X-Request-ID` para localizarla en los logs.

**Dónde se hace cada cosa en Railway:**

| Necesidad | Dónde |
|---|---|
| Estado y logs | Servicio → *Deployments* → logs del despliegue |
| Volver a una versión anterior | Servicio afectado → *Deployments* → menú de tres puntos del deployment anterior → *Rollback*, si está disponible. Railway recupera la imagen y las variables personalizadas, pero no revierte la base de datos. La disponibilidad depende de la retención de deployments del plan. |
| Variables y secretos | Servicio → *Variables*. Nunca en Git ni en este README |
| Acceder a la base de datos | `railway connect Postgres` (túnel cifrado); **no** activar el acceso público |
| Copias de seguridad | Servicio Postgres → *Backups* |
| Healthcheck | Servicio backend → *Settings* → *Deploy* → Healthcheck |
| Bloqueo por CI | Servicio → *Settings* → configuración de despliegue → *Wait for CI* |

**Operación y recuperación:**

1. Consultar el estado y los logs del servicio afectado en Railway.
2. Comprobar `/health` y `/ready` del backend y la URL raíz del frontend.
3. Ante una regresión, identificar el deployment anterior correcto y, desde el servicio afectado, abrir *Deployments*. Usar el menú de tres puntos de ese deployment y seleccionar *Rollback*, si está disponible. Repetir la operación en backend y frontend cuando corresponda. Después, verificar `/health`, `/ready` y los flujos principales. El rollback no revierte los cambios de la base de datos.
4. Antes de una operación destructiva sobre datos, confirmar que existe un backup utilizable. La restauración de backups está verificada; seguir el procedimiento operativo del entorno y comprobar `/ready` tras recuperar la base de datos.
5. No incluir tokens, contraseñas, datos personales ni dumps de producción en logs, commits o documentación.

**Migraciones.** El servicio backend de Railway tiene configurado `alembic upgrade head` como *Pre-deploy Command*. Railway ejecuta este comando después de construir la imagen y antes de iniciar la nueva versión de la aplicación. Si el comando falla, el despliegue no debe continuar. La imagen `production` incluye Alembic y los archivos de migración; el comando de arranque de la aplicación sigue iniciando Uvicorn. El script `backend/start_render.sh` se mantiene para Render y no interviene en el despliegue de Railway.

La ejecución del *Pre-deploy Command* se verificó en Railway el 07/12/2026 mediante los logs del backend, que muestran la inicialización del contexto PostgreSQL de Alembic antes del arranque de Uvicorn. El backend quedó `Online` y `/ready` devolvió HTTP 200.

La revisión de Alembic aplicada en producción se había comprobado mediante `SELECT version_num FROM alembic_version;`. El resultado (`e2f3a4b5c6d7`) coincidía con el `head` local durante aquella comprobación.

La ejecución del *Pre-deploy Command* se verificó en Railway el 07/12/2026 mediante los logs del backend, que muestran la inicialización del contexto PostgreSQL de Alembic antes del arranque de Uvicorn. El backend quedó `Online` y `/ready` devolvió HTTP 200.

La revisión de Alembic aplicada en producción se había comprobado mediante `SELECT version_num FROM alembic_version;`. El resultado (`e2f3a4b5c6d7`) coincidía con el `head` local durante aquella comprobación.

La revisión de Alembic aplicada en producción se comprobó mediante `SELECT version_num FROM alembic_version;`. El resultado (`e2f3a4b5c6d7`) coincide con el `head` local de Alembic (`e2f3a4b5c6d7`), por lo que no se detectó desfase entre la revisión aplicada y la revisión actual del repositorio durante esa comprobación.

### 7.6. Alternativa de despliegue: host Docker con rollback

El repositorio incluye una alternativa de despliegue en un host Docker, documentada en el ADR-0009 (`docs/decisions/ADR-0009-demo-deployment.md`).

El sistema permite:

- Consultar el estado y el historial de despliegues.
- Desplegar versiones identificadas por su SHA de 40 caracteres.
- Comprobar las imágenes y sus etiquetas `revision`.
- Realizar copias de seguridad de la base de datos.
- Ejecutar migraciones y comprobaciones de disponibilidad.
- Revertir despliegues, con restricciones cuando se han producido cambios de esquema.

Para consultar las operaciones disponibles:

- `deploy/deploy.sh --help`
- `bash scripts/test_deploy.sh`

Los códigos de salida son `0` (correcto), `1` (fallo), `2` (uso o configuración incorrectos) y `3` (operación rechazada porque requiere una decisión explícita).

### 7.7 Limitaciones conocidas

- **Diferencia entre PostgreSQL de producción y entornos locales/CI:** producción utiliza PostgreSQL 18.7, mientras que los entornos locales y CI utilizan PostgreSQL 16. Las migraciones y consultas deben mantenerse compatibles y esta diferencia debe considerarse en las validaciones.
- **Plan y recursos de Railway:** la disponibilidad, capacidad y persistencia dependen del plan contratado y de la configuración de los servicios. Deben revisarse antes de ampliar el uso del despliegue.
- **Monitorización y respuesta a incidentes:** no existe todavía un sistema completo de monitorización externa, alertas y procedimiento de guardia.

Más detalle: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) · [`docs/CI.md`](docs/CI.md) · [`docs/DEMO_RUNBOOK.md`](docs/DEMO_RUNBOOK.md) · [`docs/OBSERVABILITY_RUNBOOK.md`](docs/OBSERVABILITY_RUNBOOK.md).

## 8. Equipo y forma de trabajo / Team & Workflow

| Persona | Rol | Foco principal |
|---|---|---|
| Vanessa (garciaguadalupevanessa-bit) | PO | Alcance, prioridad, criterios de aceptación, validación producto |
| Javier (JCRbit) | SM / técnico | Flujo, bloqueos, calidad de proceso, contribución técnica |
| Juan Manuel (juandelaf1) | Datos / Matching / IA eval | Embeddings, matching, evaluación, RAG guardrails, docs técnicos |
| Isabela (Isabela-Tellez) | Frontend / UX | Flujos candidato/empresa, UI, integración frontend |
| Luis (luiselallali18-hub) | Backend / integración | API, esquema/migraciones, permisos, integración |

### Contribuciones al desarrollo / Development Contributions

El desarrollo del proyecto abarca la experiencia de candidato y empresa, la presentación explicable del matching y los mecanismos de revisión asociados.

**Taxonomía de skills**

- Implementación y validación de un catálogo local de 80 skills, con identificadores canónicos, alias, categorías y referencia ESCO cuando existe.
- Normalización y resolución exacta de alias, evitando colisiones entre competencias distintas (por ejemplo, Java y JavaScript).
- Evidencias:
  - `backend/src/skillmatch/modules/skills/`
  - `backend/tests/unit/test_skills_taxonomy.py`
  - `backend/tests/unit/test_skills_normalizer.py`

**Matching y ficha de encaje**

- Integración de `RequirementFitCard` en las vistas de candidato y empresa, con resultados explicables por requisito.
- Presentación de estados (`covered`, `partial`, `pending` y `not_covered`), fuentes, evidencias disponibles, fechas de observación y avisos de resultados desactualizados.
- Trazabilidad de la ejecución mediante versión de reglas, fecha e identificador `run_id`.
- La cobertura de evidencia expresa la disponibilidad de información para evaluar los requisitos de habilidades:
  - **Numerador:** número de requisitos de habilidades esenciales y deseables que tienen alguna fuente de evidencia (`source` distinto de `none`).
  - **Denominador:** número total de requisitos de habilidades esenciales y deseables.
  - **Proporción:** numerador dividido entre denominador. Si no existen requisitos de habilidades, la proporción es `null`.
- Esta cobertura no mide idoneidad, cumplimiento global, probabilidad de contratación ni constituye una puntuación de selección. La ficha no realiza descartes automáticos y requiere revisión humana.
- Evidencias:
  - `frontend/src/components/RequirementFitCard.tsx`
  - `frontend/src/components/CandidateOpportunitiesBoard.tsx`
  - `frontend/src/components/CompanyVacancyMatching.tsx`

**Auditoría contrafactual de sesgo**

- Verificación técnica de invariancia del flujo M-01 ante cinco cambios aislados: nombre, género expresado en texto, universidad, ciudad e idiomas.
- Los escenarios sintéticos comprobaron que esos cambios no alteraban el plan de siguientes pasos ni las versiones de reglas evaluadas.
- La auditoría aporta evidencia técnica para esos escenarios concretos; no demuestra equidad estadística ni ausencia general de sesgo en producción.
- Evidencia: `docs/MATCHING_EVALUATION.md`, apartado E-04.

**Interfaz de candidato y declaraciones**

- Desarrollo de componentes de perfil y skills en el panel de candidato.
- Incorporación de una sección de experiencia transversal con dos preguntas guiadas y contenido identificado explícitamente como declaración del candidato.
- Las declaraciones no se consideran evidencia observada ni se incorporan al cálculo de `evidence_coverage`.
- Evidencias:
  - `frontend/src/components/SkillsSection.tsx`
  - `frontend/src/components/CrossFunctionalDeclarationSection.tsx`

**Experiencia de entrevista**

- Incorporación de una interfaz de entrevista para el rol de talento: selección de perfil, preguntas, respuestas, feedback y revisión humana mediante aprobación o rechazo.
- El flujo se orquesta con LangGraph y mantiene un comportamiento determinista, sin generación mediante LLM ni persistencia durable del resultado de revisión en la implementación actual.
- La revisión humana se mantiene separada de cualquier puntuación o ranking del candidato.
- Evidencias:
  - `frontend/src/pages/InterviewPage.tsx`
  - `docs/INTERVIEW_AGENT_FLOW.md`

**Forma de trabajo:** ramas cortas por issue, PR a `main`, CI verde, review humano, DoD (`docs/DEFINITION_OF_DONE.md`), trazabilidad `Refs/Closes #n`, sin PII/secretos.

## 9. Quickstart local

### 9.1. Requisitos

- Docker + Docker Compose
- Git
- (Opcional) Python 3.12 + uv (backend local)
- (Opcional) Node.js 22 (frontend local; es la versión de CI y de `docs/LOCAL_DEVELOPMENT.md`). Con Docker no hace falta: el servicio `web` usa `node:26-alpine`.

### 9.2. Configurar

```bash
git clone https://github.com/JCRbit/skillmatch.git
cd skillmatch
cp .env.example .env
# Configura POSTGRES_PASSWORD y SKILLMATCH_AUTH_SERVICE_SECRET
```

### 9.3. Levantar stack

```bash
docker compose up --build -d
docker compose exec api alembic upgrade head
```

| Servicio | URL |
|---|---|
| Frontend | [http://127.0.0.1:5173](http://127.0.0.1:5173) |
| API | [http://127.0.0.1:8000](http://127.0.0.1:8000) |
| Docs API (non-prod) | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |
| Health | [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) |
| Ready | [http://127.0.0.1:8000/ready](http://127.0.0.1:8000/ready) |
| Version | [http://127.0.0.1:8000/version](http://127.0.0.1:8000/version) |

### 9.4. Calidad backend

```bash
cd backend
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest -q
```

### 9.5. Seed sintético (opcional)

```bash
docker compose exec api python -m skillmatch.cli.seed --dataset /app/data/synthetic/v1 --dry-run
docker compose exec api python -m skillmatch.cli.seed --dataset /app/data/synthetic/v1
```

### 9.6. Comprobar la instalación desde cero

Desde una máquina limpia, ejecuta `bash scripts/verify_clean_install.sh`. El script utiliza un proyecto Compose aislado, aplica las migraciones, carga el dataset sintético dos veces, verifica que la segunda carga no cree filas y comprueba la API y el frontend. Al terminar elimina solo los contenedores y el volumen de ese proyecto temporal.

## 10. Backend, autenticación y roles / Backend, Authentication & Roles

**Stack:** FastAPI sobre Python 3.12, SQLAlchemy async con PostgreSQL (16 en local y CI, 18.7 en Railway; SQLite en pruebas), migraciones Alembic, contrato OpenAPI versionado en `backend/openapi.json`. El backend vive en `backend/`, con la lógica de dominio separada en `backend/src/skillmatch/modules/` (identidad, candidatos, empresas, vacantes, matching, interacciones, entrevista, adversarial) y la capa HTTP en `backend/src/skillmatch/api/`.

### 10.1. Endpoints de autenticación

| Endpoint | Acceso | Qué hace |
|---|---|---|
| `POST /api/v1/auth/register` | público | Crea una cuenta `talento` (candidato) o `empresa` |
| `POST /api/v1/auth/login` | público | Cambia email y contraseña por un token, la identidad y el rol |
| `GET /api/v1/auth/me` | cualquier cuenta con sesión | La cuenta detrás del token, leída de la base de datos |

Las contraseñas se guardan como hash y el token se firma con `SKILLMATCH_AUTH_SERVICE_SECRET`. En cada petición protegida se verifica firma y caducidad y **se recarga la cuenta desde la base de datos**: tiene que existir y estar `active`. La autorización usa el **rol guardado en la base de datos**, así que un rol falseado en el token, aunque la firma sea válida, no escala permisos. Nada que el cliente envíe por su cuenta (cabeceras, ids, roles en el cuerpo) se usa como identidad ni como permiso.

### 10.2. Roles

Los nombres del modelo de datos son el vocabulario público: **Candidate = `talento`, Company = `empresa`, Admin = `admin`.**

- `talento`: gestiona su propio perfil, skills, proyectos y matches.
- `empresa`: gestiona su propio perfil, sus vacantes y los matches asociados a sus vacantes.
- `admin`: rol reservado que no puede crearse mediante el registro público. Tiene acceso a las rutas administrativas protegidas para consultar la auditoría y supervisar o recuperar la cola de eliminación. Además, las comprobaciones de propiedad de recursos permiten el acceso administrativo cuando se aplica `verify_resource_ownership`.

Cada endpoint aplica sus propias restricciones de rol y autorización. La identidad y el rol se obtienen de la cuenta almacenada en la base de datos; nunca se confía en los valores enviados por el cliente.

Los errores son documentos RFC 9457 (`application/problem+json`), con un identificador de correlación pero sin detalles internos. Detalle completo en [`docs/AUTHENTICATION.md`](docs/AUTHENTICATION.md).

## 11. Privacidad / Privacy

- **Vista seudonimizada:** en el estadio de descubrimiento la empresa ve un perfil sin identidad, contacto ni enlaces externos. Es *blind hiring* por diseño, no una opción del cliente.
- **Consentimiento explícito para el contacto:** el contacto de la empresa solo se comparte cuando el candidato lo autoriza para ese match concreto. Sin esa autorización, el campo no se sirve.
- **Visibilidad bajo control del candidato:** el perfil nace privado; el candidato decide si las empresas pueden descubrirlo y si se muestra su ubicación.
- **Recursos ajenos y recursos inexistentes responden igual:** así una respuesta no sirve para averiguar qué identificadores existen.
- **Minimización y borrado:** solo se recoge lo necesario para la finalidad, y la eliminación de cuenta pasa por un outbox con confirmaciones por destino (`docs/AUDIT_AND_LIFECYCLE.md`).

### 11.1. Límites que conviene decir en voz alta

- La primera capa RGPD en el registro y la trazabilidad de consentimiento están documentadas como **pendiente post-MVP** en [`docs/SECURITY_PRIVACY.md`](docs/SECURITY_PRIVACY.md), no implementadas.
- El rate limiting es **por proceso**, no distribuido ([`docs/RATE_LIMITING.md`](docs/RATE_LIMITING.md)).
- El conjunto de pruebas mide lo que el código hace, no lo que un despliegue real haría bajo carga.

## 12. Pruebas de seguridad / Security Tests

La suite ejecuta **118 pruebas de seguridad** agrupadas en ocho familias, cada una dentro del job `Code · lint y tests` de CI, de modo que no pueden quedarse pendientes y olvidarse:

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

El barrido de IDOR se **genera a partir del documento OpenAPI** y recorre 27 operaciones sobre seis parámetros de recurso: si mañana se añade una ruta con un id, el barrido la incluye sin que nadie se acuerde de añadirla a mano. Tres jobs de CI cubren lo que pytest no puede comprobar: escaneo heurístico de secretos, `gitleaks` sobre el árbol y la historia, y auditoría de dependencias con `pip-audit` y `npm audit`.

El informe completo, con cada familia enlazada a su fichero y al job que la ejecuta, y con lo que el informe **no** demuestra, está en [`docs/SECURITY_TEST_REPORT.md`](docs/SECURITY_TEST_REPORT.md).

## 13. Flujo de entrevista en LangGraph / Interview Flow on LangGraph

El flujo de entrevista inicial está implementado como un grafo de LangGraph en `backend/src/skillmatch/modules/interview/`. El orden de los nodos es un dato del código (`INTERVIEW_GRAPH`), y los tests lo comparan nodo a nodo: añadir o reordenar un paso rompe la suite en lugar de colarse.

```mermaid
flowchart TD
  START([Inicio]) --> GET[get_context]
  GET --> PREP[prepare_questions]
  PREP --> COLLECT[collect_answers]
  COLLECT --> FEEDBACK[generate_feedback]
  FEEDBACK --> REVIEW[human_review]
  REVIEW -->|Aprobado| SAVE[save_result]
  REVIEW -->|Rechazado| END([Fin])
  SAVE --> END
  COLLECT -->|Error| ERROR[error_handling]
  FEEDBACK -->|Error| ERROR
```

- `get_context` etiqueta las fuentes que el resultado va a citar: perfiles de rol versionados y taxonomía de skills. No recupera documentos ni autoriza nada.
- `prepare_questions` construye las preguntas a partir de las skills esenciales del perfil de rol pedido.
- `collect_answers` guarda las respuestas y detecta las que intentan que el asistente decida por una persona.
- `generate_feedback` separa lo que el candidato **afirma** de sí mismo (afirmaciones sin verificar) de lo que conviene **preparar** (sugerencias).
- `human_review` registra la decisión de una persona sobre el borrador. Sin aprobación, el flujo se detiene aquí.
- `save_result` acepta el resultado y se niega si no hubo revisión humana.
- `error_handling` anota el fallo sin descartar lo recogido hasta ese momento.

Tres garantías del criterio de aceptación: las afirmaciones del candidato van marcadas como no verificadas, la versión y las fuentes quedan registradas, y **ningún nodo decide por una persona**. Lo que el flujo todavía no hace, y por qué, está en [`docs/INTERVIEW_AGENT_FLOW.md`](docs/INTERVIEW_AGENT_FLOW.md).

## 14. Seguridad, privacidad y gobernanza IA / Security, Privacy & AI Governance

- **Privacidad por diseño:** minimización, consentimiento granular, seudonimización inicial, contacto solo tras match mutuo verificado.
- **Seguridad:** validación entrada/salida, RBAC servidor, logs sin secretos/PII, checks CI.
- **IA responsable:** no decisión automática; RAG con ACL/citas/no-knowledge; evaluación y auditoría según docs.
- **Datos:** solo sintéticos en demo/tests. Vulnerabilidades: `SECURITY.md`.

## 15. Documentación / Documentation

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
| Guion de demo | `docs/DEMO_RUNBOOK.md` |
| Calidad / DoD | `docs/QUALITY_GATES.md`, `docs/DEFINITION_OF_DONE.md` |
| Roadmap / equipo | `docs/ROADMAP_6_WEEKS.md`, `docs/RACI.md`, `docs/TEAM_WORKING_AGREEMENT.md` |


## 15.1. Documentación de la rama de integración local (no publicada)

> Esta sección describe trabajo en la rama local `local/integracion-ui-juan-pruebas` (no mergeada a `main`, no desplegada). No sustituye el estado oficial de `main`/Railway.

- Inventario de implementaciones: [`docs/reports/skillmatch-implementation-inventory.md`](docs/reports/skillmatch-implementation-inventory.md)
- Evaluación pre-integración: [`docs/reports/pre-integration-assessment-2026-12-09.md`](docs/reports/pre-integration-assessment-2026-12-09.md)
- Validación local: [`docs/reports/final-local-validation-2026-12-09.md`](docs/reports/final-local-validation-2026-12-09.md)
- Checklist pruebas manuales: [`docs/reports/manual-test-checklist-2026-12-09.md`](docs/reports/manual-test-checklist-2026-12-09.md)
- Guía Google/Email: [`docs/drafts/GOOGLE-EMAIL-SETUP.md`](docs/drafts/GOOGLE-EMAIL-SETUP.md)

**Notas:** Google Sign-In y SMTP real requieren configuración externa (ver `.env.example` y guía). No se declaran validados con proveedores reales en esta rama sin evidencia. Nonce/rate limit son en memoria por proceso (revisar antes de multi-worker).

## 16. Contribución / Contributing

- Lee `AGENTS.md` y `START_HERE.md` antes de cambiar código.
- PR pequeño, con tests, sin PII/secretos, con trazabilidad (`Refs/Closes #n` según DoD).
- No abrir PRs de ruido; consolidar cambios relacionados.

## 17. Licencia / License

Pendiente de confirmación en el repositorio (añadir `LICENSE` si corresponde). / Pending repository confirmation (add `LICENSE` if applicable).
