"""Run the E-03 experiment and write its report and model card (FR-010, gap B).

Usage, from ``backend/``::

    uv run python scripts/run_ranker_experiment.py
    uv run python scripts/run_ranker_experiment.py --check

``--check`` regenerates both files in memory and compares them with what is committed, so CI fails
when the model card stops matching the code that produces it. That is the point of the script: a
card nobody regenerates is a card that lies.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from skillmatch.modules.evaluation.experiment import build_vectors, labelled_pairs
from skillmatch.modules.evaluation.ranker import (
    CARD_DISCLAIMER,
    dataset_fingerprint,
    render_model_card,
    result_to_dict,
    run_experiment,
)

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
DATA_ROOT = REPO_ROOT / "data"
REPORT_PATH = DATA_ROOT / "evaluation" / "e03-ranker-experiment.json"
CARD_PATH = REPO_ROOT / "docs" / "MODEL_CARD_RANKER.md"


def _render() -> tuple[str, str]:
    dataset = build_vectors(DATA_ROOT)
    result = run_experiment(dataset.vectors, dataset_version=dataset.gold_version)
    fingerprint = dataset_fingerprint(labelled_pairs(dataset))
    report = json.dumps(
        result_to_dict(result, fingerprint=fingerprint), ensure_ascii=False, indent=2
    )
    card = render_model_card(result, fingerprint=fingerprint)
    return report + "\n", card


def main(argv: list[str] | None = None) -> int:
    """Run the experiment, or check that its artefacts are up to date."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if the committed report or card differ from a fresh run",
    )
    args = parser.parse_args(argv)

    report, card = _render()
    if args.check:
        problems = []
        for path, expected in ((REPORT_PATH, report), (CARD_PATH, card)):
            if not path.exists():
                problems.append(f"{path.relative_to(REPO_ROOT)}: missing")
            elif path.read_text(encoding="utf-8") != expected:
                problems.append(f"{path.relative_to(REPO_ROOT)}: out of date")
        if problems:
            for problem in problems:
                sys.stderr.write(f"ERROR: {problem}\n")
            sys.stderr.write("Run: uv run python scripts/run_ranker_experiment.py\n")
            return 1
        sys.stdout.write("OK: the ranker report and model card match a fresh run\n")
        return 0

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report, encoding="utf-8")
    CARD_PATH.parent.mkdir(parents=True, exist_ok=True)
    CARD_PATH.write_text(card, encoding="utf-8")
    sys.stdout.write(f"wrote {REPORT_PATH.relative_to(REPO_ROOT)}\n")
    sys.stdout.write(f"wrote {CARD_PATH.relative_to(REPO_ROOT)}\n")
    sys.stdout.write(f"{CARD_DISCLAIMER}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
