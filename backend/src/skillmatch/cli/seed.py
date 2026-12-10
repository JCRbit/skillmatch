"""Idempotent seed loader for synthetic SkillMatch datasets.

Loads `data/synthetic/v1` or `data/synthetic/v2` into current DB tables.
Safe to run multiple times: creates missing rows and skips existing ones.

Persists:
- users (synthetic TALENTO candidates + deterministic EMPRESA owners per company)
- candidate_profiles, candidate_skills
- companies, vacancies
- candidate_projects, candidate_project_evidences (proposed only)

Does NOT create fake contact consents. Does NOT delete/overwrite non-seed data.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from skillmatch.core.config import get_settings
from skillmatch.modules.candidates.models import (
    CandidateProfile,
    CandidateProject,
    CandidateProjectEvidence,
    CandidateSkill,
    EvidenceStatus,
    ProjectSourceType,
    SkillLevel,
)
from skillmatch.modules.companies.models import Company
from skillmatch.modules.identity.models import ACTIVE_ACCOUNT_STATUS, User, UserRole
from skillmatch.modules.identity.passwords import PasswordHasher
from skillmatch.modules.jobs.models import Vacancy, VacancyStatus
from skillmatch.modules.skills import build_alias_index, load_taxonomy, normalize_alias

LOGGER = logging.getLogger("skillmatch.seed")

REQUIRED_FILES = [
    "manifest.json",
    "companies.json",
    "vacancies.json",
    "candidates.json",
    "projects.json",
]

DEFAULT_DEMO_SEED_PASSWORD = "SkillMatch-Seed-2026!"  # noqa: S105


def _default_dataset_dir() -> Path:
    return Path(__file__).resolve().parents[4] / "data" / "synthetic" / "v2"


@dataclass
class EntityReport:
    """Per-entity seed counters."""

    created: int = 0
    updated: int = 0
    skipped: int = 0
    pending: int = 0

    def as_dict(self) -> dict[str, int]:
        """Serialize counters as a dict."""
        return {
            "created": self.created,
            "updated": self.updated,
            "skipped": self.skipped,
            "pending": self.pending,
        }


@dataclass
class SeedReport:
    """Seed execution report."""

    dry_run: bool
    dataset: str
    entities: dict[str, EntityReport] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def entity(self, name: str) -> EntityReport:
        """Return/create counters for an entity."""
        if name not in self.entities:
            self.entities[name] = EntityReport()
        return self.entities[name]

    def as_dict(self) -> dict[str, Any]:
        """Serialize full report."""
        return {
            "dry_run": self.dry_run,
            "dataset": self.dataset,
            "entities": {name: report.as_dict() for name, report in self.entities.items()},
            "warnings": self.warnings,
        }


class SeedValidationError(ValueError):
    """Raised when the dataset is invalid or inconsistent."""


def _load_json(path: Path) -> Any:  # noqa: ANN401
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SeedValidationError(f"Missing dataset file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SeedValidationError(f"Invalid JSON in {path}: {exc}") from exc


def load_dataset(dataset_dir: Path) -> dict[str, Any]:
    """Load and validate a synthetic dataset directory."""
    if not dataset_dir.exists() or not dataset_dir.is_dir():
        raise SeedValidationError(f"Dataset directory not found: {dataset_dir}")

    try:
        data: dict[str, Any] = {}
        for name in REQUIRED_FILES:
            key = name.replace(".json", "")
            data[key] = _load_json(dataset_dir / name)

        manifest = data["manifest"]
        counts = manifest.get("counts", {})
        companies = data["companies"]
        vacancies = data["vacancies"]
        candidates = data["candidates"]
        projects = data["projects"]

        for entity, items in (
            ("companies", companies),
            ("vacancies", vacancies),
            ("candidates", candidates),
            ("projects", projects),
        ):
            expected = counts.get(entity)
            if expected is not None and len(items) != expected:
                raise SeedValidationError(
                    f"Manifest count mismatch for {entity}: expected {expected}, got {len(items)}"
                )

        company_ids = {c["company_id"] for c in companies}
        if len(company_ids) != len(companies):
            raise SeedValidationError("Duplicate company_id in companies.json")
        for vacancy in vacancies:
            if vacancy["company_id"] not in company_ids:
                raise SeedValidationError(
                    f"Vacancy {vacancy.get('vacancy_id')} references unknown company"
                )
        vacancy_keys = [(v["company_id"], v["title"]) for v in vacancies]
        if len(set(vacancy_keys)) != len(vacancy_keys):
            raise SeedValidationError("Duplicate vacancy company_id+title in vacancies.json")

        project_ids = {p["project_id"] for p in projects}
        if len(project_ids) != len(projects):
            raise SeedValidationError("Duplicate project_id in projects.json")
        candidate_ids = {c["candidate_id"] for c in candidates}
        if len(candidate_ids) != len(candidates):
            raise SeedValidationError("Duplicate candidate_id in candidates.json")
        candidate_emails = [c["email"].strip().lower() for c in candidates]
        if len(set(candidate_emails)) != len(candidate_emails):
            raise SeedValidationError("Duplicate candidate email in candidates.json")

        for project in projects:
            if project["candidate_id"] not in candidate_ids:
                raise SeedValidationError(
                    f"Project {project.get('project_id')} references unknown candidate"
                )
        for candidate in candidates:
            for project_id in candidate.get("project_ids", []):
                if project_id not in project_ids:
                    raise SeedValidationError(
                        f"Candidate {candidate.get('candidate_id')} references unknown project"
                    )

        taxonomy = load_taxonomy()
        canonical_ids = {skill.canonical_id for skill in taxonomy}
        build_alias_index(taxonomy)

        for candidate in candidates:
            for skill in candidate.get("skills", []):
                canonical_id = skill.get("canonical_id")
                if canonical_id not in canonical_ids:
                    raise SeedValidationError(
                        f"Candidate {candidate.get('candidate_id')} "
                        f"has unknown canonical skill: {canonical_id}"
                    )
        for vacancy in vacancies:
            for skill_id in vacancy.get("essential_skills", []) + vacancy.get(
                "desirable_skills", []
            ):
                if skill_id not in canonical_ids:
                    raise SeedValidationError(
                        f"Vacancy {vacancy.get('vacancy_id')} "
                        f"has unknown canonical skill: {skill_id}"
                    )
        for company in companies:
            if not company.get("company_id") or not company.get("name"):
                raise SeedValidationError("Company missing company_id or name")
        for vacancy in vacancies:
            if not vacancy.get("vacancy_id") or not vacancy.get("title"):
                raise SeedValidationError("Vacancy missing vacancy_id or title")
    except SeedValidationError:
        raise
    except Exception as exc:
        raise SeedValidationError(f"Invalid dataset in {dataset_dir}: {exc}") from exc

    return data


def _normalize_skill_name(value: str) -> str:
    return " ".join(value.strip().casefold().split())


def _map_skill_level(value: str) -> str:
    try:
        return SkillLevel(value).value
    except ValueError as exc:
        raise SeedValidationError(f"Unsupported skill level: {value}") from exc


def _company_seed_email(company_id: str) -> str:
    return f"{company_id.lower()}@seed.skillmatch.test"


def _map_vacancy_status(value: str) -> str:
    raw = (value or "").strip().lower()
    if raw == "published":
        return VacancyStatus.OPEN.value
    if raw in {s.value for s in VacancyStatus}:
        return raw
    raise SeedValidationError(f"Unsupported vacancy status: {value}")


def _map_project_source_type(value: str | None) -> str:
    raw = (value or "").strip().lower()
    mapping = {
        "manual_portfolio": ProjectSourceType.MANUAL.value,
        "manual": ProjectSourceType.MANUAL.value,
        "github": ProjectSourceType.GITHUB.value,
        "portfolio": ProjectSourceType.PORTFOLIO.value,
        "other": ProjectSourceType.OTHER.value,
    }
    return mapping.get(raw, ProjectSourceType.OTHER.value)


def _parse_project_date(project: dict[str, Any]) -> date:
    raw = project.get("start_date") or project.get("project_date") or project.get("end_date")
    if not raw:
        return date(2026, 1, 1)
    try:
        return date.fromisoformat(str(raw))
    except ValueError as exc:
        raise SeedValidationError(
            f"Invalid project date for {project.get('project_id')}: {raw}"
        ) from exc


async def _ensure_user(
    session: AsyncSession,
    *,
    email: str,
    role: UserRole,
    report: SeedReport,
    password_hash: str | None = None,
) -> User:
    result = await session.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user is not None:
        if user.role != role:
            raise SeedValidationError(
                f"Existing user {email!r} has incompatible role "
                f"{user.role.value!r}; expected {role.value!r}"
            )
        report.entity("users").skipped += 1
        return user

    user = User(
        email=email,
        password_hash=password_hash,
        role=role,
        status=ACTIVE_ACCOUNT_STATUS,
    )
    session.add(user)
    await session.flush()
    report.entity("users").created += 1
    return user


async def _ensure_profile(
    session: AsyncSession, user: User, candidate: dict[str, Any], report: SeedReport
) -> CandidateProfile:
    result = await session.execute(
        select(CandidateProfile).where(CandidateProfile.user_id == user.id)
    )
    profile = result.scalar_one_or_none()
    if profile is not None:
        report.entity("candidate_profiles").skipped += 1
        return profile

    languages = [
        lang.get("language") for lang in candidate.get("languages", []) if lang.get("language")
    ]
    profile = CandidateProfile(
        user_id=user.id,
        display_name=candidate["display_name"],
        summary=candidate.get("summary"),
        city=candidate.get("location"),
        languages=languages,
        work_modes=[candidate["modality_preference"]]
        if candidate.get("modality_preference")
        else [],
        contract_types=[],
        preferred_locations=[candidate["location"]] if candidate.get("location") else [],
        interests=[],
        discoverable=candidate.get("visibility") == "public",
        show_location=False,
    )
    session.add(profile)
    await session.flush()
    report.entity("candidate_profiles").created += 1
    return profile


async def _ensure_skills(
    session: AsyncSession, profile: CandidateProfile, candidate: dict[str, Any], report: SeedReport
) -> None:
    existing_result = await session.execute(
        select(CandidateSkill).where(CandidateSkill.candidate_id == profile.id)
    )
    existing = {skill.name_key: skill for skill in existing_result.scalars().all()}

    for skill_data in candidate.get("skills", []):
        raw_name = str(skill_data.get("observed_raw_term") or skill_data.get("canonical_id"))
        name_key = _normalize_skill_name(raw_name)
        if not name_key:
            raise SeedValidationError(
                f"Candidate {candidate.get('candidate_id')} has empty skill name"
            )
        if name_key in existing:
            report.entity("candidate_skills").skipped += 1
            continue
        session.add(
            CandidateSkill(
                candidate_id=profile.id,
                name=raw_name.strip(),
                name_key=name_key,
                level=_map_skill_level(str(skill_data.get("declared_level", "beginner"))),
            )
        )
        existing[name_key] = object()  # marker
        report.entity("candidate_skills").created += 1


async def _ensure_company(
    session: AsyncSession,
    *,
    company_data: dict[str, Any],
    owner: User,
    report: SeedReport,
) -> Company:
    result = await session.execute(select(Company).where(Company.user_id == owner.id))
    company = result.scalar_one_or_none()
    if company is not None:
        report.entity("companies").skipped += 1
        return company
    company = Company(
        user_id=owner.id,
        name=company_data["name"],
        description=company_data.get("description"),
        website=company_data.get("website"),
        location=company_data.get("location"),
    )
    session.add(company)
    await session.flush()
    report.entity("companies").created += 1
    return company


async def _ensure_vacancy(
    session: AsyncSession,
    *,
    company: Company,
    vacancy_data: dict[str, Any],
    report: SeedReport,
) -> Vacancy:
    result = await session.execute(
        select(Vacancy).where(
            Vacancy.company_id == company.id, Vacancy.title == vacancy_data["title"]
        )
    )
    vacancy = result.scalar_one_or_none()
    if vacancy is not None:
        report.entity("vacancies").skipped += 1
        return vacancy
    vacancy = Vacancy(
        company_id=company.id,
        title=vacancy_data["title"],
        description=vacancy_data.get("description") or "",
        seniority=str(vacancy_data.get("seniority") or "junior"),
        location=vacancy_data.get("location"),
        work_mode=str(vacancy_data.get("modality") or "remote"),
        contract_type=str(vacancy_data.get("contract_type") or "full_time"),
        salary_min=vacancy_data.get("salary_min"),
        salary_max=vacancy_data.get("salary_max"),
        salary_currency=vacancy_data.get("salary_currency"),
        essential_skills=list(vacancy_data.get("essential_skills") or []),
        desirable_skills=list(vacancy_data.get("desirable_skills") or []),
        status=_map_vacancy_status(str(vacancy_data.get("status") or "draft")),
    )
    session.add(vacancy)
    await session.flush()
    report.entity("vacancies").created += 1
    return vacancy


async def _ensure_project(
    session: AsyncSession,
    *,
    profile: CandidateProfile,
    project_data: dict[str, Any],
    report: SeedReport,
) -> CandidateProject:
    """Create or fetch a candidate project from seed data."""
    # v1 uses name; v2 uses title. deterministic idempotency key.
    name = str(project_data.get("name") or project_data.get("title") or "").strip()
    if not name:
        raise SeedValidationError(f"Project {project_data.get('project_id')} missing name/title")
    project_date = _parse_project_date(project_data)
    result = await session.execute(
        select(CandidateProject).where(
            CandidateProject.candidate_id == profile.id,
            CandidateProject.name == name,
            CandidateProject.project_date == project_date,
        )
    )
    project = result.scalar_one_or_none()
    if project is not None:
        report.entity("projects").skipped += 1
        return project

    source_type = _map_project_source_type(
        project_data.get("evidence_type")
        or project_data.get("source_type")
        or project_data.get("source")
    )
    source_url = (
        project_data.get("repo_url")
        or project_data.get("demo_url")
        or project_data.get("source_url")
    )
    stack = list(project_data.get("stack") or [])
    project = CandidateProject(
        candidate_id=profile.id,
        name=name,
        description=project_data.get("description") or "",
        role=str(project_data.get("role") or "contributor"),
        stack=stack,
        source_type=source_type,
        source_url=source_url,
        project_date=project_date,
    )
    session.add(project)
    await session.flush()
    report.entity("projects").created += 1
    return project


def _propose_evidence_for_project(
    project: CandidateProject, *, skills_by_id: dict[str, Any], alias_index: dict[str, str]
) -> list[dict[str, str]]:
    proposals: dict[str, dict[str, str]] = {}
    for item in project.stack:
        canonical_id = alias_index.get(normalize_alias(item))
        if canonical_id and canonical_id not in proposals:
            skill = skills_by_id[canonical_id]
            proposals[canonical_id] = {
                "canonical_id": canonical_id,
                "skill": skill.skill,
                "matched_term": item,
                "source": "stack",
            }

    text_sources = [
        ("name", project.name),
        ("role", project.role),
        ("description", project.description),
    ]
    safe_aliases: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str]] = set()
    for skill in skills_by_id.values():
        for alias in (skill.skill, *skill.aliases):
            norm = normalize_alias(alias)
            if not norm or len(norm) < 3:
                continue
            key = (norm, skill.canonical_id)
            if key in seen:
                continue
            seen.add(key)
            safe_aliases.append((norm, skill.canonical_id, alias))
    safe_aliases.sort(key=lambda x: len(x[0]), reverse=True)

    import re

    for source_name, text in text_sources:
        norm_text = f" {normalize_alias(text)} "
        for norm_alias, canonical_id, original_alias in safe_aliases:
            if canonical_id in proposals:
                continue
            pattern = r"(?<![a-z0-9])" + re.escape(norm_alias) + r"(?![a-z0-9])"
            if re.search(pattern, norm_text):
                skill = skills_by_id[canonical_id]
                proposals[canonical_id] = {
                    "canonical_id": canonical_id,
                    "skill": skill.skill,
                    "matched_term": original_alias,
                    "source": source_name,
                }
    return list(proposals.values())


async def _ensure_project_evidences(
    session: AsyncSession,
    *,
    project: CandidateProject,
    report: SeedReport,
    skills_by_id: dict[str, Any],
    alias_index: dict[str, str],
) -> None:
    existing_result = await session.execute(
        select(CandidateProjectEvidence).where(CandidateProjectEvidence.project_id == project.id)
    )
    existing = {e.canonical_id: e for e in existing_result.scalars().all()}
    for proposal in _propose_evidence_for_project(
        project, skills_by_id=skills_by_id, alias_index=alias_index
    ):
        cid = proposal["canonical_id"]
        if cid in existing:
            report.entity("project_evidences").skipped += 1
            continue
        session.add(
            CandidateProjectEvidence(
                project_id=project.id,
                candidate_id=project.candidate_id,
                canonical_id=cid,
                skill_label=proposal["skill"],
                matched_term=proposal["matched_term"],
                source=proposal["source"],
                status=EvidenceStatus.PROPOSED.value,
            )
        )
        existing[cid] = object()
        report.entity("project_evidences").created += 1


async def seed_dataset(
    dataset_dir: Path,
    *,
    session_factory: async_sessionmaker[AsyncSession],
    dry_run: bool = False,
    create_demo_passwords: bool = False,
) -> SeedReport:
    """Seed database from a synthetic dataset directory."""
    data = load_dataset(dataset_dir)
    report = SeedReport(dry_run=dry_run, dataset=str(dataset_dir))

    taxonomy = load_taxonomy()
    skills_by_id = {s.canonical_id: s for s in taxonomy}
    alias_index = build_alias_index(taxonomy)

    demo_hash: str | None = None
    if create_demo_passwords:
        demo_password = (
            os.environ.get("SKILLMATCH_SEED_DEMO_PASSWORD") or DEFAULT_DEMO_SEED_PASSWORD
        )
        demo_hash = PasswordHasher().hash(demo_password)

    async with session_factory() as session:
        # Companies + deterministic EMPRESA owners
        company_by_id: dict[str, Company] = {}
        for company_data in data["companies"]:
            owner_email = _company_seed_email(company_data["company_id"])
            owner = await _ensure_user(
                session,
                email=owner_email,
                role=UserRole.EMPRESA,
                report=report,
                password_hash=demo_hash,
            )
            company = await _ensure_company(
                session, company_data=company_data, owner=owner, report=report
            )
            company_by_id[company_data["company_id"]] = company

        # Vacancies
        for vacancy_data in data["vacancies"]:
            company = company_by_id[vacancy_data["company_id"]]
            await _ensure_vacancy(
                session, company=company, vacancy_data=vacancy_data, report=report
            )

        # Candidates, profiles, skills, projects, evidences
        candidate_profile_by_id: dict[str, CandidateProfile] = {}
        for candidate in data["candidates"]:
            email = candidate["email"].strip().lower()
            user = await _ensure_user(
                session, email=email, role=UserRole.TALENTO, report=report, password_hash=demo_hash
            )
            profile = await _ensure_profile(session, user, candidate, report)
            await _ensure_skills(session, profile, candidate, report)
            candidate_profile_by_id[candidate["candidate_id"]] = profile

        for project_data in data["projects"]:
            profile = candidate_profile_by_id[project_data["candidate_id"]]
            project = await _ensure_project(
                session, profile=profile, project_data=project_data, report=report
            )
            await _ensure_project_evidences(
                session,
                project=project,
                report=report,
                skills_by_id=skills_by_id,
                alias_index=alias_index,
            )

        report.warnings.append(
            "Company/vacancy ownership uses deterministic synthetic EMPRESA accounts "
            "(cmp-*@seed.skillmatch.test) because dataset has no owner mapping."
        )
        report.warnings.append(
            "Project evidences are inserted as PROPOSED only; "
            "no confirmations and no contact consents created."
        )
        if create_demo_passwords:
            report.warnings.append(
                "Demo passwords set for seeded synthetic accounts (isolated/staging only; "
                "source from SKILLMATCH_SEED_DEMO_PASSWORD)."
            )

        if dry_run:
            await session.rollback()
        else:
            await session.commit()

    return report


async def _run(args: argparse.Namespace) -> int:
    """Execute seed command."""
    dataset_dir = Path(args.dataset)
    settings = get_settings()
    database_url = args.database_url or settings.database_url

    engine = create_async_engine(database_url, echo=False)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        report = await seed_dataset(
            dataset_dir,
            session_factory=session_factory,
            dry_run=args.dry_run,
            create_demo_passwords=args.demo_passwords,
        )
    finally:
        await engine.dispose()

    print(json.dumps(report.as_dict(), ensure_ascii=False, indent=2))  # noqa: T201
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Load SkillMatch synthetic seed dataset idempotently."
    )
    default_dataset = _default_dataset_dir()
    parser.add_argument(
        "--dataset",
        default=str(default_dataset),
        help=f"Path to synthetic dataset directory (default: {default_dataset})",
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="Database URL override. Defaults to SKILLMATCH_DATABASE_URL/settings.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and compute changes, but rollback instead of committing.",
    )
    parser.add_argument(
        "--demo-passwords",
        action="store_true",
        help="Set demo password for seeded synthetic users (isolated validation only).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for seeding synthetic data."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return asyncio.run(_run(args))
    except SeedValidationError as exc:
        LOGGER.error("Seed validation failed: %s", exc)
        print(json.dumps({"error": str(exc)}, ensure_ascii=False))  # noqa: T201
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
