from __future__ import annotations

import json
from pathlib import Path

from .migration import migrate_settings_to_appdata
from .paths import settings_file_path
from .settings import AppSettings


class SettingsStorage:
    def __init__(self, file_path: Path | None = None) -> None:
        default_path = settings_file_path()
        self.file_path = file_path or default_path
        if file_path is None:
            self.file_path = migrate_settings_to_appdata()

    def load(self) -> AppSettings:
        if not self.file_path.exists():
            return AppSettings()

        try:
            data = json.loads(self.file_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return AppSettings()
            should_backfill_auto_update = (
                "auto_update" not in data
                or data.get("auto_update") is None
                or (isinstance(data.get("auto_update"), str) and not data.get("auto_update").strip())
            )
            settings = AppSettings.from_dict(data)
            if should_backfill_auto_update:
                settings.auto_update = True
                self.save(settings)
            return settings
        except (json.JSONDecodeError, OSError):
            return AppSettings()

    def save(self, settings: AppSettings) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(settings.to_dict(), indent=2)
        self.file_path.write_text(payload, encoding="utf-8")
