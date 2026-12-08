"""E-06: deterministic screening-time estimates using synthetic workloads.

These estimates model assumed review durations. They are not observed
human screening times or evidence of real-world productivity.
"""

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class ScreeningDurations:
    """Assumed duration, in seconds, for each screening activity."""

    preparation: float
    essential_requirement: float
    desirable_requirement: float
    project_consultation: float
    objective_condition: float
    conclusion: float


MANUAL_DURATIONS = ScreeningDurations(
    preparation=60,
    essential_requirement=20,
    desirable_requirement=10,
    project_consultation=45,
    objective_condition=20,
    conclusion=30,
)

ASSISTED_DURATIONS = ScreeningDurations(
    preparation=30,
    essential_requirement=10,
    desirable_requirement=5,
    project_consultation=25,
    objective_condition=10,
    conclusion=30,
)

OBJECTIVE_CONDITION_COUNT = 5


@dataclass(frozen=True)
class PairWorkload:
    """Comparable workload for one candidate-vacancy pair."""

    pair_id: str
    essential_requirements: int
    desirable_requirements: int
    unique_projects: int
    objective_conditions: int = OBJECTIVE_CONDITION_COUNT

    def __post_init__(self) -> None:
        """Validate the workload counts and pair identifier."""
        counts = (
            self.essential_requirements,
            self.desirable_requirements,
            self.unique_projects,
            self.objective_conditions,
        )
        if not self.pair_id.strip():
            raise ValueError("pair_id must not be empty")
        if any(value < 0 for value in counts):
            raise ValueError("Workload counts must not be negative")


@dataclass(frozen=True)
class PairEstimate:
    """Estimated manual and assisted durations for one pair."""

    pair_id: str
    manual_seconds: float
    assisted_seconds: float
    reduction_percent: float


@dataclass(frozen=True)
class AggregateEstimate:
    """Aggregated screening-time estimates across all pairs."""

    pair_count: int
    manual_seconds: float
    assisted_seconds: float
    saved_seconds: float
    reduction_percent: float


@dataclass(frozen=True)
class SensitivityScenario:
    """Multipliers defining a sensitivity stress-test scenario."""

    name: str
    manual_multiplier: float
    assisted_multiplier: float


SENSITIVITY_SCENARIOS = (
    SensitivityScenario("conservative", 0.75, 1.25),
    SensitivityScenario("baseline", 1.0, 1.0),
    SensitivityScenario("optimistic", 1.25, 0.75),
)


def estimate_time(
    workload: PairWorkload,
    durations: ScreeningDurations,
) -> float:
    """Estimate total review time for one pair, in seconds."""
    return (
        durations.preparation
        + workload.essential_requirements * durations.essential_requirement
        + workload.desirable_requirements * durations.desirable_requirement
        + workload.unique_projects * durations.project_consultation
        + workload.objective_conditions * durations.objective_condition
        + durations.conclusion
    )


def estimate_pair(workload: PairWorkload) -> PairEstimate:
    """Estimate manual and assisted time for the same pair."""
    manual = estimate_time(workload, MANUAL_DURATIONS)
    assisted = estimate_time(workload, ASSISTED_DURATIONS)
    reduction = ((manual - assisted) / manual * 100) if manual else 0.0

    return PairEstimate(
        pair_id=workload.pair_id,
        manual_seconds=manual,
        assisted_seconds=assisted,
        reduction_percent=reduction,
    )


def aggregate_estimates(
    estimates: Iterable[PairEstimate],
) -> AggregateEstimate:
    """Aggregate durations before calculating the overall reduction."""
    rows = tuple(estimates)
    manual = sum(row.manual_seconds for row in rows)
    assisted = sum(row.assisted_seconds for row in rows)
    saved = manual - assisted
    reduction = (saved / manual * 100) if manual else 0.0

    return AggregateEstimate(
        pair_count=len(rows),
        manual_seconds=manual,
        assisted_seconds=assisted,
        saved_seconds=saved,
        reduction_percent=reduction,
    )


def apply_sensitivity(
    baseline: AggregateEstimate,
    scenario: SensitivityScenario,
) -> AggregateEstimate:
    """Apply explicit stress-test multipliers to aggregate estimates."""
    if scenario.manual_multiplier <= 0 or scenario.assisted_multiplier <= 0:
        raise ValueError("Sensitivity multipliers must be positive")

    manual = baseline.manual_seconds * scenario.manual_multiplier
    assisted = baseline.assisted_seconds * scenario.assisted_multiplier
    saved = manual - assisted
    reduction = (saved / manual * 100) if manual else 0.0

    return AggregateEstimate(
        pair_count=baseline.pair_count,
        manual_seconds=manual,
        assisted_seconds=assisted,
        saved_seconds=saved,
        reduction_percent=reduction,
    )
