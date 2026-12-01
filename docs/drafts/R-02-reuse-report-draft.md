# R-02 - Informe final de reutilización legacy (borrador basado en evidencia)

> **Estado:** borrador para revisión (Javi/PO). No es cierre definitivo de R-02.  
> **Regla:** evidencia desde `docs/legacy-audit/*`, `docs/REUSE_REGISTER.csv`, ADRs; sin copiar código legacy al repo nuevo.

## 1. Resumen ejecutivo
- **Legacy auditado:** `TinderJob_Fork` (auditoría read-only, fase 0). Evidencia: `docs/legacy-audit/README.md`, `01..09`, `REUSE_REGISTER.csv`.
- **Decisión general:** **no copiar módulos completos**. Reutilizar solo como **referencia/adaptación controlada** cuando haya evidencia, licencia/rights claros y tests.
- **Resultado práctico:** SkillMatch se reconstruye como producto nuevo (FastAPI+Postgres+React) con trazabilidad; legacy se usa para aprendizaje, no como base de runtime.

## 2. Matriz de reutilización (consolidada)

| Componente legacy | Evidencia | Decisión | Justificación | Destino SkillMatch | Riesgos / controles |
|---|---|---|---|---|---|
| `src/scraper/extract_tecnoempleo.py` | `07-reuse-register.md` R01 | **ADAPTAR / REFERENCIA** | Extracción útil como referencia técnica; acoplada a HTML y riesgos legales/fuente | No copiar; si se retoma, pipeline propio con permisos, validación y tests | Verificar términos del portal/licencia; no scraping no autorizado |
| `src/data_processing/clean_tecnoempleo_data.py` | R02 | **ADAPTAR** | Lógica de limpieza/normalización potencialmente útil | Reimplementar/adaptar idea en pipeline propio con Pydantic/SQLAlchemy/tests | Fijar esquema, tests antes/después, datos sintéticos |
| Notebooks análisis 01-05/resto | R03-R06 | **REFERENCIA / PENDIENTE** | Útiles para entender datos/sesgos, no producto | Solo referencia para diseño de evaluación/gobernanza | No ejecutar sin control; no importar como código de producto |
| `app/streamlit_app.py` | R07 | **REESCRIBIR / REFERENCIA UI** | No encaja con arquitectura target React+FastAPI | Referencia UX; reconstruir en frontend/API actual | No copiar; evitar deuda UI acoplada |
| `src/analytics/statistical_analysis.py` | R08 | **DESCARTAR / REESCRIBIR** | Vacío, sin valor | Ninguno | N/A |
| `data/raw/tecnoempleo_jobs.csv` | R09 | **DESCARTAR / REFERENCIA formato** | Datos scraping sin autorización/licencia verificada | No importar; usar datasets sintéticos | Riesgo legal/PII/licencia |
| README/docs legacy | R10 | **REFERENCIA** | Contexto histórico | Solo referencia | No copiar claims como hechos del producto nuevo |
| `requirements.txt` legacy | R11 | **ADAPTAR** | Sin lockfile/validación completa | Nuevo stack con lockfiles y CI | Revisar licencias/CVEs antes de adoptar deps |

## 3. Decisiones de no reutilización (Do-Not-Reuse)
De `docs/REUSE_REGISTER.csv`:
- **Auto-apply automation (GabeGiro/EasyApplyJobsBot)**: **DO_NOT_REUSE**. Riesgo de ToS/seguridad/credenciales; Apply Copilot no debe auto-submit ni almacenar credenciales.
- **Patrones externos** (datascry/openroles, CoderSATTY/Jobs-Tinder, Gsync/jobsync, Boki136/Jobbing): **REFERENCE_ONLY** hasta verificar código, licencias, tests y encaje. No copiar implementación sin evidencia.

## 4. Lo que sí se reutilizó como conocimiento (no copy-paste)
- Señales de **normalización/limpieza** de skills/modalidad/salario (referencia R02).
- Lecciones de **sesgo/datos faltantes** para gobernanza/evaluación.
- Validación de que el legacy **no cubre** el MVP objetivo (matching explicable, consentimiento, RAG guardado, RBAC, CI, trazabilidad).

## 5. Impacto en SkillMatch (nuevo repo)
- **Arquitectura nueva**: FastAPI modular + PostgreSQL fuente de verdad + React TS; CI, migraciones, tests, docs.
- **Datos**: solo sintéticos para demo/tests.
- **Seguridad/privacidad**: sin secretos/PII en git; controles RBAC, consentimiento, audit/lifecycle.
- **Trazabilidad**: ADRs, decision log, issues/PRs, evidence comments.

## 6. Unknowns / pendientes para cerrar R-02
- [ ] Confirmar con PO/Javi el estado final de cada ítem “ADAPTAR/REFERENCIA/PENDIENTE” para el cierre formal.
- [ ] Verificar licencias/derechos de fuentes legacy externas antes de cualquier adaptación real.
- [ ] Adjuntar enlaces a ADRs/runbooks actualizados si cambió la decisión desde auditoría.
- [ ] Revisión Javi (owner SM/técnico) y aceptación PO.

## 7. Evidencia
- `docs/legacy-audit/README.md`
- `docs/legacy-audit/07-reuse-register.md`
- `docs/legacy-audit/09-rebuild-plan-and-backlog.md`
- `docs/REUSE_REGISTER.csv`
- `docs/DECISION_LOG.md`, `docs/decisions/`
