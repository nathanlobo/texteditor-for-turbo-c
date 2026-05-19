from __future__ import annotations

from pathlib import Path

from src.app.services.dosbox_service import DosBoxService


class _FakeProcess:
    def __init__(self) -> None:
        self.pid = 12345

    def poll(self) -> None:
        return None


def test_shortcut_safe_conf_blocks_alt_enter_and_uses_desktop_fullscreen(tmp_path: Path) -> None:
    turbo_root = tmp_path / "TurboC"
    project_root = tmp_path / "Project"
    dosbox_dir = turbo_root / "DOSBox-0.74"
    dosbox_dir.mkdir(parents=True)
    project_root.mkdir()

    (turbo_root / "mapper-2.0.map").write_text(
        "key_f1 some-binding\n"
        "key_altenter fullscreen-toggle\n"
        "key_ctrlesc exit-toggle\n"
        "key_a type-a\n",
        encoding="utf-8",
    )

    dosbox_exe = dosbox_dir / "DOSBox.exe"
    dosbox_exe.write_text("", encoding="utf-8")

    service = DosBoxService()
    conf_path = service._create_shortcut_safe_conf(str(dosbox_exe), str(turbo_root), str(project_root), fullscreen=False)

    assert conf_path is not None

    conf_text = conf_path.read_text(encoding="utf-8")
    assert "fullscreen=false" in conf_text
    assert "fullresolution=desktop" in conf_text
    assert "windowresolution=1024x768" in conf_text
    assert "output=ddraw" in conf_text

    mapper_path = project_root / "TCSAFE.MAP"
    mapper_text = mapper_path.read_text(encoding="utf-8")
    assert "key_altenter" not in mapper_text
    assert "key_ctrlesc" not in mapper_text
    assert "key_f1 some-binding" in mapper_text
    assert "key_a type-a" in mapper_text


def test_compatibility_root_creates_bgi_alias_for_nested_turbo_c4_layout(monkeypatch, tmp_path: Path) -> None:
    turbo_root = tmp_path / "TurboC4"
    project_root = tmp_path / "Project"
    layout_root = turbo_root / "TurboC4" / "TC"
    (layout_root / "BIN").mkdir(parents=True)
    (layout_root / "INCLUDE").mkdir(parents=True)
    (layout_root / "LIB").mkdir(parents=True)
    (layout_root / "BGI").mkdir(parents=True)
    (layout_root / "BIN" / "TCC.EXE").write_text("", encoding="utf-8")
    (layout_root / "BIN" / "TC.EXE").write_text("", encoding="utf-8")
    project_root.mkdir()

    service = DosBoxService()
    created_links: list[tuple[Path, Path]] = []

    def fake_create_directory_link(link_path: Path, target_path: Path) -> bool:
        created_links.append((link_path, target_path))
        return True

    monkeypatch.setattr(service, "_create_directory_link", fake_create_directory_link)

    compatibility_root = service._compatibility_root(str(turbo_root), str(project_root))

    assert compatibility_root.exists()
    assert any(link_path == turbo_root / "BGI" and target_path == layout_root / "BGI" for link_path, target_path in created_links)


def test_start_turboc_session_uses_resolved_turbo_layout_path_in_path_command(monkeypatch, tmp_path: Path) -> None:
    turbo_root = tmp_path / "TurboC4"
    project_root = tmp_path / "Project"
    layout_root = turbo_root / "TurboC4" / "TC"
    dosbox_dir = turbo_root / "DOSBox-0.74"
    (layout_root / "BIN").mkdir(parents=True)
    (layout_root / "INCLUDE").mkdir(parents=True)
    (layout_root / "LIB").mkdir(parents=True)
    (layout_root / "BGI").mkdir(parents=True)
    (layout_root / "BIN" / "TCC.EXE").write_text("", encoding="utf-8")
    (layout_root / "BIN" / "TC.EXE").write_text("", encoding="utf-8")
    dosbox_dir.mkdir(parents=True)
    project_root.mkdir()
    (dosbox_dir / "DOSBox.exe").write_text("", encoding="utf-8")

    service = DosBoxService()

    captured_commands: dict[str, list[str]] = {}

    def fake_popen(commands: list[str], **_kwargs):
        captured_commands["commands"] = commands
        return _FakeProcess()

    monkeypatch.setattr("src.app.services.dosbox_service.subprocess.Popen", fake_popen)

    result = service.start_turboc_session("", str(turbo_root), str(project_root))

    assert result.ok is True
    assert any(command == "PATH C:\\TC\\TurboC4\\TC\\BIN;%PATH%" for command in captured_commands["commands"])
