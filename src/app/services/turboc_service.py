from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from ..domain.models import ActionResult
from ..domain.models import Diagnostic, Severity
from .diagnostics_parser import parse_diagnostics
from .dosbox_service import DosBoxService


class TurboCService:
    def __init__(self, dosbox_service: DosBoxService) -> None:
        self._dosbox = dosbox_service

    def _resolve_turbo_layout_root(self, turboc_root: str) -> Path | None:
        turbo_path = Path(turboc_root).resolve()
        if not turbo_path.exists() or not turbo_path.is_dir():
            return None

        candidate_roots = [turbo_path]
        candidate_roots.extend(child for child in turbo_path.iterdir() if child.is_dir())

        def looks_like_layout(layout_root: Path) -> bool:
            bin_dir = layout_root / "BIN"
            return (
                bin_dir.is_dir()
                and (bin_dir / "TCC.EXE").is_file()
                and (bin_dir / "TC.EXE").is_file()
                and (layout_root / "INCLUDE").is_dir()
                and (layout_root / "LIB").is_dir()
            )

        for candidate in candidate_roots:
            if looks_like_layout(candidate):
                return candidate

        for tcc_path in turbo_path.rglob("TCC.EXE"):
            if not tcc_path.is_file():
                continue
            layout_root = tcc_path.parent.parent
            if layout_root.exists() and looks_like_layout(layout_root):
                return layout_root

        for tc_path in turbo_path.rglob("TC.EXE"):
            if not tc_path.is_file():
                continue
            layout_root = tc_path.parent.parent
            if layout_root.exists() and (layout_root / "BIN" / "TCC.EXE").is_file():
                return layout_root

        return None

    def _dos_turbo_layout_root(self, turboc_root: str, layout_root: Path) -> str:
        selected_root = Path(turboc_root).resolve()
        try:
            relative_layout = layout_root.resolve().relative_to(selected_root)
        except ValueError:
            relative_layout = Path()

        if not relative_layout.parts:
            return "C:\\TC"

        return f"C:\\TC\\{relative_layout.as_posix().replace('/', '\\')}"

    def _build_key(self, project_root: str) -> str:
        resolved_project = Path(project_root).resolve()
        return hashlib.sha1(str(resolved_project).encode("utf-8")).hexdigest()[:8].upper()

    def _build_root(self, turboc_root: str, project_root: str) -> Path:
        turbo_path = Path(turboc_root).resolve()
        return turbo_path / "_build" / self._build_key(project_root)

    def _sync_project_to_build_root(self, project_root: Path, build_root: Path) -> None:
        build_root.parent.mkdir(parents=True, exist_ok=True)
        build_root.mkdir(parents=True, exist_ok=True)
        shutil.copytree(
            project_root,
            build_root,
            ignore=shutil.ignore_patterns(
                ".git",
                ".venv",
                "__pycache__",
                ".mypy_cache",
                ".pytest_cache",
                "build",
                "dist",
                "*.pyc",
                "*.pyo",
                "*.obj",
                "*.exe",
                "*.map",
                "*.log",
                "*.conf",
                "TCBUILD.LOG",
                "TCSAFE.*",
            ),
            dirs_exist_ok=True,
        )

    def _relocate_generated_artifacts(self, project_root: Path, build_root: Path) -> None:
        ignored_dirs = {".git", ".venv", "__pycache__", ".mypy_cache", ".pytest_cache", "build", "dist", "_build"}
        generated_suffixes = {".exe", ".obj", ".map", ".conf", ".tds", ".bak"}

        for file_path in project_root.rglob("*"):
            if not file_path.is_file():
                continue

            relative_path = file_path.relative_to(project_root)
            if any(part in ignored_dirs for part in relative_path.parts):
                continue

            file_name = file_path.name.lower()
            if file_name == "tcbuild.log" or file_name.startswith("tcsafe.") or file_path.suffix.lower() in generated_suffixes:
                destination = build_root / relative_path
                destination.parent.mkdir(parents=True, exist_ok=True)
                try:
                    if destination.exists():
                        destination.unlink()
                    shutil.move(str(file_path), str(destination))
                except OSError:
                    # If the build artifact is in use by another process, keep going.
                    continue

    def _stage_source_file(self, source_path: Path, project_root: Path, build_root: Path) -> Path:
        try:
            relative_source = source_path.resolve().relative_to(project_root.resolve())
        except ValueError:
            relative_source = Path(source_path.name)

        staged_source = build_root / relative_source
        if staged_source.exists() and staged_source.is_file():
            return staged_source

        staged_source.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, staged_source)
        return staged_source

    def compile(self, dosbox_exe: str, turboc_root: str, project_root: str, source_file: str) -> tuple[ActionResult, str]:
        normalized_source = source_file.replace("/", "\\").lstrip("\\")
        if normalized_source.startswith(".\\"):
            normalized_source = normalized_source[2:]
        project_path = Path(project_root).resolve()
        source_path = Path(source_file)
        if not source_path.is_absolute():
            source_path = (project_path / source_path).resolve()
        else:
            source_path = source_path.resolve()

        if not source_path.exists() or not source_path.is_file():
            error_output = f"Source file not found: {source_path}"
            empty_result = ActionResult(ok=False, output=error_output)
            rendered = f"[FILE] {source_path}\n[DIAGNOSTICS]\n[ERROR] {error_output}\n[RAW OUTPUT]\n{error_output}"
            return empty_result, rendered

        layout_root = self._resolve_turbo_layout_root(turboc_root)
        if layout_root is None:
            error_output = "Unable to locate a valid Turbo C BIN/INCLUDE/LIB layout under the selected Turbo C root."
            empty_result = ActionResult(ok=False, output=error_output)
            rendered = f"[FILE] {source_path}\n[DIAGNOSTICS]\n[ERROR] {error_output}\n[RAW OUTPUT]\n{error_output}"
            return empty_result, rendered
        build_root = self._build_root(turboc_root, project_root)
        self._sync_project_to_build_root(project_path, build_root)
        self._relocate_generated_artifacts(project_path, build_root)
        staged_source = self._stage_source_file(source_path, project_path, build_root)

        dos_turbo_root = self._dos_turbo_layout_root(turboc_root, layout_root)
        source_dir = staged_source.relative_to(build_root).parent.as_posix().replace("/", "\\")
        source_filename = staged_source.name

        # Use an 8.3 filename so DOS redirection writes exactly the expected file.
        compile_log_name = "TCBUILD.LOG"
        compile_log_path = build_root / compile_log_name
        real_file_path = source_path
        expected_executable = staged_source.with_suffix(".EXE")

        commands = [
            "d:",
            # Set PATH to include BIN so tlink.exe can be found during linking.
            f"PATH {dos_turbo_root}\\BIN;%PATH%",
        ]

        if source_dir not in {"", "."}:
            commands.append(f"cd {source_dir}")
            compile_source = source_filename
            log_redirect = f"..\\{compile_log_name}"
        else:
            compile_source = source_filename
            log_redirect = compile_log_name

        commands.append(
            f"{dos_turbo_root}\\BIN\\TCC.EXE -I{dos_turbo_root}\\INCLUDE -L{dos_turbo_root}\\LIB {compile_source} {dos_turbo_root}\\LIB\\GRAPHICS.LIB > d:\\{log_redirect}"
        )
        result = self._dosbox.run_dos_commands(dosbox_exe, turboc_root, str(build_root), commands)

        output_parts: list[str] = []
        if result.output.strip():
            output_parts.append(result.output.strip())

        if compile_log_path.exists():
            try:
                file_output = compile_log_path.read_text(encoding="cp1252", errors="replace").strip()
                if file_output:
                    output_parts.append(file_output)
            except OSError:
                pass

        output_text = "\n".join(part for part in output_parts if part).strip() or result.output

        diagnostics = parse_diagnostics(output_text)
        if not expected_executable.exists():
            diagnostics.append(
                Diagnostic(
                    severity=Severity.ERROR,
                    message=f"Expected DOS executable was not created: {expected_executable}",
                )
            )
        rendered_lines = [
            f"[FILE] {real_file_path}",
            "[DIAGNOSTICS]",
        ]
        rendered_lines.extend(
            f"[{d.severity.value.upper()}] "
            f"{f'{d.file}:{d.line} ' if d.file and d.line else ''}{d.message}"
            for d in diagnostics
        )
        rendered_lines.append("[RAW OUTPUT]")
        rendered_lines.append(output_text or "(no output)")
        rendered = "\n".join(rendered_lines)

        result_with_output = ActionResult(
            ok=result.ok and expected_executable.exists(),
            output=output_text,
            return_code=result.return_code,
        )
        return result_with_output, rendered

    def run_program(self, dosbox_exe: str, turboc_root: str, project_root: str, executable_name: str) -> ActionResult:
        build_root = self._build_root(turboc_root, project_root)
        if not build_root.exists():
            project_path = Path(project_root).resolve()
            self._sync_project_to_build_root(project_path, build_root)
            self._relocate_generated_artifacts(project_path, build_root)

        executable_path = Path(executable_name).with_suffix(".EXE")
        expected_executable = build_root / executable_path
        if not expected_executable.exists():
            return ActionResult(
                ok=False,
                output=f"Expected executable not found in the build folder: {expected_executable}",
            )
        relative_folder = executable_path.parent.as_posix().replace("/", "\\")
        run_commands = ["d:"]
        if relative_folder not in {"", "."}:
            run_commands.append(f'cd "{relative_folder}"')
        run_commands.append(executable_path.name)
        return self._dosbox.start_program_session(
            dosbox_exe,
            turboc_root,
            str(build_root),
            run_commands,
            fullscreen=False,
            close_on_any_key=True,
        )
