import pytest

from skillmatch.modules.evaluation.screening_efficiency import (
    ASSISTED_DURATIONS,
    MANUAL_DURATIONS,
    SENSITIVITY_SCENARIOS,
    PairWorkload,
    aggregate_estimates,
    apply_sensitivity,
    estimate_pair,
    estimate_time,
)


def test_estimate_time_manual() -> None:
    workload = PairWorkload(
        pair_id="can-001:vac-001",
        essential_requirements=5,
        desirable_requirements=4,
        unique_projects=1,
    )

    assert estimate_time(workload, MANUAL_DURATIONS) == 375


def test_estimate_time_assisted() -> None:
    workload = PairWorkload(
        pair_id="can-001:vac-001",
        essential_requirements=5,
        desirable_requirements=4,
        unique_projects=1,
    )

    assert estimate_time(workload, ASSISTED_DURATIONS) == 205


def test_estimate_pair_uses_same_workload_for_both_scenarios() -> None:
    workload = PairWorkload(
        pair_id="can-001:vac-001",
        essential_requirements=5,
        desirable_requirements=4,
        unique_projects=1,
    )

    result = estimate_pair(workload)

    assert result.pair_id == workload.pair_id
    assert result.manual_seconds == 375
    assert result.assisted_seconds == 205
    assert result.reduction_percent == pytest.approx(45.3333333333)


def test_aggregate_calculates_reduction_from_total_times() -> None:
    workloads = (
        PairWorkload("pair-1", 5, 4, 1),
        PairWorkload("pair-2", 2, 2, 0),
    )
    estimates = tuple(estimate_pair(item) for item in workloads)

    result = aggregate_estimates(estimates)

    assert result.pair_count == 2
    assert result.manual_seconds == 625
    assert result.assisted_seconds == 345
    assert result.saved_seconds == 280
    assert result.reduction_percent == pytest.approx(
        280 / 625 * 100
    )


def test_aggregate_empty_input_returns_zeroes() -> None:
    result = aggregate_estimates(())

    assert result.pair_count == 0
    assert result.manual_seconds == 0
    assert result.assisted_seconds == 0
    assert result.saved_seconds == 0
    assert result.reduction_percent == 0


@pytest.mark.parametrize(
    ("scenario_name", "expected_manual", "expected_assisted"),
    [
        ("conservative", 75.0, 125.0),
        ("baseline", 100.0, 100.0),
        ("optimistic", 125.0, 75.0),
    ],
)
def test_sensitivity_scenarios(
    scenario_name: str,
    expected_manual: float,
    expected_assisted: float,
) -> None:
    baseline = aggregate_estimates(
        (estimate_pair(PairWorkload("pair-1", 5, 4, 1)),)
    )
    scenario = next(
        item for item in SENSITIVITY_SCENARIOS
        if item.name == scenario_name
    )

    result = apply_sensitivity(baseline, scenario)

    assert result.manual_seconds == pytest.approx(
        baseline.manual_seconds * expected_manual / 100
    )
    assert result.assisted_seconds == pytest.approx(
        baseline.assisted_seconds * expected_assisted / 100
    )


@pytest.mark.parametrize(
    "counts",
    [
        (-1, 0, 0, 5),
        (0, -1, 0, 5),
        (0, 0, -1, 5),
        (0, 0, 0, -1),
    ],
)
def test_workload_rejects_negative_counts(
    counts: tuple[int, int, int, int],
) -> None:
    with pytest.raises(ValueError, match="must not be negative"):
        PairWorkload("pair-1", *counts)


def test_workload_rejects_empty_pair_id() -> None:
    with pytest.raises(ValueError, match="pair_id must not be empty"):
        PairWorkload(" ", 1, 1, 1)


def test_sensitivity_rejects_non_positive_multipliers() -> None:
    from skillmatch.modules.evaluation.screening_efficiency import (
        AggregateEstimate,
        SensitivityScenario,
    )

    baseline = AggregateEstimate(1, 100, 60, 40, 40)
    invalid = SensitivityScenario("invalid", 0, 1)

    with pytest.raises(ValueError, match="must be positive"):
        apply_sensitivity(baseline, invalid)

def test_e06_report_contains_all_420_pairs_and_consistent_totals() -> None:
    from scripts.run_screening_efficiency_study import build_report

    report = build_report()
    pairs = report["pairs"]
    aggregate = report["aggregate"]

    assert report["dataset"]["version"] == "v2"
    assert report["dataset"]["candidate_count"] == 30
    assert report["dataset"]["vacancy_count"] == 14
    assert len(pairs) == 420
    assert report["dataset"]["eligible_pair_count"] == 420
    assert report["dataset"]["excluded_pair_count"] == 0
    assert len({pair["pair_id"] for pair in pairs}) == 420
    assert aggregate["pair_count"] == 420
    assert aggregate["manual_seconds"] == sum(
        pair["manual_seconds"] for pair in pairs
    )
    assert aggregate["assisted_seconds"] == sum(
        pair["assisted_seconds"] for pair in pairs
    )


def test_e06_report_generation_is_deterministic() -> None:
    from scripts.run_screening_efficiency_study import build_report

    assert build_report() == build_report()


def test_e06_report_keeps_sixty_percent_as_unverified_hypothesis() -> None:
    from scripts.run_screening_efficiency_study import build_report

    report = build_report()

    assert any(
        "60% reduction remains an unverified hypothesis" in limitation
        for limitation in report["limitations"]
    )
    assert report["methodology"]["times_are_assumptions"] is True
