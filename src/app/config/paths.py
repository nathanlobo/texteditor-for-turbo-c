from __future__ import annotations

import os
from pathlib import Path

try:
    from platformdirs import user_data_dir
except Exception:  # pragma: no cover - fallback when platformdirs is unavailable
    user_data_dir = None


_APP_NAME = "TurboCEditor"
_ORG_NAME = "Codinx"


def app_data_dir() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / _APP_NAME

    if user_data_dir is not None:
        return Path(user_data_dir(_APP_NAME, _ORG_NAME))

    return Path.home() / "AppData" / "Roaming" / _APP_NAME


def local_program_install_dir() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "Programs" / _APP_NAME
    return Path.home() / "AppData" / "Local" / "Programs" / _APP_NAME


def settings_file_path() -> Path:
    return app_data_dir() / "settings.json"


def updates_dir() -> Path:
    return app_data_dir() / "updates"
