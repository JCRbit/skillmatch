# R-02 (borrador) — Informe final de reutilización legacy + ADRs + runbook

> **Estado:** BORRADOR para revisión (Javi). No cierra el registro sin validación humana.
> **Issue:** #88 · **Hito:** M4 · **Aceptación:** "Registro de reutilización cerrado"

## 1. Artefactos base (ya existentes)

- Registro: `docs/REUSE_REGISTER.csv` (contiene filas con estado `UNKNOWN`/`REFERENCE_ONLY provisional`).
- Auditoría legacy: `docs/legacy-audit/` (inventario, arquitectura, dependencias/licencias, riesgos, calidad/reproducibilidad, code quality/testing, reuse register, reconstrucción/backlog).
- ADRs: `docs/adr/ADR-0001`..`ADR-0006`.
- Runbooks/docs operativas: `docs/OBSERVABILITY_RUNBOOK.md`, `docs/LOCAL_DEVELOPMENT.md`, `docs/DEPLOYMENT.md`.

### Evidencia legacy disponible (enlazar en CSV al cerrar)

| Área | Archivo |
|---|---|
| Inventario | `docs/legacy-audit/01-repository-inventory.md` |
| Arquitectura/flujo | `docs/legacy-audit/02-architecture-and-data-flow.md` |
| Dependencias/licencias | `docs/legacy-audit/03-dependencies-and-licensing.md` |
| Riesgos seguridad/datos | `docs/legacy-audit/04-security-and-data-risks.md` |
| Calidad/reproducibilidad | `docs/legacy-audit/05-data-quality-and-reproducibility.md` |
| Calidad código/tests | `docs/legacy-audit/06-code-quality-and-testing.md` |
| Registro de reutilización | `docs/legacy-audit/07-reuse-register.md` |
| Evaluación arquitectura target | `docs/legacy-audit/08-target-architecture-assessment.md` |
| Plan rebuild/backlog | `docs/legacy-audit/09-rebuild-plan-and-backlog.md` |

## 2. Trabajo pendiente para cerrar #88

| Tarea | Evidencia esperada | Estado |
|---|---|---|
| Revisar cada fila de `docs/REUSE_REGISTER.csv` | Estado final por fila: `REUSE`, `ADAPT`, `REFERENCE_ONLY`, `DO_NOT_REUSE` o `UNKNOWN` con plan | Pendiente |
| Enlazar evidencia por componente | Ruta a informe en `docs/legacy-audit/` o nota de auditoría | Pendiente |
| Confirmar licencias/derechos de datos | Nota por fuente (código, datos, ToS) | Pendiente |
| Revisar ADRs 0001-0006 | Fecha de revisión/estado vigente o actualización | Pendiente |
| Verificar runbook en entorno limpio | Comando/resultado o checklist de máquina limpia | Pendiente |
| Revisión humana | Aprobación de Javi | Pendiente |

### Estado actual del CSV (snapshot 2026-12-01)

| Componente | Fuente | Estado CSV | Nota |
|---|---|---|---|
| Legacy offer scraper | TinderJob_Fork | UNKNOWN | No copiar antes de auditoría completa |
| Cleaning/normalization | TinderJob_Fork | UNKNOWN | Útil solo si determinista + tests |
| Streamlit dashboard | TinderJob_Fork | REFERENCE_ONLY provisional | Referencia UX, no copiar a React |
| Offer ingestion patterns | datascry/openroles | REFERENCE_ONLY | Código MIT; datos CC BY-SA 4.0 (verificar) |
| Semantic matching/RAG | CoderSATTY/Jobs-Tinder | REFERENCE_ONLY | README no es prueba de producción |
| Candidate job tracker | Gsync/jobsync | REFERENCE_ONLY | Patrón de workflow, privacidad |
| Job CRUD role flow | Boki136/Jobbing | REFERENCE_ONLY | Licencia no confirmada |
| Auto-apply automation | GabeGiro/EasyApplyJobsBot | DO_NOT_REUSE | Riesgo ToS/credenciales/auto-submit |

## 3. Criterio de cierre propuesto

- [ ] No quedan filas `UNKNOWN` sin plan y owner.
- [ ] Cada decisión tiene evidencia enlazada.
- [ ] ADRs revisados; cambios registrados si aplica.
- [ ] Runbook verificado (arranque, logs, health, migraciones, rollback, demo).
- [ ] Revisión humana de Javi.

## 4. Nota de seguridad

No copiar código/datos legacy al repo nuevo sin evidencia de licencia, necesidad y revisión. Artefactos con riesgo de ToS/credenciales/auto-submit (p. ej. auto-apply bots) permanecen como `DO_NOT_REUSE`.
