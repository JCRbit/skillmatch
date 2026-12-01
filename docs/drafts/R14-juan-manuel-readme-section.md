# R-14 (draft) - README section: Juan Manuel
Status: draft for review. Do not merge into README until dependencies/evidence are validated.

## Datos sintéticos, evidencias, embeddings, RAG y evaluación del matching

### 1) Datos sintéticos (reproducibles, sin datos reales)
- **v1 (mergeado, #33/S-04):** `data/synthetic/v1/` — 3 empresas, 8 vacantes, 15 candidatos, 16 proyectos. `manifest.json`, `quality_report.json`, checksums, README. Alineado a `skills_v1`.
- **v2 (mergeado, #54/S-08, PR #132):** `data/synthetic/v2/` — 30 candidatos, 14 vacantes, 32 proyectos, 3 docs empresa RAG. Casos difíciles: alias (`JS/Postgres/Node`), falso amigo (`Java`/`JavaScript`), evidencia vacía (`prj-032`).
- **Validación:** `backend/tests/unit/test_synthetic_dataset_v1.py`, `backend/tests/unit/test_synthetic_dataset_v2.py`.
- **Límites:** dataset sintético; no representa distribución real; no claims estadísticos de producción; sin datos personales reales.

### 2) Evidencias
- Skills declaradas/observadas vinculadas a proyectos/fuentes (S-06 #129). Revisión confirmar/corregir/retirar con audit trail (S-07 #130).
- **Límite:** extracción/propuesta asistida; requiere revisión humana.

### 3) Embeddings y señal semántica
- **E-01 (mergeado, PR #148, Refs #52):** adaptador configurable + índice embebido. Benchmark: `docs/benchmarks/E-01-embedding-benchmark.md` / `.json` (corpus 1000, 100 queries, top-k 10, `hashing-ngrams-v1`, 256 dims; p95 embedding 0.7287 ms, p95 retrieval 42.0438 ms; embedding/retrieval separados; hardware/Python documentados).
- **M-03 (PR #159, CI verde, Refs #68):** señal semántica auxiliar normalizada/explicada; esencial no cubierto no se compensa (`blocked_by_essential`, `effective_score=0.0`).
- **Límite:** señal auxiliar, no decisión laboral automática ni probabilidad de contratación.

### 4) RAG sobre ofertas/empresa
- **A-01 (prep mergeado, PR #148, Refs #70):** guardas ACL por tenant, citas, “no lo sé” sin chunks autorizados, rechazo cross-tenant. Tests unitarios en `backend/tests/unit/rag/test_rag_service.py`.
- **Datos:** `data/synthetic/v2/company_docs/` (3 docs sintéticos).
- **Límite:** prep/skeleton; falta flujo E2E completo de recuperación/generación. No declarar AC completo hasta evidencia E2E.

### 5) Evaluación del matching
- **M-01 (PR #159, CI verde, Refs #47):** fit card determinista por requisito; estados/fuente/fecha/`rule_version`; condiciones objetivas separadas; sin rechazo automático; ausencia evidencia = `pending`.
- **E-02 (PR #159, CI verde, Refs #78):** gold set >=60 (`data/evaluation/gold_set_v0.json`), guía (`annotation_guide.md`), harness Recall@5/NDCG@10/MRR reglas vs reglas+semántica, seed=42, reporte `data/evaluation/e02-evaluation-report.json`.
- **Límite:** dataset sintético/pequeño; no calibrado como probabilidad de contratación; indicador de compatibilidad.

## Reproducción rápida
```bash
cd backend
uv run pytest tests/unit/test_synthetic_dataset_v1.py tests/unit/test_synthetic_dataset_v2.py -q
uv run pytest tests/unit/embeddings -q
uv run pytest tests/unit/rag/test_rag_service.py -q
uv run pytest tests/unit/test_matching_fit_card.py tests/unit/matching tests/unit/evaluation -q
```
