"""Dependency direction of the B-08 modules: ``audit`` is a leaf and ``lifecycle`` only needs it.

The generic boundary test already forbids reaching into another module's internals; this one pins
the *direction* of the new edges, which is what keeps B-08 free of circular dependencies:

    audit  <-  lifecycle  <-  candidates          (and identity, companies, jobs  ->  audit)
"""

import ast
from pathlib import Path

import skillmatch

MODULES = Path(skillmatch.__file__).resolve().parent / "modules"


def _modules_imported_by(package: str) -> set[str]:
    """Names of the *other* modules that the files of ``modules/<package>`` import."""
    found: set[str] = set()
    for path in (MODULES / package).rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names: list[str] = []
            if isinstance(node, ast.ImportFrom) and node.module:
                names.append(node.module)
            elif isinstance(node, ast.Import):
                names.extend(alias.name for alias in node.names)
            for name in names:
                parts = name.split(".")
                if parts[:2] == ["skillmatch", "modules"] and parts[2:3]:
                    found.add(parts[2])
    found.discard(package)
    return found


def test_audit_depends_on_no_other_module() -> None:
    assert _modules_imported_by("audit") == set()


def test_lifecycle_depends_only_on_audit() -> None:
    assert _modules_imported_by("lifecycle") == {"audit"}


def test_modules_that_own_data_depend_on_audit_and_never_the_other_way() -> None:
    assert "audit" in _modules_imported_by("identity")
    assert "audit" in _modules_imported_by("companies")
    assert "audit" in _modules_imported_by("jobs")
    assert {"audit", "lifecycle"} <= _modules_imported_by("candidates")
    for package in ("identity", "companies", "jobs"):
        assert "lifecycle" not in _modules_imported_by(package)
