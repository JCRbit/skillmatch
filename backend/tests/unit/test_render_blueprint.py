"""Keep the Render Blueprint wired to the supported app services and safe settings."""

from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]


def _blueprint() -> dict[str, Any]:
    """Load the repository's Render blueprint."""
    path = Path(__file__).resolve().parents[3] / "render.yaml"
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def test_render_blueprint_connects_static_web_api_and_postgres() -> None:
    blueprint = _blueprint()
    services = {service["name"]: service for service in blueprint["services"]}
    api = services["skillmatch-api"]
    web = services["skillmatch-web"]
    database = blueprint["databases"][0]

    assert api["runtime"] == "docker"
    assert api["healthCheckPath"] == "/ready"
    assert api["dockerCommand"] == "sh /app/start_render.sh"
    assert web["runtime"] == "static"
    assert web["staticPublishPath"] == "./dist"
    assert database["name"] == "skillmatch-db"


def test_render_blueprint_references_generated_secrets_and_matching_origins() -> None:
    blueprint = _blueprint()
    services = {service["name"]: service for service in blueprint["services"]}
    api_vars = {item["key"]: item for item in services["skillmatch-api"]["envVars"]}
    web_vars = {item["key"]: item for item in services["skillmatch-web"]["envVars"]}

    assert api_vars["SKILLMATCH_AUTH_SERVICE_SECRET"]["generateValue"] is True
    assert api_vars["SKILLMATCH_AUDIT_PSEUDONYM_KEY"]["generateValue"] is True
    assert api_vars["SKILLMATCH_DATABASE_URL"]["fromDatabase"]["property"] == "connectionString"
    assert (
        api_vars["SKILLMATCH_CORS_ALLOWED_ORIGINS"]["value"]
        == '["https://skillmatch-web.onrender.com"]'
    )
    assert web_vars["VITE_API_URL"]["value"] == "https://skillmatch-api.onrender.com"
