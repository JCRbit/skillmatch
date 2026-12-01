# Gold Set Annotation Guide (E-02, draft v0)

## Purpose
Evaluate matching quality with reproducible, human-reviewable relevance judgments.

## Unit of annotation
One case = one query (candidate or vacancy) + ranked/assessed candidate-vacancy pair relevance.

## Relevance scale (graded)
- **3 - Strong match**: covers essential skills/requirements; evidence clear.
- **2 - Good match**: most essentials covered; minor gaps or weaker evidence.
- **1 - Partial/weak match**: some overlap, significant gaps or uncertain evidence.
- **0 - Not relevant**: essential mismatch, no meaningful overlap, or false friend/confusion.

## Rules
- Use only synthetic data.
- Judge by skills/evidence/requirements, not name, gender, university, or proxies.
- Record rationale briefly.
- If uncertain, mark `uncertain=true` and keep relevance conservative.
- Version the dataset and guide together.

## Required fields per case
`case_id`, `query_id`, `query_type`, `relevant` (item_id -> 0..3), `rationale`, `annotator`, `dataset_version`.

## Metrics
Harness reports Recall@5, NDCG@10, MRR for each system (rules baseline vs rules+semantic).

## Reproducibility
- Dataset version: gold-set-v0-draft (60 synthetic cases).
- Seed: 42 for deterministic comparison report generation.
- Report artifact: data/evaluation/e02-evaluation-report.json.
- Command: uv run python -c "from pathlib import Path; from skillmatch.modules.evaluation.harness import load_gold_set,load_gold_set_metadata,compare_rules_vs_rules_semantic,write_report; p=Path('../data/evaluation/gold_set_v0.json'); cases=load_gold_set(p); meta=load_gold_set_metadata(p); r=compare_rules_vs_rules_semantic(cases,dataset_version=str(meta.get('version','unknown')),seed=42); write_report(r,Path('../data/evaluation/e02-evaluation-report.json')); print(r)"
- Limitations: synthetic labels/simulated rankings; not calibrated production quality evidence.
