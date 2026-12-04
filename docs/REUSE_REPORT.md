# R-02 - Informe final de reutilización legacy

> **Estado:** final (pendiente revisión humana de Javi y aceptación PO).  
> **Regla:** evidencia desde `docs/legacy-audit/*`, `docs/REUSE_REGISTER.csv` y ADRs; sin copiar código legacy al repo nuevo.  
> **Fecha:** 2026-12-04

## 1. Resumen ejecutivo

- **Legacy auditado:** `TinderJob_Fork` (auditoría read-only, fase 0). Evidencia: `docs/legacy-audit/README.md`, `01`-`09`.
- **Decisión general:** **no copiar módulos completos**. Reutilizar solo como **referencia** o **adaptación controlada** cuando haya evidencia, derechos/licencia claros y tests.
- **Resultado:** SkillMatch se reconstruye como producto nuevo (FastAPI + PostgreSQL + React + CI), con trazabilidad. El legacy aporta aprendizaje, no runtime.

## 2. Matriz de reutilización (evidencia)

| Componente legacy | Evidencia | Decisión | Justificación | Destino en SkillMatch | Riesgos / controles |
|---|---|---|---|---|---|
| `src/scraper/extract_tecnoempleo.py` | R01, `docs/legacy-audit/07-reuse-register.md` | **ADAPTAR / REFERENCIA** | Lógica útil como referencia; acoplada a HTML y riesgos de fuente | No copiar; si se retoma, pipeline propio con permisos, validación y tests | Verificar ToS/licencia; no scraping no autorizado |
| `src/data_processing/clean_tecnoempleo_data.py` | R02 | **ADAPTAR** | Limpieza/normalización potencialmente útil | Reimplementar idea en pipeline propio con validación, esquema y tests | Tests antes/después; datos sintéticos |
| Notebooks análisis 01-05 | R03-R06 | **REFERENCIA / PENDIENTE** | Útiles para entender datos/sesgos, no producto | Solo referencia para evaluación/gobernanza | No ejecutar sin control; no importar como código |
| `app/streamlit_app.py` | R07 | **REESCRIBIR / REFERENCIA UI** | No encaja con arquitectura React+FastAPI | Referencia UX; reconstruido en frontend/API actual | No copiar; evitar deuda UI acoplada |
| `src/analytics/statistical_analysis.py` | R08 | **DESCARTAR / REESCRIBIR** | Vacío, sin valor | Ninguno | N/A |
| `data/raw/tecnoempleo_jobs.csv` | R09 | **DESCARTAR** | Datos sin autorización/licencia verificada | No importar; usar datasets sintéticos | Riesgo legal/PII/licencia |
| README/docs legacy | R10 | **REFERENCIA** | Contexto histórico | Solo referencia | No copiar claims como hechos |
| `requirements.txt` legacy | R11 | **ADAPTAR** | Sin lockfile/validación completa | Nuevo stack con lockfiles y CI | Revisar licencias/CVEs |

## 3. Patrones externos (`docs/REUSE_REGISTER.csv`)

| Patrón / repo | Decisión | Condición | Riesgo |
|---|---|---|---|
| Streamlit dashboard / TinderJob_Fork | REFERENCE_ONLY provisional | revisión UX manual, licencia a verificar | Mantener separado de React UI |
| datascry/openroles | REFERENCE_ONLY | verificar implementación y fuentes | Código MIT; datos CC BY-SA 4.0 - no confundir licencias |
| CoderSATTY/Jobs-Tinder | REFERENCE_ONLY | inspección código + tests grounding | README no es prueba de producción |
| Gsync/jobsync | REFERENCE_ONLY | inspección esquema/tests | Informar tracker, no copiar |
| Boki136/Jobbing | REFERENCE_ONLY | confirmar LICENSE | Licencia no confirmada |
| GabeGiro/EasyApplyJobsBot | **DO_NOT_REUSE** | N/A | ToS/seguridad/credenciales; Apply Copilot no auto-submit ni credenciales |

## 4. Reutilización como conocimiento (sin copy-paste)

- Señales de normalización/limpieza de skills/modalidad/salario (referencia R02).
- Lecciones de sesgo/datos faltantes para gobernanza/evaluación.
- Confirmación de que el legacy no cubre el MVP objetivo (matching explicable, consentimiento, RAG guardado, RBAC, CI, trazabilidad).

## 5. Alineación con arquitectura nueva

- **Repo boundary / stack / source of truth**: ADR-0001, ADR-0002, ADR-0003.
- **Matching explicable / sin decisión automática**: ADR-0005.
- **Jobs async / agent harness**: ADR-0004, ADR-0006.
- **Auditoría / borrado / outbox**: ADR-0007, ADR-0008.
- **Interés mutuo / contacto**: ADR-0009.
- **Runbooks**: `docs/LEGACY_AUDIT_RUNBOOK.md`, `docs/OBSERVABILITY_RUNBOOK.md`, `docs/DEPLOYMENT.md`.

## 6. Estado de cierre R-02

- [x] Registro de reutilización consolidado (`docs/REUSE_REGISTER.csv` + `docs/legacy-audit/07-reuse-register.md`).
- [x] Informe final creado con evidencia y decisiones.
- [ ] Revisión humana de Javi (SM/técnico).
- [ ] Aceptación de Vanessa (PO).
- [ ] Verificar licencias/derechos antes de cualquier adaptación real de código externo.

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
