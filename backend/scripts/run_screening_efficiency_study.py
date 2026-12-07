"""Generate the reproducible E-06 screening-efficiency simulation report."""

import argparse
import hashlib
import json
import logging
from pathlib import Path
from typing import NotRequired, TypedDict, cast

from skillmatch.modules.evaluation.screening_efficiency import (
    SENSITIVITY_SCENARIOS,
    PairWorkload,
    aggregate_estimates,
    apply_sensitivity,
    estimate_pair,
)

logger = logging.getLogger(__name__)


class SkillRow(TypedDict):
    """Represent a candidate skill and its evidence references."""

    canonical_id: str
    evidence_refs: NotRequired[list[str]]


class CandidateRow(TypedDict):
    """Represent a candidate record from the synthetic dataset."""

    candidate_id: str
    visibility: str
    skills: list[SkillRow]
    project_ids: NotRequired[list[str]]


class VacancyRow(TypedDict):
    """Represent a vacancy and its required skills."""

    vacancy_id: str
    essential_skills: list[str]
    desirable_skills: list[str]


class ProjectRow(TypedDict):
    """Represent a synthetic candidate project."""

    project_id: str
    candidate_id: str


class ManifestRow(TypedDict):
    """Represent the synthetic dataset manifest."""

    version: str
    dataset: NotRequired[str]
    no_real_data: NotRequired[bool]


ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "data" / "synthetic" / "v2"
OUTPUT = ROOT / "data" / "evaluation" / "e06-screening-efficiency-study.json"
INPUT_FILES = (
    DATASET / "candidates.json",
    DATASET / "vacancies.json",
    DATASET / "projects.json",
    DATASET / "manifest.json",
)


def _read_json(path: Path) -> object:
    """Read a JSON file without trusting its contents."""
    return cast(object, json.loads(path.read_text(encoding="utf-8")))


def _read_json_array(path: Path) -> list[dict[str, object]]:
    """Read and validate a JSON array of objects."""
    value = _read_json(path)
    if not isinstance(value, list) or not all(
        isinstance(item, dict) for item in value
    ):
        raise ValueError(f"{path.name} must contain an array of objects")
    return cast(list[dict[str, object]], value)


def _read_json_object(path: Path) -> dict[str, object]:
    """Read and validate a JSON object."""
    value = _read_json(path)
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} must contain a JSON object")
    return cast(dict[str, object], value)


def _fingerprint() -> dict[str, str]:
    """Return SHA-256 fingerprints for the input files."""
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in INPUT_FILES
    }


def _validate_dataset(
    candidates: list[CandidateRow],
    vacancies: list[VacancyRow],
    projects: list[ProjectRow],
) -> None:
    """Validate identifiers, visibility, skills and project references."""
    project_index = {item["project_id"]: item for item in projects}
    if len(project_index) != len(projects):
        raise ValueError("Duplicate project_id found")

    candidate_ids = [item["candidate_id"] for item in candidates]
    vacancy_ids = [item["vacancy_id"] for item in vacancies]

    if len(set(candidate_ids)) != len(candidate_ids):
        raise ValueError("Duplicate candidate_id found")
    if len(set(vacancy_ids)) != len(vacancy_ids):
        raise ValueError("Duplicate vacancy_id found")

    for candidate in candidates:
        candidate_id = candidate["candidate_id"]
        if candidate.get("visibility") != "public":
            raise ValueError(f"{candidate_id} is not public")
        skills = candidate.get("skills", [])
        if not isinstance(skills, list) or not skills:
            raise ValueError(f"{candidate_id} has no declared skills")

        references = set(candidate.get("project_ids", []))
        references.update(
            project_id
            for skill in skills
            for project_id in skill.get("evidence_refs", [])
        )

        for project_id in references:
            project = project_index.get(project_id)
            if project is None:
                raise ValueError(
                    f"{candidate_id} references missing project {project_id}"
                )
            if project.get("candidate_id") != candidate_id:
                raise ValueError(
                    f"{candidate_id} references another candidate's "
                    f"project {project_id}"
                )

    for vacancy in vacancies:
        if not vacancy.get("essential_skills"):
            raise ValueError(
                f"{vacancy['vacancy_id']} has no essential requirements"
            )
        if "desirable_skills" not in vacancy:
            raise ValueError(
                f"{vacancy['vacancy_id']} has no desirable_skills field"
            )


def build_report() -> dict[str, object]:
    """Build the E-06 report from the versioned synthetic dataset."""
    candidates = cast(
        list[CandidateRow],
        _read_json_array(DATASET / "candidates.json"),
    )
    vacancies = cast(
        list[VacancyRow],
        _read_json_array(DATASET / "vacancies.json"),
    )
    projects = cast(
        list[ProjectRow],
        _read_json_array(DATASET / "projects.json"),
    )
    manifest = cast(
        ManifestRow,
        _read_json_object(DATASET / "manifest.json"),
    )

    candidate_rows = candidates
    vacancy_rows = vacancies
    project_rows = projects

    _validate_dataset(candidate_rows, vacancy_rows, project_rows)

    pair_rows: list[dict[str, object]] = []
    pair_estimates = []

    for candidate in candidate_rows:
        candidate_skills = {
            skill["canonical_id"]: skill
            for skill in candidate["skills"]
        }

        for vacancy in vacancy_rows:
            essential = set(vacancy["essential_skills"])
            desirable = set(vacancy["desirable_skills"])
            required = essential | desirable

            matching_skills = {
                skill_id: candidate_skills[skill_id]
                for skill_id in required
                if skill_id in candidate_skills
            }

            project_ids = sorted({
                project_id
                for skill in matching_skills.values()
                for project_id in skill.get("evidence_refs", [])
            })

            workload = PairWorkload(
                pair_id=(
                    f"{candidate['candidate_id']}:{vacancy['vacancy_id']}"
                ),
                essential_requirements=len(essential),
                desirable_requirements=len(desirable),
                unique_projects=len(project_ids),
            )
            estimate = estimate_pair(workload)
            pair_estimates.append(estimate)

            pair_rows.append({
                "pair_id": workload.pair_id,
                "candidate_id": candidate["candidate_id"],
                "vacancy_id": vacancy["vacancy_id"],
                "essential_requirements_total": len(essential),
                "essential_requirements_matched": len(
                    essential & set(matching_skills)
                ),
                "desirable_requirements_total": len(desirable),
                "desirable_requirements_matched": len(
                    desirable & set(matching_skills)
                ),
                "unique_project_ids": project_ids,
                "unique_project_count": len(project_ids),
                "objective_conditions_reviewed": workload.objective_conditions,
                "manual_seconds": estimate.manual_seconds,
                "assisted_seconds": estimate.assisted_seconds,
                "saved_seconds": (
                    estimate.manual_seconds - estimate.assisted_seconds
                ),
                "reduction_percent": estimate.reduction_percent,
            })

    baseline = aggregate_estimates(pair_estimates)

    sensitivity: dict[str, dict[str, object]] = {}
    for scenario in SENSITIVITY_SCENARIOS:
        result = apply_sensitivity(baseline, scenario)
        sensitivity[scenario.name] = {
            "manual_multiplier": scenario.manual_multiplier,
            "assisted_multiplier": scenario.assisted_multiplier,
            "manual_seconds": result.manual_seconds,
            "assisted_seconds": result.assisted_seconds,
            "saved_seconds": result.saved_seconds,
            "reduction_percent": result.reduction_percent,
        }

    return {
        "study": "E-06",
        "dataset": {
            "name": manifest.get("dataset", "skillmatch-synthetic"),
            "version": manifest["version"],
            "candidate_count": len(candidate_rows),
            "vacancy_count": len(vacancy_rows),
            "project_count": len(project_rows),
            "pair_count": len(pair_rows),
            "eligible_pair_count": len(pair_rows),
            "excluded_pair_count": 0,
            "no_real_data": manifest.get("no_real_data", True),
            "input_sha256": _fingerprint(),
        },
        "methodology": {
            "matching": (
                "Exact canonical_id intersection between candidate skills "
                "and vacancy essential/desirable requirements."
            ),
            "project_consultation": (
                "Unique evidence_refs from matching skills, counted once "
                "per candidate-vacancy pair."
            ),
            "objective_conditions_per_pair": 5,
            "aggregation": (
                "Sum manual and assisted durations first, then calculate "
                "the overall percentage reduction."
            ),
            "time_unit": "seconds",
            "times_are_assumptions": True,
        },
        "aggregate": {
            "pair_count": baseline.pair_count,
            "manual_seconds": baseline.manual_seconds,
            "assisted_seconds": baseline.assisted_seconds,
            "saved_seconds": baseline.saved_seconds,
            "reduction_percent": baseline.reduction_percent,
        },
        "sensitivity": sensitivity,
        "limitations": [
            "Durations are explicit modelling assumptions, not observed human times.",
            "The synthetic dataset does not establish real-world screening productivity.",
            (
                "Synthetic project references and skill declarations are not "
                "independently verified competence."
            ),
            "The consent-v1 dataset attribute is not proof of active production consent.",
            "Missing matches or evidence must not be interpreted as automatic rejection.",
            "The 60% reduction remains an unverified hypothesis.",
            "Sensitivity scenarios are assumption stress tests, not confidence intervals.",
        ],
        "pairs": pair_rows,
    }


def main() -> int:
    """Run the report generator or check the committed artifact."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check whether the committed report matches a fresh run.",
    )
    args = parser.parse_args()

    rendered = json.dumps(
        build_report(),
        ensure_ascii=False,
        indent=2,
        sort_keys=True,
    ) + "\n"

    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != rendered:
            logger.error("E-06 report is missing or out of date.")
            return 1
        logger.info("E-06 report is up to date.")
        return 0

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(rendered, encoding="utf-8")
    logger.info("Generated %s", OUTPUT.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    raise SystemExit(main())
