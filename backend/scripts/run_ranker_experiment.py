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
import hashlib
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


def pathlib_newline() -> str:
    """Return the newline ``Path.write_text`` would use here, for the check's context line."""
    return "\r\n" if sys.platform == "win32" else "\n"


def _fingerprint(path: Path) -> str:
    """Return a short digest of a file, so two logs can be compared without copying the file."""
    if not path.exists():
        return "missing"
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _first_difference(actual: str, expected: str) -> str:
    """Describe where two texts stop matching, so CI says what is wrong and not just that it is.

    A bare "out of date" cost four pushes on the branch that introduced this script: the local run
    and the runner disagreed and the message pointed at neither.
    """
    for index, (left, right) in enumerate(zip(actual, expected, strict=False)):
        if left != right:
            start = max(0, index - 60)
            return (
                f"at character {index}\n"
                f"    on disk: {actual[start : index + 60]!r}\n"
                f"    expected: {expected[start : index + 60]!r}"
            )
    return f"length differs: on disk {len(actual)}, expected {len(expected)}"


def _read_lf(path: Path) -> str:
    """Read a text file with its newlines normalised to LF.

    The comparison must survive the checkout: a developer with ``core.autocrlf=true`` gets CRLF in
    the working tree and LF in the repository, and both must be accepted as "up to date".
    """
    return path.read_bytes().replace(b"\r\n", b"\n").decode("utf-8")


def _write_matching_checkout(path: Path, text: str) -> None:
    """Write text with the newlines the checkout of this file already uses.

    Two things are true at once and they pull in opposite directions: the artefacts are committed
    with LF, and a developer with ``core.autocrlf=true`` gets them as CRLF in the working tree.
    Writing always-LF made CI happy and left every Windows developer with two modified files after
    a run, which is the noise this function exists to avoid. So the newline style of the existing
    file wins, and a file that does not exist yet is written with LF.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    normalised = text.replace("\r\n", "\n")
    newline = "\r\n" if path.exists() and b"\r\n" in path.read_bytes() else "\n"
    path.write_bytes(normalised.replace("\n", newline).encode("utf-8"))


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
        sys.stdout.write(
            f"context: python {sys.version.split()[0]} on {sys.platform}, "
            f"newline {pathlib_newline()!r}, "
            f"{REPORT_PATH.relative_to(REPO_ROOT)} {_fingerprint(REPORT_PATH)}\n"
        )
        problems = []
        for path, expected in ((REPORT_PATH, report), (CARD_PATH, card)):
            if not path.exists():
                problems.append(f"{path.relative_to(REPO_ROOT)}: missing")
            elif _read_lf(path) != expected:
                problems.append(
                    f"{path.relative_to(REPO_ROOT)}: out of date\n"
                    f"  first difference: {_first_difference(_read_lf(path), expected)}"
                )
        if problems:
            for problem in problems:
                sys.stderr.write(f"ERROR: {problem}\n")
            sys.stderr.write("Run: uv run python scripts/run_ranker_experiment.py\n")
            return 1
        sys.stdout.write("OK: the ranker report and model card match a fresh run\n")
        return 0

    _write_matching_checkout(REPORT_PATH, report)
    _write_matching_checkout(CARD_PATH, card)
    sys.stdout.write(f"wrote {REPORT_PATH.relative_to(REPO_ROOT)}\n")
    sys.stdout.write(f"wrote {CARD_PATH.relative_to(REPO_ROOT)}\n")
    sys.stdout.write(f"{CARD_DISCLAIMER}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
