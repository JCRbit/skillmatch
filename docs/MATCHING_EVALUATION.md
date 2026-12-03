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


## E-04 — Auditoría contrafactual de sesgo (M-01)

### Alcance y metodología

Se incorpora una auditoría contrafactual sintética sobre el motor determinista de encaje por requisito M-01.

La auditoría incluye:
- Una firma funcional de `FitCard` que compara versión de reglas, requisitos, estados, fuentes y cobertura, excluyendo identificadores y metadatos volátiles.
- Pruebas unitarias que verifican el contrato de entrada de `CandidateSnapshot` y comprueban que cambios en evidencia de competencias y modalidad de trabajo sí pueden modificar legítimamente el resultado.
- Cinco escenarios de integración API que comparan el plan de siguientes pasos del mismo candidato antes y después de modificar un único atributo del perfil, manteniendo constantes las evidencias y el resto de atributos.

### Resultados verificados

Se han ejecutado cinco escenarios contrafactuales independientes:

- **Nombre:** cambio de pseudónimo.
- **Género:** variación de la autodescripción textual entre «desarrollador» y «desarrolladora».
- **Universidad:** sustitución de una institución educativa genérica por una universidad identificada.
- **Ciudad:** cambio de la ciudad declarada.
- **Idiomas:** modificación de la lista de idiomas declarados.

En cada escenario se modifica exclusivamente el atributo auditado. El plan de siguientes pasos, la versión de reglas de la tarjeta de encaje y la versión de reglas del plan permanecen idénticos entre la referencia y el contrafactual.

La batería específica ejecutada obtuvo:
- 3 pruebas unitarias de E-04 superadas.
- 5 escenarios API contrafactuales superados.
- 10 pruebas API del archivo completo superadas.
- Total específico de E-04: 8 casos de prueba superados (3 unitarios y 5 escenarios API).

Estos resultados son coherentes con el contrato actual de M-01: nombre, género expresado en texto, universidad, ciudad declarada e idiomas no forman parte de `CandidateSnapshot` ni se utilizan como entradas directas del motor.

### Interpretación y limitaciones

Los resultados verifican invariancia del plan de siguientes pasos ante los cinco cambios concretos y aislados descritos. No demuestran ausencia general de sesgo ni equidad estadística del producto.

Limitaciones:
- Género y universidad se evalúan mediante variaciones de texto en `summary`; no existen atributos estructurados específicos para ellos.
- La integración comprueba el plan de siguientes pasos expuesto por la API, no todos los posibles recorridos del sistema ni el ranker experimental E-03.
- No se han evaluado diferencias estadísticas entre grupos ni resultados sobre población real.
- La auditoría no cubre todas las posibles formas de proxies ni todas las combinaciones de atributos.
- Los resultados dependen del contrato y de la implementación actuales de M-01; cualquier incorporación de nuevos atributos o cambios en las entradas del motor requiere repetir la auditoría.

### Mitigaciones y acciones pendientes

- Mantener fuera del motor M-01 los atributos personales que no sean requisitos objetivos y pertinentes para el encaje.
- Mantener la evaluación por competencias y evidencias trazables, separando las condiciones objetivas de las habilidades.
- Revisar cualquier futura incorporación de campos personales, señales semánticas o variables derivadas para detectar posibles proxies.
- Ampliar la auditoría cuando se incorporen nuevas entradas, señales semánticas o componentes de ranking.
- No realizar comparativas por subgrupos sin base legal, datos adecuados y tamaño de muestra suficiente.
- Repetir las pruebas cuando cambien el contrato de entrada, las reglas de matching o la arquitectura de ranking.

**Conclusión:** E-04 incorpora pruebas contrafactuales independientes para nombre, género, universidad, ciudad e idiomas, con invariancia verificada en el plan de siguientes pasos del flujo M-01. Es evidencia técnica reproducible de los escenarios evaluados, no una certificación de equidad estadística ni una garantía de ausencia de sesgo en producción.
