from __future__ import annotations

import json
from pathlib import Path

from src.app.config import migration
from src.app.config.storage import SettingsStorage


def test_storage_uses_explicit_file_path(tmp_path: Path) -> None:
    custom_file = tmp_path / "settings.json"
    storage = SettingsStorage(file_path=custom_file)

    settings = storage.load()

    assert settings.auto_update is True
    assert storage.file_path == custom_file


def test_migrates_legacy_home_settings(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))

    fake_home = tmp_path / "home"
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: fake_home))

    legacy_dir = fake_home / ".turbo_c_upgrade"
    legacy_dir.mkdir(parents=True, exist_ok=True)
    legacy_file = legacy_dir / "settings.json"
    legacy_payload = {
        "turboc_root": "C:/TurboC",
        "project_root": "C:/Projects",
        "auto_update": False,
    }
    legacy_file.write_text(json.dumps(legacy_payload), encoding="utf-8")
    monkeypatch.setattr(migration, "_candidate_roots", lambda: [legacy_dir])

    storage = SettingsStorage()
    loaded = storage.load()

    assert loaded.turboc_root == "C:/TurboC"
    assert loaded.project_root == "C:/Projects"
    assert loaded.auto_update is False
    assert storage.file_path.exists()
    assert not legacy_file.exists()


def test_load_defaults_when_json_is_invalid(tmp_path: Path) -> None:
    settings_file = tmp_path / "bad.json"
    settings_file.write_text("not-json", encoding="utf-8")

    storage = SettingsStorage(file_path=settings_file)
    loaded = storage.load()

    assert loaded.turboc_root == ""
    assert loaded.auto_update is True


def test_missing_auto_update_defaults_to_true_and_is_backfilled(tmp_path: Path) -> None:
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(
        json.dumps(
            {
                "turboc_root": "C:/TurboC",
                "project_root": "C:/Projects",
            }
        ),
        encoding="utf-8",
    )

    storage = SettingsStorage(file_path=settings_file)
    loaded = storage.load()
    persisted = json.loads(settings_file.read_text(encoding="utf-8"))

    assert loaded.auto_update is True
    assert persisted.get("auto_update") is True
