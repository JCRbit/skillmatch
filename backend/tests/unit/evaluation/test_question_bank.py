"""Tests for the versioned interview question bank."""

from skillmatch.modules.evaluation.question_bank import load_question_bank
from skillmatch.modules.role_profiles import load_role_profiles
from skillmatch.modules.skills.taxonomy import load_taxonomy


def test_question_bank_loads_expected_versions_and_questions() -> None:
    bank = load_question_bank()

    assert bank.schema_version == 1
    assert bank.bank_version == 1
    assert bank.profile_version == 1
    assert bank.taxonomy_version == 1
    assert len(bank.questions) == 14


def test_question_bank_contains_all_demo_roles() -> None:
    bank = load_question_bank()

    distribution = {
        role_id: sum(question.role_id == role_id for question in bank.questions)
        for role_id in ("backend", "frontend", "qa_automation")
    }

    assert distribution == {
        "backend": 5,
        "frontend": 5,
        "qa_automation": 4,
    }


def test_question_ids_are_unique() -> None:
    bank = load_question_bank()
    question_ids = [question.question_id for question in bank.questions]

    assert len(question_ids) == len(set(question_ids))


def test_questions_reference_known_skills_or_role_competencies() -> None:
    bank = load_question_bank()
    profiles = load_role_profiles()
    taxonomy = load_taxonomy()

    known_skills = {skill.canonical_id for skill in taxonomy}
    profiles_by_id = {profile.role_id: profile for profile in profiles.profiles}

    for question in bank.questions:
        assert question.skill_id is not None or question.competency_id is not None

        if question.skill_id is not None:
            assert question.skill_id in known_skills

        if question.competency_id is not None:
            profile = profiles_by_id[question.role_id]
            competency_ids = {
                competency.competency_id for competency in profile.reference_competencies
            }
            assert question.competency_id in competency_ids


def test_every_question_has_evaluation_criteria() -> None:
    bank = load_question_bank()

    for question in bank.questions:
        assert question.question.strip()
        assert question.evaluation_criteria
        assert all(criteria.strip() for criteria in question.evaluation_criteria)
