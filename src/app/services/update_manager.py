from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import tempfile
import threading
import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from PySide6.QtCore import QObject, Signal

from ..config.paths import local_program_install_dir, updates_dir


_DEFAULT_RELEASES_URL = "https://api.github.com/repos/nathanlobo/texteditor-for-turbo-c/releases/latest"


@dataclass(slots=True)
class ReleaseAsset:
    version: str
    release_notes: str
    name: str
    download_url: str
    signature_name: str
    signature_download_url: str


class UpdateManager(QObject):
    update_available = Signal(str)
    no_update_available = Signal()
    update_download_started = Signal(str)
    update_downloaded = Signal(str)
    update_error = Signal(str)

    def __init__(self, *, current_version: str, auto_update_enabled: bool) -> None:
        super().__init__()
        self._current_version = current_version
        self._auto_update_enabled = auto_update_enabled
        self._latest_asset: ReleaseAsset | None = None
        self._prepared_update_dir: Path | None = None
        self._is_downloading = False
        self._work_lock = threading.Lock()

    @property
    def latest_version(self) -> str | None:
        return self._latest_asset.version if self._latest_asset is not None else None

    @property
    def latest_release_notes(self) -> str:
        if self._latest_asset is None:
            return ""
        return self._latest_asset.release_notes

    @property
    def is_update_ready(self) -> bool:
        return self._prepared_update_dir is not None and self._prepared_update_dir.exists()

    @property
    def is_downloading(self) -> bool:
        return self._is_downloading

    def set_auto_update_enabled(self, enabled: bool) -> None:
        self._auto_update_enabled = enabled

    def check_for_updates(self, *, manual: bool = False) -> None:
        if not self._work_lock.acquire(blocking=False):
            return
        thread = threading.Thread(target=self._check_for_updates_worker, args=(manual,), daemon=True)
        thread.start()

    def download_latest_update(self) -> None:
        if self._latest_asset is None:
            self.update_error.emit("No update information is available yet.")
            return

        if not self._work_lock.acquire(blocking=False):
            return
        thread = threading.Thread(target=self._download_update_worker, args=(self._latest_asset,), daemon=True)
        thread.start()

    def prepare_restart_and_apply(self) -> bool:
        update_dir = self._prepared_update_dir
        if update_dir is None or not update_dir.exists():
            self.update_error.emit("The downloaded update could not be found.")
            return False

        current_executable = Path(sys.executable)
        current_install_dir = current_executable.parent.resolve()
        target_install_dir = local_program_install_dir().resolve()

        if not current_executable.name.lower().endswith(".exe"):
            self.update_error.emit("Updates can only be applied from a packaged Windows build.")
            return False

        if current_install_dir != target_install_dir:
            self.update_error.emit(
                "Install the app in %LOCALAPPDATA%/Programs/TurboCEditor before applying updates."
            )
            return False

        app_executable = target_install_dir / current_executable.name
        if not app_executable.exists():
            self.update_error.emit(f"Missing executable for restart: {app_executable}")
            return False

        script_path = self._create_swap_script(
            target_install_dir=target_install_dir,
            update_dir=update_dir,
            executable_path=app_executable,
        )

        creation_flags = 0
        if hasattr(subprocess, "CREATE_NEW_PROCESS_GROUP"):
            creation_flags |= subprocess.CREATE_NEW_PROCESS_GROUP
        if hasattr(subprocess, "DETACHED_PROCESS"):
            creation_flags |= subprocess.DETACHED_PROCESS

        subprocess.Popen(
            ["cmd", "/c", str(script_path)],
            close_fds=True,
            creationflags=creation_flags,
        )
        return True

    def _check_for_updates_worker(self, manual: bool) -> None:
        try:
            asset = self._fetch_latest_release_asset()
            if asset is None:
                self._latest_asset = None
                self.update_error.emit("No signed release zip asset was found in the latest GitHub release.")
                return

            self._latest_asset = asset
            if not _is_version_newer(asset.version, self._current_version):
                if manual:
                    self.no_update_available.emit()
                return

            if self._auto_update_enabled:
                self._download_update_worker(asset)
            else:
                self.update_available.emit(asset.version)
        except Exception as exc:
            self.update_error.emit(f"Update check failed: {exc}")
        finally:
            if self._work_lock.locked():
                self._work_lock.release()

    def _download_update_worker(self, asset: ReleaseAsset) -> None:
        lock_was_acquired = self._work_lock.locked()
        try:
            self._is_downloading = True
            self.update_download_started.emit(asset.version)
            updates_root = updates_dir()
            updates_root.mkdir(parents=True, exist_ok=True)
            staging_root = Path(tempfile.mkdtemp(prefix="update-", dir=str(updates_root)))
            archive_path = staging_root / asset.name
            signature_path = staging_root / asset.signature_name
            _download_file(asset.download_url, archive_path)
            _download_file(asset.signature_download_url, signature_path)
            _verify_release_signature(archive_path, signature_path)

            extract_root = staging_root / "extracted"
            extract_root.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(archive_path, "r") as zip_file:
                zip_file.extractall(extract_root)

            prepared_dir = _find_distribution_root(extract_root)
            if prepared_dir is None:
                raise RuntimeError("Downloaded update archive did not contain app files.")

            self._prepared_update_dir = prepared_dir
            self.update_downloaded.emit(asset.version)
        except Exception as exc:
            self.update_error.emit(f"Update download failed: {exc}")
        finally:
            self._is_downloading = False
            if lock_was_acquired and self._work_lock.locked():
                self._work_lock.release()

    def _fetch_latest_release_asset(self) -> ReleaseAsset | None:
        releases_url = os.environ.get("TURBOCEDITOR_RELEASES_URL", "").strip() or _DEFAULT_RELEASES_URL
        request = Request(
            releases_url,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "TurboCEditor-Updater",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )

        try:
            with urlopen(request, timeout=20) as response:
                payload = response.read().decode("utf-8")
        except HTTPError as exc:
            if exc.code == 404:
                raise RuntimeError(
                    "GitHub release endpoint returned 404. Verify repository name, release visibility, and that at least one published release exists. "
                    f"URL: {releases_url}"
                ) from exc
            raise RuntimeError(f"GitHub API request failed with HTTP {exc.code}. URL: {releases_url}") from exc
        except URLError as exc:
            raise RuntimeError(f"Unable to reach GitHub update endpoint: {releases_url}. {exc}") from exc

        data = json.loads(payload)
        tag_name = str(data.get("tag_name", "")).strip()
        version = tag_name.lstrip("vV") or "0.0.0"
        release_notes = str(data.get("body", "") or "")
        assets = data.get("assets", [])
        if not isinstance(assets, list):
            return None

        zip_assets_by_name: dict[str, str] = {}
        sig_assets_by_name: dict[str, str] = {}
        for asset in assets:
            if not isinstance(asset, dict):
                continue
            name = str(asset.get("name", ""))
            download_url = str(asset.get("browser_download_url", ""))
            if not download_url:
                continue
            lower_name = name.lower()
            if lower_name.endswith(".zip"):
                zip_assets_by_name[name] = download_url
            if lower_name.endswith(".zip.sig"):
                sig_assets_by_name[name[:-4]] = download_url

        for zip_name, zip_url in zip_assets_by_name.items():
            sig_name = f"{zip_name}.sig"
            sig_url = sig_assets_by_name.get(zip_name)
            if sig_url:
                return ReleaseAsset(
                    version=version,
                    release_notes=release_notes,
                    name=zip_name,
                    download_url=zip_url,
                    signature_name=sig_name,
                    signature_download_url=sig_url,
                )

        return None

    def _create_swap_script(self, *, target_install_dir: Path, update_dir: Path, executable_path: Path) -> Path:
        script_dir = updates_dir()
        script_dir.mkdir(parents=True, exist_ok=True)
        script_path = script_dir / "apply_update.bat"
        backup_dir = target_install_dir.with_name(f"{target_install_dir.name}_old")
        log_path = script_dir / "rollback.log"

        script = f"""@echo off
setlocal
set \"TARGET={target_install_dir}\"
set \"BACKUP={backup_dir}\"
set \"SOURCE={update_dir}\"
set \"EXE={executable_path}\"
set \"LOG={log_path}\"

echo [%DATE% %TIME%] Starting update from %SOURCE% to %TARGET% >> \"%LOG%\"
timeout /t 2 /nobreak >nul
if exist \"%BACKUP%\" rmdir /s /q \"%BACKUP%\"
if exist \"%TARGET%\" ren \"%TARGET%\" \"{backup_dir.name}\"
mkdir \"%TARGET%\"
robocopy \"%SOURCE%\" \"%TARGET%\" /E /NFL /NDL /NJH /NJS /NC /NS >nul
if errorlevel 8 goto restore
echo [%DATE% %TIME%] Update copy completed successfully. >> \"%LOG%\"
if exist \"%BACKUP%\" rmdir /s /q \"%BACKUP%\"
start \"\" \"%EXE%\"
del \"%~f0\"
exit /b 0

:restore
echo [%DATE% %TIME%] Update failed. Entering rollback. >> \"%LOG%\"
if exist \"%TARGET%\" rmdir /s /q \"%TARGET%\"
if exist \"%BACKUP%\" ren \"%BACKUP%\" \"{target_install_dir.name}\"
if exist \"%TARGET%\" start \"\" \"%EXE%\"
echo [%DATE% %TIME%] Rollback completed. >> \"%LOG%\"
exit /b 1
"""
        script_path.write_text(script, encoding="utf-8")
        return script_path


def _download_file(url: str, destination: Path) -> None:
    request = Request(
        url,
        headers={
            "Accept": "application/octet-stream",
            "User-Agent": "TurboCEditor-Updater",
        },
    )
    with urlopen(request, timeout=60) as response:
        destination.write_bytes(response.read())


def _find_distribution_root(extracted_root: Path) -> Path | None:
    items = list(extracted_root.iterdir())
    if not items:
        return None

    if len(items) == 1 and items[0].is_dir():
        return items[0]

    if any(item.suffix.lower() == ".exe" for item in items if item.is_file()):
        return extracted_root

    candidate_dirs = [item for item in items if item.is_dir()]
    if candidate_dirs:
        return candidate_dirs[0]
    return None


def _is_version_newer(latest: str, current: str) -> bool:
    return _parse_version(latest) > _parse_version(current)


def _parse_version(value: str) -> tuple[int, ...]:
    tokens: list[int] = []
    for chunk in str(value).strip().split("."):
        digits = "".join(ch for ch in chunk if ch.isdigit())
        if digits:
            tokens.append(int(digits))
        else:
            tokens.append(0)
    while len(tokens) < 3:
        tokens.append(0)
    return tuple(tokens)


def _verify_release_signature(archive_path: Path, signature_path: Path) -> None:
    public_key_b64 = os.environ.get("TURBOCEDITOR_UPDATE_PUBLIC_KEY", "").strip()
    if not public_key_b64:
        raise RuntimeError("Update verification key is not configured.")

    try:
        public_key_bytes = base64.b64decode(public_key_b64)
    except Exception as exc:
        raise RuntimeError(f"Invalid updater public key encoding: {exc}") from exc

    signature_text = signature_path.read_text(encoding="utf-8").strip()
    try:
        signature_bytes = base64.b64decode(signature_text)
    except Exception as exc:
        raise RuntimeError(f"Invalid release signature encoding: {exc}") from exc

    public_key = Ed25519PublicKey.from_public_bytes(public_key_bytes)
    payload = archive_path.read_bytes()
    try:
        public_key.verify(signature_bytes, payload)
    except InvalidSignature as exc:
        raise RuntimeError("Release signature verification failed.") from exc
