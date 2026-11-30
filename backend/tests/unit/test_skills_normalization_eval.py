"""S-02: normalization evaluation against a versioned test list.

Acceptance criterion: >=95% accuracy on the test list.
"""

from __future__ import annotations

import csv
from importlib import resources

from skillmatch.modules.skills.normalizer import build_alias_index, resolve_alias
from skillmatch.modules.skills.taxonomy import load_taxonomy

MIN_ACCURACY = 0.95


def _load_eval_rows() -> list[dict[str, str]]:
    resource = resources.files("skillmatch.modules.skills").joinpath(
        "data", "normalization_eval_v1.csv"
    )
    with resource.open("r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def test_normalization_accuracy_meets_s02_threshold() -> None:
    alias_index = build_alias_index(load_taxonomy())
    rows = _load_eval_rows()
    assert rows, "Normalization eval list must not be empty"

    failures: list[str] = []
    for row in rows:
        input_term = row["input_term"]
        expected = row["expected_canonical_id"]
        got = resolve_alias(input_term, alias_index) or ""
        if got != expected:
            failures.append(
                f"input={input_term!r} expected={expected!r} got={got!r} "
                f"case_type={row.get('case_type', '')}"
            )

    accuracy = (len(rows) - len(failures)) / len(rows)
    assert accuracy >= MIN_ACCURACY, (
        f"Normalization accuracy {accuracy:.1%} below {MIN_ACCURACY:.0%}. "
        f"Failures ({len(failures)}/{len(rows)}):\n" + "\n".join(failures)
    )


def test_normalization_unknown_terms_do_not_map_to_wrong_canonical() -> None:
    alias_index = build_alias_index(load_taxonomy())
    rows = _load_eval_rows()
    unknown_rows = [r for r in rows if r["expected_canonical_id"] == ""]
    assert unknown_rows, "Eval list must include unknown/unresolved cases"

    for row in unknown_rows:
        got = resolve_alias(row["input_term"], alias_index)
        assert got is None, f"Unknown term {row['input_term']!r} must resolve to None, got {got!r}"


def test_false_friend_terms_map_to_expected_canonical() -> None:
    """False-friend lookalikes must resolve to their own canonical ID.

    These assertions are independent from the overall accuracy threshold so
    critical distinctions (e.g. Java vs JavaScript) cannot slip under 95%.
    """
    alias_index = build_alias_index(load_taxonomy())
    rows = _load_eval_rows()
    false_friend_rows = [r for r in rows if r.get("case_type") == "false_friend"]
    assert false_friend_rows, "Eval list must include explicitly tagged false_friend cases"

    failures: list[str] = []
    for row in false_friend_rows:
        input_term = row["input_term"]
        expected = row["expected_canonical_id"]
        got = resolve_alias(input_term, alias_index) or ""
        if got != expected:
            failures.append(
                f"input={input_term!r} expected={expected!r} got={got!r} "
                f"case_type={row.get('case_type', '')}"
            )

    assert not failures, "False-friend mappings failed:\n" + "\n".join(failures)
