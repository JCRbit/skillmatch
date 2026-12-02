"""Tests for the versioned interview feedback rubric."""

from skillmatch.modules.evaluation.rubric import load_feedback_rubric


def test_feedback_rubric_loads_expected_version() -> None:
    rubric = load_feedback_rubric()

    assert rubric.schema_version == 1
    assert rubric.rubric_version == 1
    assert rubric.purpose


def test_feedback_rubric_has_four_distinct_levels() -> None:
    rubric = load_feedback_rubric()
    level_ids = [level.level_id for level in rubric.levels]

    assert len(level_ids) == 4
    assert len(level_ids) == len(set(level_ids))


def test_feedback_rubric_has_expected_criteria() -> None:
    rubric = load_feedback_rubric()
    criterion_ids = {criterion.criterion_id for criterion in rubric.criteria}

    assert criterion_ids == {
        "technical_accuracy",
        "reasoning",
        "evidence_and_examples",
        "communication",
    }


def test_every_criterion_describes_all_rubric_levels() -> None:
    rubric = load_feedback_rubric()
    expected_levels = {level.level_id: level.label for level in rubric.levels}

    for criterion in rubric.criteria:
        criterion_levels = {level.level_id: level.label for level in criterion.levels}

        assert criterion_levels == expected_levels
        assert all(level.description.strip() for level in criterion.levels)


def test_feedback_sections_preserve_evidence_and_human_review() -> None:
    rubric = load_feedback_rubric()

    assert set(rubric.feedback_sections) == {
        "observed_evidence",
        "strengths",
        "improvement_areas",
        "recommendations",
        "facts",
        "suggestions",
        "human_review",
    }


def test_rubric_levels_have_labels_and_descriptions() -> None:
    rubric = load_feedback_rubric()

    for level in rubric.levels:
        assert level.label.strip()
        assert level.description.strip()
