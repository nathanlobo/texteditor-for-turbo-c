from __future__ import annotations

import shutil
from pathlib import Path

from .paths import settings_file_path


_LEGACY_SETTINGS_FILES = ("settings.json", "config.json")


def _candidate_roots() -> list[Path]:
    current_root = Path.cwd()
    source_root = Path(__file__).resolve().parents[3]
    legacy_home_dir = Path.home() / ".turbo_c_upgrade"

    roots = [current_root, source_root, source_root / "src" / "app", legacy_home_dir]

    # Keep ordering stable while removing duplicates.
    unique_roots: list[Path] = []
    for root in roots:
        resolved = root.resolve()
        if resolved not in unique_roots:
            unique_roots.append(resolved)
    return unique_roots


def _iter_legacy_settings_candidates() -> list[Path]:
    candidates: list[Path] = []
    for root in _candidate_roots():
        for file_name in _LEGACY_SETTINGS_FILES:
            candidates.append(root / file_name)
    return candidates


def migrate_settings_to_appdata() -> Path:
    target = settings_file_path()
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.exists():
        _cleanup_legacy_files(skip_path=target)
        return target

    for candidate in _iter_legacy_settings_candidates():
        if not candidate.exists() or not candidate.is_file():
            continue
        if candidate.resolve() == target.resolve():
            continue

        target.write_text(candidate.read_text(encoding="utf-8"), encoding="utf-8")
        candidate.unlink(missing_ok=True)
        break

    _cleanup_legacy_files(skip_path=target)
    return target


def _cleanup_legacy_files(skip_path: Path) -> None:
    for candidate in _iter_legacy_settings_candidates():
        if not candidate.exists() or not candidate.is_file():
            continue
        if candidate.resolve() == skip_path.resolve():
            continue
        candidate.unlink(missing_ok=True)

    legacy_home_dir = Path.home() / ".turbo_c_upgrade"
    if legacy_home_dir.exists() and legacy_home_dir.is_dir() and legacy_home_dir != skip_path.parent:
        try:
            shutil.rmtree(legacy_home_dir)
        except OSError:
            pass
