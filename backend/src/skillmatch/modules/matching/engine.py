"""M-01 fit card engine.

Deterministic, explainable requirement-level matching. No automatic rejection:
missing evidence is PENDING. Objective conditions are reported separately.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from skillmatch.modules.matching.types import (
    RULE_VERSION,
    EvidenceSource,
    FitCard,
    FitState,
    ObjectiveConditionResult,
    RequirementEvidence,
    RequirementKind,
    RequirementResult,
)


class CandidateSkillLike(Protocol):
    """Minimal candidate skill shape used by the engine."""

    name: str
    name_key: str
    level: str

    @property
    def updated_at(self) -> datetime | None:
        """Return the last update timestamp."""
        ...


class CandidateEvidenceLike(Protocol):
    """Minimal candidate evidence shape used by the engine."""

    canonical_id: str
    skill_label: str
    status: str

    @property
    def updated_at(self) -> datetime | None:
        """Return the last update timestamp."""
        ...

    @property
    def created_at(self) -> datetime | None:
        """Return the creation timestamp."""
        ...


class VacancyLike(Protocol):
    """Minimal read-only vacancy shape used by the engine."""

    @property
    def id(self) -> int:
        """Return the vacancy identifier."""
        ...

    @property
    def seniority(self) -> str:
        """Return the vacancy seniority."""
        ...

    @property
    def location(self) -> str | None:
        """Return the vacancy location, if specified."""
        ...

    @property
    def work_mode(self) -> str:
        """Return the vacancy work mode."""
        ...

    @property
    def contract_type(self) -> str:
        """Return the vacancy contract type."""
        ...

    @property
    def salary_min(self) -> int | None:
        """Return the minimum salary, if specified."""
        ...

    @property
    def salary_max(self) -> int | None:
        """Return the maximum salary, if specified."""
        ...

    @property
    def essential_skills(self) -> list[str]:
        """Return the essential skill requirements."""
        ...

    @property
    def desirable_skills(self) -> list[str]:
        """Return the desirable skill requirements."""
        ...


class CandidateProfileLike(Protocol):
    """Minimal candidate profile shape used by the engine."""

    id: int
    work_modes: list[str]
    contract_types: list[str]
    preferred_locations: list[str]


@dataclass(frozen=True)
class CandidateSnapshot:
    """Minimal candidate data needed for M-01."""

    candidate_id: int
    skills: tuple[CandidateSkillLike, ...]
    evidences: tuple[CandidateEvidenceLike, ...]
    work_modes: tuple[str, ...] = ()
    contract_types: tuple[str, ...] = ()
    preferred_locations: tuple[str, ...] = ()


def _norm(value: str) -> str:
    return " ".join(value.casefold().split())


def _skill_aliases(value: str) -> set[str]:
    n = _norm(value)
    aliases = {n, n.replace("-", " "), n.replace("_", " ")}
    return {a for a in aliases if a}


def _best_evidence_for_requirement(
    requirement: str, evidences: Iterable[CandidateEvidenceLike]
) -> CandidateEvidenceLike | None:
    req_aliases = _skill_aliases(requirement)
    best: CandidateEvidenceLike | None = None
    priority = {
        "confirmed": 3,
        "corrected": 3,
        "proposed": 1,
        "withdrawn": 0,
    }
    best_score = -1
    for ev in evidences:
        ev_aliases = _skill_aliases(ev.canonical_id) | _skill_aliases(ev.skill_label)
        if not (req_aliases & ev_aliases):
            continue
        score = priority.get(ev.status, 0)
        if score > best_score:
            best = ev
            best_score = score
    if best_score <= 0:
        return None
    return best


def _declared_skill_for_requirement(
    requirement: str, skills: Iterable[CandidateSkillLike]
) -> CandidateSkillLike | None:
    req_aliases = _skill_aliases(requirement)
    for skill in skills:
        if req_aliases & _skill_aliases(skill.name):
            return skill
    return None


def _evidence_observed_at(ev: CandidateEvidenceLike) -> date | datetime | None:
    return ev.updated_at or ev.created_at


def evaluate_skill_requirement(
    requirement: str,
    kind: RequirementKind,
    candidate: CandidateSnapshot,
) -> RequirementResult:
    """Evaluate a skill requirement against declared skills and evidence."""
    evidence = _best_evidence_for_requirement(requirement, candidate.evidences)
    if evidence is not None:
        if evidence.status in {"confirmed", "corrected"}:
            state = FitState.COVERED
            source = (
                EvidenceSource.CONFIRMED_EVIDENCE
                if evidence.status == "confirmed"
                else EvidenceSource.CORRECTED_EVIDENCE
            )
            explanation = f"Evidence {evidence.status} for '{requirement}'."
        else:
            state = FitState.PARTIAL
            source = EvidenceSource.PROPOSED_EVIDENCE
            explanation = f"Proposed evidence exists for '{requirement}'; pending review."
        ev_ref = RequirementEvidence(
            source=source,
            reference_id=str(getattr(evidence, "id", "")) or None,
            label=evidence.skill_label,
            observed_at=_evidence_observed_at(evidence),
            detail=f"status={evidence.status}",
        )
        return RequirementResult(
            kind=kind,
            requirement=requirement,
            state=state,
            source=source,
            observed_at=_evidence_observed_at(evidence),
            rule_version=RULE_VERSION,
            evidences=(ev_ref,),
            explanation=explanation,
        )

    declared = _declared_skill_for_requirement(requirement, candidate.skills)
    if declared is not None:
        ev_ref = RequirementEvidence(
            source=EvidenceSource.DECLARED_SKILL,
            reference_id=str(getattr(declared, "id", "")) or None,
            label=declared.name,
            observed_at=declared.updated_at,
            detail=f"level={declared.level}",
        )
        return RequirementResult(
            kind=kind,
            requirement=requirement,
            state=FitState.PARTIAL,
            source=EvidenceSource.DECLARED_SKILL,
            observed_at=declared.updated_at,
            rule_version=RULE_VERSION,
            evidences=(ev_ref,),
            explanation=(
                f"Declared skill '{declared.name}' matches '{requirement}'; evidence pending."
            ),
        )

    return RequirementResult(
        kind=kind,
        requirement=requirement,
        state=FitState.PENDING,
        source=EvidenceSource.NONE,
        observed_at=None,
        rule_version=RULE_VERSION,
        evidences=(),
        explanation=f"No evidence found for '{requirement}'; absence of evidence is pending.",
    )


def _objective(
    requirement: str,
    met: bool | None,
    detail: str,
    observed_at: date | datetime | None = None,
) -> ObjectiveConditionResult:
    if met is True:
        state = FitState.COVERED
        source = EvidenceSource.PROFILE
        explanation = detail
    elif met is False:
        state = FitState.NOT_COVERED
        source = EvidenceSource.PROFILE
        explanation = detail
    else:
        state = FitState.PENDING
        source = EvidenceSource.NONE
        explanation = detail
    ev = (
        (
            RequirementEvidence(
                source=source,
                label=requirement,
                observed_at=observed_at,
                detail=detail,
            ),
        )
        if source != EvidenceSource.NONE
        else ()
    )
    return ObjectiveConditionResult(
        kind=RequirementKind.OBJECTIVE_CONDITION,
        requirement=requirement,
        state=state,
        source=source,
        observed_at=observed_at,
        rule_version=RULE_VERSION,
        evidences=ev,
        explanation=explanation,
    )


def evaluate_objective_conditions(
    candidate: CandidateSnapshot, vacancy: VacancyLike
) -> tuple[ObjectiveConditionResult, ...]:
    """Evaluate objective vacancy conditions separately from skill evidence."""
    results: list[ObjectiveConditionResult] = []

    # Seniority - vacancy seniority is a condition; candidate profile has no explicit
    # seniority field in current model, so absence is pending (no automatic rejection).
    results.append(
        _objective(
            "seniority",
            None,
            f"Vacancy seniority '{vacancy.seniority}'; candidate seniority not declared, pending.",
        )
    )

    # Work mode
    if vacancy.work_mode:
        if candidate.work_modes:
            vac_mode = _norm(vacancy.work_mode)
            cand_modes = {_norm(m) for m in candidate.work_modes}
            met = vac_mode in cand_modes
            results.append(
                _objective(
                    "work_mode",
                    met,
                    (
                        f"Vacancy work_mode '{vacancy.work_mode}' "
                        f"{'matches' if met else 'not in'} candidate preferences."
                    ),
                )
            )
        else:
            results.append(
                _objective(
                    "work_mode",
                    None,
                    f"Vacancy work_mode '{vacancy.work_mode}'; candidate preference pending.",
                )
            )

    # Contract type
    if vacancy.contract_type:
        if candidate.contract_types:
            vac_ct = _norm(vacancy.contract_type)
            cand_ct = {_norm(c) for c in candidate.contract_types}
            met = vac_ct in cand_ct
            results.append(
                _objective(
                    "contract_type",
                    met,
                    (
                        f"Vacancy contract_type '{vacancy.contract_type}' "
                        f"{'matches' if met else 'not in'} candidate preferences."
                    ),
                )
            )
        else:
            results.append(
                _objective(
                    "contract_type",
                    None,
                    (
                        f"Vacancy contract_type '{vacancy.contract_type}'; "
                        "candidate preference pending."
                    ),
                )
            )

    # Location: compare against preferred locations when both sides are known.
    if vacancy.location:
        if candidate.preferred_locations:
            vac_loc = _norm(vacancy.location)
            cand_locs = {_norm(loc) for loc in candidate.preferred_locations}
            met = any(
                vac_loc == c
                or (
                    len(min(vac_loc, c, key=len)) >= 3
                    and re.search(
                        rf"\b{re.escape(min(vac_loc, c, key=len))}\b",
                        max(vac_loc, c, key=len),
                    )
                )
                for c in cand_locs
            )
            results.append(
                _objective(
                    "location",
                    met,
                    (
                        f"Vacancy location '{vacancy.location}' "
                        f"{'matches' if met else 'not in'} candidate preferred locations."
                    ),
                )
            )
        else:
            results.append(
                _objective(
                    "location",
                    None,
                    (
                        f"Vacancy location '{vacancy.location}'; "
                        "candidate location preference pending."
                    ),
                )
            )

    # Salary - objective condition, but candidate has no salary expectation in current model
    if vacancy.salary_min is not None or vacancy.salary_max is not None:
        results.append(
            _objective(
                "salary",
                None,
                (
                    "Vacancy salary range declared; candidate salary expectation "
                    "not declared, pending."
                ),
            )
        )

    return tuple(results)


def build_fit_card(candidate: CandidateSnapshot, vacancy: VacancyLike) -> FitCard:
    """Build an M-01 fit card for a candidate/vacancy pair."""
    essential = tuple(
        evaluate_skill_requirement(req, RequirementKind.ESSENTIAL_SKILL, candidate)
        for req in vacancy.essential_skills
    )
    desirable = tuple(
        evaluate_skill_requirement(req, RequirementKind.DESIRABLE_SKILL, candidate)
        for req in vacancy.desirable_skills
    )
    objective = evaluate_objective_conditions(candidate, vacancy)

    coverage_denominator = len(essential)
    coverage_numerator = sum(1 for r in essential if r.state == FitState.COVERED)

    return FitCard(
        candidate_id=candidate.candidate_id,
        vacancy_id=vacancy.id,
        rule_version=RULE_VERSION,
        essential_results=essential,
        desirable_results=desirable,
        objective_results=objective,
        coverage_numerator=coverage_numerator,
        coverage_denominator=coverage_denominator,
    )
