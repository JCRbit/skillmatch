# Matching: baseline, evaluación y criterio de promoción

## Fase A — baseline sin entrenamiento pretendido

1. Definir un esquema de skills (normalizadas y sinónimos) y evidencia de proyectos.
2. Generar embeddings de perfil/oferta con modelo versionado y evaluar corpus español/inglés representativo.
3. Obtener candidatos top-k por Qdrant y aplicar filtros estructurados explícitos.
4. Calcular un score explicable con componentes visibles (skill match, evidencia, preferencias explícitas, requisitos esenciales). Ponderaciones son hipótesis documentadas, no verdades del modelo.
5. Devolver factores/evidencias usando datos calculados, no que un LLM fabrique motivos.

## Qué significa score

Normalizar un score a 0–100 no lo convierte en probabilidad. La UI debe describirlo como `indicador de compatibilidad` y mostrar los factores. Si se desea interpretar como probabilidad, necesita datos, calibración, intervalos, validación externa y revisión de riesgos.

## Fase B — ranking aprendido (solo si viable)

- Confirmar datos etiquetados apropiados, permisos, representatividad y definición de relevancia.
- Establecer split sin fuga por candidato/empresa/tiempo. Evitar usar el mismo candidato/empresa en train y test de forma que infle métricas.
- Comparar contra baseline simple; registrar hiperparámetros, semilla, dataset versionado y artefactos.
- Evaluar NDCG@k, MRR, Recall@k, cobertura, ranking por categorías, calibración si aplica y análisis de errores.
- Si el dataset válido no existe, mantener baseline; no fabricar etiquetas para presumir un modelo “entrenado”.

## Latencia

Prueba determinista con versiones de software/modelo, tamaño de corpus, dimensiones, hardware, concurrencia, filtros, top-k y warm/cold cache. Reportar p50/p95/p99 y throughput.

- Target acordado: vector retrieval p95 <300 ms bajo la configuración documentada.
- Reportar por separado embedding, DB/vector retrieval, reranking y generación LLM. LLM externo puede tardar más; no ocultarlo en la cifra de retrieval.
- No hacer un claim de producción con solo una llamada manual o una muestra pequeña.

## Conjunto de evaluación

Usar ofertas y perfiles sintéticos al principio; incluir casos claros, difíciles, multilingües, falsos amigos, descripciones vacías, CV con datos faltantes, perfiles equivalentes con nombres diferentes, y pruebas de atributos/proxies indebidos. Versionar guía de anotación, etiquetas y conjunto de test.


## Estado actual implementado (MVP baseline, local/PR)

- **M-01 (fit card por requisito, Refs #47)**: motor determinista en ackend/src/skillmatch/modules/matching/ que genera estados por requisito (covered/partial/pending/not_covered), fuente, fecha observada y 
ule_version. Las condiciones objetivas (seniority, modalidad, contrato, ubicaci?n, salario) se reportan separadas de skills. **Regla**: ausencia de evidencia = pending; sin rechazo autom?tico.
- **M-03 (se?al sem?ntica auxiliar, Refs #68)**: semantic_signal.py normaliza similitud coseno y la explica; usa adaptador de embeddings. **AC**: un requisito esencial no cubierto bloquea la compensaci?n sem?ntica (effective_score=0.0).
- **E-02 (gold set + harness, Refs #78)**: data/evaluation/gold_set_v0.json (>=60 casos sint?ticos, seed/versionados), gu?a de anotaci?n, harness con Recall@5/NDCG@10/MRR comparando 
ules vs 
ules+semantic, reporte reproducible en data/evaluation/e02-evaluation-report.json.

- **E-03 (ranker aprendido de demostraci?n, Refs #85)**: `backend/src/skillmatch/modules/evaluation/ranker.py` entrena una regresi?n log?stica en Python puro sobre las 6 caracter?sticas del fit card, con **split por consulta (candidato)** para que ning?n candidato est? en train y en test, y compara tres sistemas sobre las mismas consultas de test: azar, baseline de reglas y ranker entrenado. Artefactos: `data/evaluation/e03-ranker-experiment.json` y `docs/MODEL_CARD_RANKER.md`, regenerables con `uv run python scripts/run_ranker_experiment.py` y verificables en CI con `--check`.

**L?mites**: baseline sint?tico/determinista; no es probabilidad calibrada ni evidencia de producci?n. El ranker de E-03 es una **demostraci?n** sobre un gold set sint?tico etiquetado por un script: no cierra la Brecha B (datos etiquetados por personas) ni autoriza a llamarlo "modelo entrenado en producci?n". Requiere revisi?n humana, integraci?n API/UI y validaci?n con datos/criterios aprobados antes de cerrar issues.
