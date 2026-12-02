# E-01 Embedding Benchmark (MVP)

## Scope
Benchmark for issue #52 / E-01: lightweight configurable embedding adapter + embedded vector index.

- Embedding and retrieval measured **separately**.
- Corpus: synthetic, no real PII.
- Index: in-memory embedded index (cosine similarity).

## Reproduce

```bash
cd backend
uv run python -m skillmatch.modules.embeddings.benchmark --corpus-size 1000 --queries 100 --top-k 10 --output ../docs/benchmarks/e01-embedding-benchmark.json
```

## Result (local run)

Source: `docs/benchmarks/e01-embedding-benchmark.json`

| Metric | Value |
|---|---:|
| Model | `hashing-ngrams-v1` |
| Dimensions | 256 |
| Corpus size | 1000 |
| Queries | 100 |
| Top-k | 10 |
| Embedding p50 | 0.3773 ms |
| Embedding p95 | 0.7287 ms |
| Retrieval p50 | 30.5844 ms |
| Retrieval p95 | 42.0438 ms |

## Hardware / runtime

- Platform: Windows-11-10.0.26300-SP0
- Processor: Intel64 Family 6 Model 140 Stepping 1, GenuineIntel
- Machine: AMD64
- Python: 3.12.8

## Acceptance check

- [x] p95 < 300 ms on documented corpus/hardware
- [x] Embedding and retrieval measured separately
- [x] No real data / no PII
