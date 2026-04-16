from __future__ import annotations

from src.app.config.settings import AppSettings


def test_validate_only_reports_turbo_root_when_turbo_missing() -> None:
    settings = AppSettings(turboc_root="", project_root="")

    errors = settings.validate()

    assert "Turbo C root path is required." in errors
    assert "Project root path is required." not in errors
