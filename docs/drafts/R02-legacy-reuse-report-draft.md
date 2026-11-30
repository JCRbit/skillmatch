# R-02 (borrador) — Informe final de reutilización legacy + ADRs + runbook

> **Estado:** BORRADOR para revisión (Javi). No cierra el registro sin validación humana.
> **Issue:** #88 · **Hito:** M4 · **Aceptación:** "Registro de reutilización cerrado"

## 1. Alcance
- Auditar artefactos legacy/referencias externas listados en `docs/REUSE_REGISTER.csv`.
- Actualizar estado con evidencia (o marcar DO_NOT_REUSE/REFERENCE_ONLY/UNKNOWN con justificación).
- Verificar ADRs relevantes y runbook operativo.

## 2. Registro de reutilización (estado propuesto)

| Componente | Fuente | Estado propuesto | Evidencia | Decisión |
|---|---|---|---|---|
| Legacy offer scraper | TinderJob_Fork | DO_NOT_REUSE / REFERENCE_ONLY | Auditoría legacy pendiente de evidencia ejecutable; riesgo legal/técnico. | No copiar antes de auditoría completa y aprobación PO. |
| Cleaning/normalization | TinderJob_Fork | REFERENCE_ONLY | Patrones útiles solo si se extraen reglas deterministas con tests. | Reimplementar, no copiar. |
| Streamlit dashboard | TinderJob_Fork | DO_NOT_REUSE | Stack UI distinto (React objetivo). | Solo referencia UX. |
| Offer ingestion patterns | datascry/openroles | REFERENCE_ONLY | Licencias/alcance de datos a verificar por fuente. | Adaptar patrón, no importar datos sin verificación. |
| Semantic matching/RAG | CoderSATTY/Jobs-Tinder | REFERENCE_ONLY | README no es evidencia productiva. | Reimplementar con evaluación propia. |
| Candidate job tracker | Gsync/jobsync | REFERENCE_ONLY | Patrones de workflow. | Reimplementar con controles de privacidad. |
| Job CRUD role flow | Boki136/Jobbing | REFERENCE_ONLY | Licencia a confirmar. | No copiar código hasta confirmar licencia. |
| Auto-apply automation | GabeGiro/EasyApplyJobsBot | DO_NOT_REUSE | Riesgo de ToS/credenciales/auto-submit. | Prohibido; Apply Copilot no auto-envía. |

> **Acción para cerrar:** validar cada fila con evidencia en `docs/legacy-audit/` y actualizar `docs/REUSE_REGISTER.csv` con estado final, owner y fecha.

## 3. ADRs relevantes
- `ADR-0001-repo-boundary.md` — límite legacy/nuevo: vigente.
- `ADR-0002-stack-inicial.md` — stack: revisar si hay desviaciones.
- `ADR-0003-source-of-truth-vectors.md` — Qdrant derivado: vigente.
- `ADR-0004-jobs-async.md` — async jobs: vigente según alcance.
- `ADR-0005-matching-explicabilidad.md` — explicabilidad/no score como decisión: vigente.
- `ADR-0006-agent-harness.md` — workflow agentes: vigente.

**Pendiente:** marcar ADRs actualizados con fecha/revisión en esta entrega cuando se confirme cierre.

## 4. Runbook
- `docs/OBSERVABILITY_RUNBOOK.md` — existe; revisar que cubra arranque, logs, health, migraciones, rollback, incidentes demo.
- `docs/LOCAL_DEVELOPMENT.md` — verificar quickstart y troubleshooting.
- `docs/DEPLOYMENT.md` — verificar rollback/URL accesible para M4/MG.

## 5. Criterio de cierre propuesto
- [ ] Todas las filas de `REUSE_REGISTER.csv` en estado final (no UNKNOWN sin plan).
- [ ] Evidencia enlazada por fila.
- [ ] ADRs revisados/actualizados con fecha.
- [ ] Runbook verificado en máquina limpia o CI equivalente.
- [ ] Revisión humana Javi.

_Nota: borrador factual basado en registro actual; no afirmar reutilización sin evidencia._
