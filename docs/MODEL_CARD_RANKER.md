# Model card — ranker de demostración (E-03)

> **Demostración sobre datos sintéticos. No válido para uso real ni para decisiones de selección: el gold set es sintético y fue etiquetado por un script, no por personas.**

Generado automáticamente desde una ejecución del experimento; no editar a mano.

## Qué es

- Modelo: regresión logística sobre 6 características del fit card, entrenada por descenso de gradiente. `e03-logistic-v1`.
- Dataset: `gold-set-v0-draft` · huella de los pares etiquetados: `897174cdbf425f8c`.
- Semilla: `42` · `learning_rate`: `0.5` · `epochs`: `400`.

## Split

El split se hace **por consulta (candidato)**, no por par: ningún candidato aparece en entrenamiento y en test a la vez. Con 15 candidatos sintéticos, un split por par inflaría las métricas sin que nadie pudiera notarlo.

- Consultas de entrenamiento: 11
- Consultas de test: 4 (`can-007, can-008, can-009, can-014`)

## Resultados en test

| Sistema | Consultas | Pares | Recall@5 | NDCG@10 | MRR |
|---|---|---|---|---|---|
| `baseline_random` (azar) | 4 | 32 | 0.500 | 0.468 | 0.286 |
| `baseline_rules` | 4 | 32 | 0.750 | 0.955 | 1.000 |
| `trained_logistic` | 4 | 32 | 0.750 | 0.957 | 1.000 |

El azar está en la tabla a propósito: sin esa fila, un Recall@5 de 0.750 se leería como bueno cuando solo es mejor que no tener señal.

Diferencia del ranker entrenado frente al baseline: NDCG@10 +0.002, MRR +0.000, Recall@5 +0.000. Con cuatro consultas de test, ninguna de esas diferencias es una conclusión.

## Pesos aprendidos

| Característica | Peso |
|---|---|
| `essential_coverage` | +3.9133 |
| `desirable_coverage` | +0.7864 |
| `seniority_match` | -0.7037 |
| `location_match` | -0.2019 |
| `work_mode_match` | -0.1053 |
| `contract_match` | +0.0035 |
| `bias` | -2.4722 |

## Limitaciones

- Synthetic gold set, labelled by a script: this is a demonstration, not evidence of production quality.
- The split is by query (candidate), so no candidate is seen in training and scored in test.
- Both systems rank the same evidence: the difference is the weighting, learned in one case and hand-set in the other.
- The score is a ranking signal, not a probability of being hired and not a calibrated metric.
- Reproduce with the same dataset version, seed, learning rate and epochs.
- Con 15 candidatos y 60 pares, las métricas tienen un intervalo de confianza enorme: unas décimas de diferencia entre sistemas no son una conclusión.
- No se ha hecho calibración, ni análisis de errores por categoría, ni validación externa.
- No hay datos reales, ni se ha usado ningún dato personal: todo es sintético.

## Reproducir

```
uv run python scripts/run_ranker_experiment.py
uv run python scripts/run_ranker_experiment.py --check
```
