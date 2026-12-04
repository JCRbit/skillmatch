# R-02 - Informe final de reutilizaci?n legacy

> **Estado:** final (pendiente revisi?n humana de Javi y aceptaci?n PO).  
> **Regla:** evidencia desde `docs/legacy-audit/*`, `docs/REUSE_REGISTER.csv` y ADRs; sin copiar c?digo legacy al repo nuevo.  
> **Fecha:** 2026-12-04

## 1. Resumen ejecutivo

- **Legacy auditado:** `TinderJob_Fork` (auditor?a read-only, fase 0). Evidencia: `docs/legacy-audit/README.md`, `01`-`09`.
- **Decisi?n general:** **no copiar m?dulos completos**. Reutilizar solo como **referencia** o **adaptaci?n controlada** cuando haya evidencia, derechos/licencia claros y tests.
- **Resultado:** SkillMatch se reconstruye como producto nuevo (FastAPI + PostgreSQL + React + CI), con trazabilidad. El legacy aporta aprendizaje, no runtime.

## 2. Matriz de reutilizaci?n (evidencia)

| Componente legacy | Evidencia | Decisi?n | Justificaci?n | Destino en SkillMatch | Riesgos / controles |
|---|---|---|---|---|---|
| `src/scraper/extract_tecnoempleo.py` | R01, `docs/legacy-audit/07-reuse-register.md` | **ADAPTAR / REFERENCIA** | L?gica ?til como referencia; acoplada a HTML y riesgos de fuente | No copiar; si se retoma, pipeline propio con permisos, validaci?n y tests | Verificar ToS/licencia; no scraping no autorizado |
| `src/data_processing/clean_tecnoempleo_data.py` | R02 | **ADAPTAR** | Limpieza/normalizaci?n potencialmente ?til | Reimplementar idea en pipeline propio con validaci?n, esquema y tests | Tests antes/despu?s; datos sint?ticos |
| Notebooks an?lisis 01-05 | R03-R06 | **REFERENCIA / PENDIENTE** | ?tiles para entender datos/sesgos, no producto | Solo referencia para evaluaci?n/gobernanza | No ejecutar sin control; no importar como c?digo |
| `app/streamlit_app.py` | R07 | **REESCRIBIR / REFERENCIA UI** | No encaja con arquitectura React+FastAPI | Referencia UX; reconstruido en frontend/API actual | No copiar; evitar deuda UI acoplada |
| `src/analytics/statistical_analysis.py` | R08 | **DESCARTAR / REESCRIBIR** | Vac?o, sin valor | Ninguno | N/A |
| `data/raw/tecnoempleo_jobs.csv` | R09 | **DESCARTAR** | Datos sin autorizaci?n/licencia verificada | No importar; usar datasets sint?ticos | Riesgo legal/PII/licencia |
| README/docs legacy | R10 | **REFERENCIA** | Contexto hist?rico | Solo referencia | No copiar claims como hechos |
| `requirements.txt` legacy | R11 | **ADAPTAR** | Sin lockfile/validaci?n completa | Nuevo stack con lockfiles y CI | Revisar licencias/CVEs |

## 3. Patrones externos (`docs/REUSE_REGISTER.csv`)

| Patr?n / repo | Decisi?n | Condici?n | Riesgo |
|---|---|---|---|
| Streamlit dashboard / TinderJob_Fork | REFERENCE_ONLY provisional | revisi?n UX manual, licencia a verificar | Mantener separado de React UI |
| datascry/openroles | REFERENCE_ONLY | verificar implementaci?n y fuentes | C?digo MIT; datos CC BY-SA 4.0 - no confundir licencias |
| CoderSATTY/Jobs-Tinder | REFERENCE_ONLY | inspecci?n c?digo + tests grounding | README no es prueba de producci?n |
| Gsync/jobsync | REFERENCE_ONLY | inspecci?n esquema/tests | Informar tracker, no copiar |
| Boki136/Jobbing | REFERENCE_ONLY | confirmar LICENSE | Licencia no confirmada |
| GabeGiro/EasyApplyJobsBot | **DO_NOT_REUSE** | N/A | ToS/seguridad/credenciales; Apply Copilot no auto-submit ni credenciales |

## 4. Reutilizaci?n como conocimiento (sin copy-paste)

- Se?ales de normalizaci?n/limpieza de skills/modalidad/salario (referencia R02).
- Lecciones de sesgo/datos faltantes para gobernanza/evaluaci?n.
- Confirmaci?n de que el legacy no cubre el MVP objetivo (matching explicable, consentimiento, RAG guardado, RBAC, CI, trazabilidad).

## 5. Alineaci?n con arquitectura nueva

- **Repo boundary / stack / source of truth**: ADR-0001, ADR-0002, ADR-0003.
- **Matching explicable / sin decisi?n autom?tica**: ADR-0005.
- **Jobs async / agent harness**: ADR-0004, ADR-0006.
- **Auditor?a / borrado / outbox**: ADR-0007, ADR-0008.
- **Inter?s mutuo / contacto**: ADR-0009.
- **Runbooks**: `docs/LEGACY_AUDIT_RUNBOOK.md`, `docs/OBSERVABILITY_RUNBOOK.md`, `docs/DEPLOYMENT.md`.

## 6. Estado de cierre R-02

- [x] Registro de reutilizaci?n consolidado (`docs/REUSE_REGISTER.csv` + `docs/legacy-audit/07-reuse-register.md`).
- [x] Informe final creado con evidencia y decisiones.
- [ ] Revisi?n humana de Javi (SM/t?cnico).
- [ ] Aceptaci?n de Vanessa (PO).
- [ ] Verificar licencias/derechos antes de cualquier adaptaci?n real de c?digo externo.

## 7. Evidencia

- `docs/legacy-audit/README.md`
- `docs/legacy-audit/07-reuse-register.md`
- `docs/legacy-audit/09-rebuild-plan-and-backlog.md`
- `docs/REUSE_REGISTER.csv`
- `docs/decisions/ADR-0001-repo-boundary.md` a `ADR-0009-demo-deployment.md`
- `docs/LEGACY_AUDIT_RUNBOOK.md`
- `docs/OBSERVABILITY_RUNBOOK.md`
- `docs/DEPLOYMENT.md`
- `docs/DECISION_LOG.md`
