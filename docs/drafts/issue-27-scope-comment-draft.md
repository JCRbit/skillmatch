# Draft — Issue #27 comment (S-02 scope)

Hi team — following up on S-02 scope (S-01 merged in PR #123).

## Verified in S-01
- `backend/src/skillmatch/modules/skills/taxonomy.py`: loads/validates `skills_v1.csv` (80 skills, required columns, unique IDs, aliases).
- `backend/src/skillmatch/modules/skills/normalizer.py`: `normalize_alias()` (casefold + whitespace collapse), `build_alias_index()`, `resolve_alias()`, collision detection.
- `backend/tests/unit/test_skills_taxonomy.py`: structure/uniqueness/alias/ESCO cases.

## Gap vs S-02 acceptance
S-02 acceptance asks for **"≥95% de aciertos sobre lista de prueba"**. Missing today:
- versioned test list (raw term → expected canonical / unresolved),
- reproducible accuracy test/report,
- explicit unresolved-term contract.

## Proposed scope (Option B, recommended)
1. Add a small versioned evaluation set (exact aliases, case/space variants, false friends, unknown terms).
2. Add a test that computes accuracy and asserts >=95%.
3. Define unresolved contract: `{raw_term, canonical_id|null, confidence, reason}`; never map unknowns to wrong canonical.
4. Keep fuzzy matching out of this issue (separate issue if needed).

If the team prefers Option A (close #27 as covered by S-01), I can document that decision and close with evidence. Otherwise I can implement Option B once scope is confirmed.

cc @Isabela-Tellez @garciaguadalupevanessa-bit @JCRbit
