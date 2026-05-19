from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from src.app.domain.models import ActionResult
from src.app.services.dosbox_service import DosBoxService
from src.app.services.turboc_service import TurboCService
from src.app.ui.main_window import MainWindow


def test_source_argument_for_build_uses_basename_for_external_files(tmp_path: Path) -> None:
    project_root = tmp_path / "project"
    external_root = tmp_path / "external"
    project_root.mkdir()
    external_root.mkdir()

    source_file = external_root / "EXPT1.C"
    source_file.write_text("int main(void) { return 0; }\n", encoding="utf-8")

    fake_window = SimpleNamespace(_settings=SimpleNamespace(project_root=str(project_root)))

    assert MainWindow._source_argument_for_build(fake_window, source_file) == "EXPT1.C"


def test_source_argument_for_build_uses_relative_path_for_project_files(tmp_path: Path) -> None:
    project_root = tmp_path / "project"
    source_dir = project_root / "25LEC07"
    project_root.mkdir()
    source_dir.mkdir()

    source_file = source_dir / "EXPT3A.C"
    source_file.write_text("int main(void) { return 0; }\n", encoding="utf-8")

    fake_window = SimpleNamespace(_settings=SimpleNamespace(project_root=str(project_root)))

    assert MainWindow._source_argument_for_build(fake_window, source_file) == "25LEC07\\EXPT3A.C"


def test_prompt_for_missing_startup_paths_skips_when_turbo_root_is_saved() -> None:
    fake_window = SimpleNamespace(
        _startup_prompt_shown=False,
        _settings=SimpleNamespace(turboc_root="C:/TurboC", project_root="C:/MissingProject"),
    )

    def fake_is_valid_directory(path_text: str) -> bool:
        return path_text == "C:/TurboC"

    fake_window._is_valid_directory = fake_is_valid_directory

    MainWindow._prompt_for_missing_startup_paths(fake_window)

    assert fake_window._startup_prompt_shown is False


def test_compile_stages_external_source_file_into_build_root(monkeypatch, tmp_path: Path) -> None:
    turbo_root = tmp_path / "TurboC4"
    project_root = tmp_path / "project"
    external_root = tmp_path / "external"
    layout_root = turbo_root / "TurboC4" / "TC"
    (layout_root / "BIN").mkdir(parents=True)
    (layout_root / "INCLUDE").mkdir(parents=True)
    (layout_root / "LIB").mkdir(parents=True)
    (layout_root / "BIN" / "TCC.EXE").write_text("", encoding="utf-8")
    (layout_root / "BIN" / "TC.EXE").write_text("", encoding="utf-8")
    project_root.mkdir()
    external_root.mkdir()

    source_file = external_root / "EXPT1.C"
    source_file.write_text("int main(void) { return 0; }\n", encoding="utf-8")

    service = TurboCService(DosBoxService())
    captured: dict[str, list[str]] = {}

    def fake_run_dos_commands(dosbox_exe: str, turboc_root: str, build_root: str, commands: list[str]) -> ActionResult:
        captured["commands"] = commands
        build_root_path = Path(build_root)
        expected_source = build_root_path / "EXPT1.C"
        expected_source.parent.mkdir(parents=True, exist_ok=True)
        expected_source.write_text(source_file.read_text(encoding="utf-8"), encoding="utf-8")
        (build_root_path / "EXPT1.EXE").write_text("fake exe", encoding="utf-8")
        (build_root_path / "TCBUILD.LOG").write_text("", encoding="cp1252")
        return ActionResult(ok=True, output="", return_code=0)

    monkeypatch.setattr(service._dosbox, "run_dos_commands", fake_run_dos_commands)

    result, _rendered = service.compile("", str(turbo_root), str(project_root), str(source_file))

    assert result.ok is True
    assert "cd" not in " ".join(captured["commands"])
    assert any("EXPT1.C" in command for command in captured["commands"])
    assert (service._build_root(str(turbo_root), str(project_root)) / "EXPT1.C").exists()