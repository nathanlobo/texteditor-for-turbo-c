from __future__ import annotations

from pathlib import Path

from src.app.domain.models import ActionResult
from src.app.services.dosbox_service import DosBoxService
from src.app.services.turboc_service import TurboCService


def test_compile_uses_tc_alias_for_turbo_c4_layout(monkeypatch, tmp_path: Path) -> None:
    turbo_root = tmp_path / "TurboC4"
    project_root = tmp_path / "project"
    source_dir = project_root / "25LEC07"
    layout_root = turbo_root / "TurboC4" / "TC"
    (layout_root / "BIN").mkdir(parents=True)
    (layout_root / "INCLUDE").mkdir(parents=True)
    (layout_root / "LIB").mkdir(parents=True)
    (layout_root / "BIN" / "TCC.EXE").write_text("", encoding="utf-8")
    (layout_root / "BIN" / "TC.EXE").write_text("", encoding="utf-8")
    source_dir.mkdir(parents=True)
    source_file = source_dir / "EXPT3A.C"
    source_file.write_text("int main(void) { return 0; }\n", encoding="utf-8")

    service = TurboCService(DosBoxService())
    captured: dict[str, list[str]] = {}

    def fake_run_dos_commands(dosbox_exe: str, turboc_root: str, build_root: str, commands: list[str]) -> ActionResult:
        captured["commands"] = commands
        build_root_path = Path(build_root)
        expected_exe = build_root_path / "25LEC07" / "EXPT3A.EXE"
        expected_exe.parent.mkdir(parents=True, exist_ok=True)
        expected_exe.write_text("fake exe", encoding="utf-8")
        (build_root_path / "TCBUILD.LOG").write_text("", encoding="cp1252")
        return ActionResult(ok=True, output="", return_code=0)

    monkeypatch.setattr(service._dosbox, "run_dos_commands", fake_run_dos_commands)

    result, _rendered = service.compile("", str(turbo_root), str(project_root), "25LEC07/EXPT3A.C")

    assert result.ok is True
    assert "cd 25LEC07" in captured["commands"]
    assert any("C:\\TC\\TurboC4\\TC\\BIN\\TCC.EXE" in command for command in captured["commands"])
    assert any("C:\\TC\\TurboC4\\TC\\INCLUDE" in command for command in captured["commands"])
    assert any("C:\\TC\\TurboC4\\TC\\LIB\\GRAPHICS.LIB" in command for command in captured["commands"])