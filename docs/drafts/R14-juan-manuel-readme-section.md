# R-14 (borrador) — Sección README: Juan Manuel

> **Estado:** BORRADOR. No integrar en README final hasta cerrar dependencias #70 (A-01) y #78 (E-02).
> **Issue:** #100 · **Hito:** MG · **Autor previsto:** Juan Manuel
> **Dependencias:** #54 S-08 (mergeado, PR #132), #70 A-01 (PR #148, review), #47 M-01 / #68 M-03 / #78 E-02 (implementados en PR draft #159, Refs; pendientes de review/merge)
> **Nota:** PR #128 (README v1) ya está mergeada en `main`; esta sección debe integrarse cuando las dependencias estén listas.

## Sección propuesta para README

### Datos sintéticos, evidencias, embeddings, RAG y evaluación del matching

#### 1) Datos sintéticos (reproducibles, sin datos reales)

- **v1 (mergeado, #33/S-04):** `data/synthetic/v1/` — 3 empresas, 8 vacantes, 15 candidatos, 16 proyectos. Incluye `manifest.json`, `quality_report.json` (DAMA), checksums y README. Alineado a taxonomía `skills_v1`.
- **v2 (mergeado, #54/S-08, PR #132):** `data/synthetic/v2/` — extiende v1 a 30 candidatos, 14 vacantes, 32 proyectos, 3 documentos de empresa para RAG. Casos difíciles: alias (`JS/Postgres/Node`), falso amigo (`Java` vs `JavaScript`), evidencia vacía (`prj-032` sin stack/URL técnica).
- **Límites del dataset sintético:** no representa distribución real de candidatos/empresas; no usar para claims estadísticos de rendimiento en producción; sirve para desarrollo, tests y demos. No contiene datos personales reales (emails `example.com`, repos/URLs sintéticas).
- **Validación:** `backend/tests/unit/test_synthetic_dataset_v1.py`, `backend/tests/unit/test_synthetic_dataset_v2.py` (en `main`).

#### 2) Evidencias

- El modelo de evidencia vincula skills declaradas/observadas con proyectos/fuentes. Los candidatos pueden registrar proyectos manuales y el sistema propone evidencias desde texto hacia la taxonomía (S-06, PR #129).
- La API de revisión permite confirmar/corregir/retirar evidencias con audit trail (S-07, PR #130). Los cambios de estado quedan registrados para trazabilidad.
- **Límite:** la extracción/propuesta de evidencias es asistida y requiere revisión humana; no se considera verdad automática.

#### 3) Embeddings y señal semántica

- **Estado:** E-01 en PR #148 (Refs #52); M-03 bloqueado por #47 M-01.
- **Criterio esperado:** adaptador de embeddings configurable, índice vectorial embebido, señal semántica auxiliar normalizada y explicada. No usar score de embedding como decisión laboral automática.
- **Prep local existente:** E-01/A-01 en PR #148; M-03 en rama local (`feat/M-03-semantic-signal-prep`) pendiente de M-01.

#### 4) RAG sobre ofertas/empresa

- **Estado:** TBD / bloqueado por #70 (A-01).
- **Criterio esperado:** RAG con ACL antes de recuperar, citas de fuente, respuesta "no lo sé" fuera de corpus, sin fuga entre tenants.
- **Datos preparados:** `data/synthetic/v2/company_docs/` contiene 3 documentos sintéticos de empresa para experimentos de ingesta RAG.
- **Prep local existente:** scaffold A-01 en rama local (no mergeado).

#### 5) Evaluación del matching (gold set y métricas)

- **Estado:** TBD / bloqueado por #78 (E-02), depende también de #47 (M-01).
- **Criterio esperado:** gold set >=60 pares anotados con guía; harness reproducible con semilla y versión de dataset; métricas Recall@k / NDCG / MRR; comparación reglas vs. reglas+semántica.
- **Límites:** hasta tener calibración, el porcentaje de afinidad se trata como `indicador de compatibilidad`, no como probabilidad de contratación.
- **Prep local existente:** scaffold E-02 en rama local (no mergeado).

## Checklist antes de cerrar #100

- [ ] Actualizar estado de #70/#78 con enlaces a PRs/artefactos mergeados.
- [ ] Enlazar métricas reproducibles (comando, semilla, versión dataset).
- [ ] Incluir límites del dataset sintético y de la evaluación.
- [ ] Revisión humana de Vanessa.
- [ ] Integrar sección en README final (README v1 ya mergeado por #128; coordinar edición final).
