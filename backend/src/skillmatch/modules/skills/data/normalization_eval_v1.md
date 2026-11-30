# Normalization evaluation v1 (S-02)

## Purpose
Versioned test list for S-02 acceptance criterion: ">=95% de aciertos sobre lista de prueba".

## Format
`normalization_eval_v1.csv`

Columns:
- `input_term`: raw term as a user might enter it.
- `expected_canonical_id`: canonical skill ID from `skills_v1.csv`, or empty when the term must remain unresolved.
- `case_type`: category of case (alias, case, whitespace, false_friend, unknown, etc.).

## Contract
- **Hit**: `resolve_alias(input_term)` returns the expected canonical ID.
- **Unknown/unresolved**: expected is empty and resolver must return `None`. It must **not** guess an incorrect canonical skill.
- **False friends**: lookalike skills must resolve to their own canonical ID (e.g., Java != JavaScript). These rows are explicitly tagged as `case_type=false_friend` in the CSV and asserted individually in tests, independently of the overall accuracy threshold.

## Scope
Included: conservative normalization already implemented (`casefold` + whitespace collapse) and exact alias resolution against the S-01 taxonomy.

Not included in S-02: fuzzy matching, typo correction, semantic/embedding/LLM mapping, automatic taxonomy expansion. Those are follow-up work if needed.

## Reproducibility
Run:

```bash
cd backend
uv run pytest tests/unit/test_skills_normalization_eval.py -q
```

The tests fail if accuracy is below 95%, if any unknown term maps to a canonical skill, or if any explicitly tagged `false_friend` case resolves incorrectly.
