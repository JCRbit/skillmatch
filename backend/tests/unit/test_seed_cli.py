import asyncio
import json
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from skillmatch.cli.seed import SeedValidationError, load_dataset, seed_dataset
from skillmatch.core.database import Base
from skillmatch.modules.candidates.models import (
    CandidateConsent,
    CandidateProfile,
    CandidateProject,
    CandidateProjectEvidence,
    CandidateSkill,
    EvidenceStatus,
)
from skillmatch.modules.companies.models import Company
from skillmatch.modules.identity.models import ACTIVE_ACCOUNT_STATUS, User, UserRole
from skillmatch.modules.jobs.models import Vacancy


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _dataset_dir(version: str = "v1") -> Path:
    return _repo_root() / "data" / "synthetic" / version


def _make_session_factory() -> tuple[async_sessionmaker[AsyncSession], AsyncEngine]:
    engine = create_async_engine("sqlite+aiosqlite://")

    async def _create() -> None:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_create())
    return async_sessionmaker(engine, expire_on_commit=False), engine


def test_load_dataset_validates_counts_and_refs_v1() -> None:
    data = load_dataset(_dataset_dir("v1"))
    assert len(data["companies"]) == 3
    assert len(data["vacancies"]) == 8
    assert len(data["candidates"]) == 15
    assert len(data["projects"]) == 16


def test_load_dataset_validates_counts_and_refs_v2() -> None:
    data = load_dataset(_dataset_dir("v2"))
    assert len(data["companies"]) == 3
    assert len(data["vacancies"]) == 14
    assert len(data["candidates"]) == 30
    assert len(data["projects"]) == 32


def test_seed_dataset_is_idempotent_v1() -> None:
    session_factory, engine = _make_session_factory()
    try:
        dataset = _dataset_dir("v1")
        report1 = asyncio.run(seed_dataset(dataset, session_factory=session_factory, dry_run=False))
        report2 = asyncio.run(seed_dataset(dataset, session_factory=session_factory, dry_run=False))

        # 15 candidates + 3 deterministic company owners
        assert report1.entities["users"].created == 18
        assert report1.entities["candidate_profiles"].created == 15
        assert report1.entities["companies"].created == 3
        assert report1.entities["vacancies"].created == 8
        assert report1.entities["projects"].created == 16
        assert report1.entities["candidate_skills"].created > 0

        assert report2.entities["users"].created == 0
        assert report2.entities["candidate_profiles"].created == 0
        assert report2.entities["candidate_skills"].created == 0
        assert report2.entities["companies"].created == 0
        assert report2.entities["vacancies"].created == 0
        assert report2.entities["projects"].created == 0
        assert report2.entities["users"].skipped == 18

        async def _counts() -> dict[str, int]:
            async with session_factory() as session:
                return {
                    "users": (
                        await session.execute(select(func.count()).select_from(User))
                    ).scalar_one(),
                    "profiles": (
                        await session.execute(select(func.count()).select_from(CandidateProfile))
                    ).scalar_one(),
                    "skills": (
                        await session.execute(select(func.count()).select_from(CandidateSkill))
                    ).scalar_one(),
                    "companies": (
                        await session.execute(select(func.count()).select_from(Company))
                    ).scalar_one(),
                    "vacancies": (
                        await session.execute(select(func.count()).select_from(Vacancy))
                    ).scalar_one(),
                    "projects": (
                        await session.execute(select(func.count()).select_from(CandidateProject))
                    ).scalar_one(),
                    "evidences": (
                        await session.execute(
                            select(func.count()).select_from(CandidateProjectEvidence)
                        )
                    ).scalar_one(),
                }

        counts = asyncio.run(_counts())
        assert counts["users"] == 18
        assert counts["profiles"] == 15
        assert counts["companies"] == 3
        assert counts["vacancies"] == 8
        assert counts["projects"] == 16
        assert counts["skills"] == report1.entities["candidate_skills"].created
        assert counts["evidences"] == report1.entities["project_evidences"].created
    finally:
        asyncio.run(engine.dispose())


def test_seed_dataset_is_idempotent_v2_and_preserves_privacy() -> None:
    session_factory, engine = _make_session_factory()
    try:
        dataset = _dataset_dir("v2")
        report1 = asyncio.run(seed_dataset(dataset, session_factory=session_factory, dry_run=False))
        report2 = asyncio.run(seed_dataset(dataset, session_factory=session_factory, dry_run=False))

        expected_created = {
            "users": 33,  # 30 candidates + 3 deterministic company owners
            "candidate_profiles": 30,
            "candidate_skills": 111,
            "companies": 3,
            "vacancies": 14,
            "projects": 32,
            "project_evidences": 66,
        }
        for entity, expected in expected_created.items():
            assert report1.entities[entity].created == expected
            assert report2.entities[entity].created == 0

        assert report2.entities["users"].skipped == 33
        assert report2.entities["candidate_profiles"].skipped == 30
        assert report2.entities["companies"].skipped == 3
        assert report2.entities["vacancies"].skipped == 14
        assert report2.entities["projects"].skipped == 32
        assert report2.entities["project_evidences"].skipped == 66

        async def _database_snapshot() -> dict[str, int]:
            async with session_factory() as session:
                return {
                    "users": (
                        await session.execute(select(func.count()).select_from(User))
                    ).scalar_one(),
                    "company_owners": (
                        await session.execute(
                            select(func.count())
                            .select_from(User)
                            .join(Company, Company.user_id == User.id)
                            .where(User.role == UserRole.EMPRESA)
                        )
                    ).scalar_one(),
                    "profiles": (
                        await session.execute(select(func.count()).select_from(CandidateProfile))
                    ).scalar_one(),
                    "skills": (
                        await session.execute(select(func.count()).select_from(CandidateSkill))
                    ).scalar_one(),
                    "companies": (
                        await session.execute(select(func.count()).select_from(Company))
                    ).scalar_one(),
                    "vacancies": (
                        await session.execute(select(func.count()).select_from(Vacancy))
                    ).scalar_one(),
                    "projects": (
                        await session.execute(select(func.count()).select_from(CandidateProject))
                    ).scalar_one(),
                    "proposed_evidences": (
                        await session.execute(
                            select(func.count())
                            .select_from(CandidateProjectEvidence)
                            .where(CandidateProjectEvidence.status == EvidenceStatus.PROPOSED.value)
                        )
                    ).scalar_one(),
                    "non_proposed_evidences": (
                        await session.execute(
                            select(func.count())
                            .select_from(CandidateProjectEvidence)
                            .where(CandidateProjectEvidence.status != EvidenceStatus.PROPOSED.value)
                        )
                    ).scalar_one(),
                    "consents": (
                        await session.execute(select(func.count()).select_from(CandidateConsent))
                    ).scalar_one(),
                }

        snapshot = asyncio.run(_database_snapshot())
        assert snapshot == {
            "users": 33,
            "company_owners": 3,
            "profiles": 30,
            "skills": 111,
            "companies": 3,
            "vacancies": 14,
            "projects": 32,
            "proposed_evidences": 66,
            "non_proposed_evidences": 0,
            "consents": 0,
        }
    finally:
        asyncio.run(engine.dispose())


def test_seed_dataset_dry_run_does_not_persist() -> None:
    session_factory, engine = _make_session_factory()
    try:
        report = asyncio.run(
            seed_dataset(_dataset_dir("v1"), session_factory=session_factory, dry_run=True)
        )
        assert report.dry_run is True
        assert report.entities["users"].created == 18

        async def _count_users() -> int:
            async with session_factory() as session:
                return (await session.execute(select(func.count()).select_from(User))).scalar_one()

        assert asyncio.run(_count_users()) == 0
    finally:
        asyncio.run(engine.dispose())


def test_load_dataset_rejects_bad_skill(tmp_path: Path) -> None:
    dataset = tmp_path / "v1"
    dataset.mkdir()
    src = _dataset_dir("v1")
    for f in src.glob("*.json"):
        dataset.joinpath(f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    candidates = json.loads((dataset / "candidates.json").read_text(encoding="utf-8"))
    candidates[0]["skills"][0]["canonical_id"] = "not-a-real-skill"
    (dataset / "candidates.json").write_text(json.dumps(candidates), encoding="utf-8")

    with pytest.raises(SeedValidationError):
        load_dataset(dataset)


def test_seed_dataset_rejects_existing_user_with_incompatible_role() -> None:
    session_factory, engine = _make_session_factory()
    try:
        dataset = _dataset_dir("v1")
        data = load_dataset(dataset)
        email = data["candidates"][0]["email"].strip().lower()

        async def _insert_conflicting_user() -> None:
            async with session_factory() as session:
                session.add(
                    User(
                        email=email,
                        password_hash="hashed",  # noqa: S106 - test fixture, not real secret
                        role=UserRole.EMPRESA,
                        status=ACTIVE_ACCOUNT_STATUS,
                    )
                )
                await session.commit()

        asyncio.run(_insert_conflicting_user())

        with pytest.raises(SeedValidationError, match="incompatible role"):
            asyncio.run(seed_dataset(dataset, session_factory=session_factory, dry_run=False))

        async def _counts() -> tuple[int, int, int]:
            async with session_factory() as session:
                users = (await session.execute(select(func.count()).select_from(User))).scalar_one()
                profiles = (
                    await session.execute(select(func.count()).select_from(CandidateProfile))
                ).scalar_one()
                skills = (
                    await session.execute(select(func.count()).select_from(CandidateSkill))
                ).scalar_one()
                return users, profiles, skills

        users, profiles, skills = asyncio.run(_counts())
        assert users == 1
        assert profiles == 0
        assert skills == 0
    finally:
        asyncio.run(engine.dispose())
