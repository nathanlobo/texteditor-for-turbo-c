# Turbo C Editor

![C++ file icon preview](_cpp_icon_preview2.png)

Turbo C Editor is an open-source Windows desktop IDE wrapper for the legacy Turbo C++ and DOSBox setups still used in university computer science labs. Students can edit C and C++ in a modern PySide6 window, then compile and run their assignments with the lab's existing Borland toolchain.

![Turbo C Editor in dark mode with a C program open and the project explorer visible](docs/editor-preview.png)

## What it handles

- **Zero-clutter shadow builds.** [TurboCService](src/app/services/turboc_service.py) syncs project files into a shadow directory under the Turbo C installation, at `_build/<SHA1>`. The key is the first eight uppercase hexadecimal characters of the SHA-1 of the resolved project path. Compilation writes into the shadow copy, and the service moves existing artifacts such as `.exe`, `.obj`, `.map`, `.tds`, and `TCBUILD.LOG` out of source folders when possible.
- **DOSBox compatibility and shortcut handling.** [DosBoxService](src/app/services/dosbox_service.py) creates short DOS-visible aliases using symlinks or Windows directory junctions (`mklink /J`). The compiler command links the installation's `GRAPHICS.LIB` and uses DOS-friendly paths and an 8.3 log name. When a supported mapper file is present, the program runner generates `TCSAFE.CONF` and `TCSAFE.MAP` to suppress mappings for disruptive key combinations such as `Alt+Enter` and `Ctrl+Esc`.
- **Structured compiler diagnostics.** [diagnostics_parser.py](src/app/services/diagnostics_parser.py) parses `TCC.EXE` output into `[ERROR]`, `[WARNING]`, and `[INFO]` entries. The output panel shows file names and line numbers when the compiler provides them, alongside the raw output.
- **Modern editor controls.** [CFamilySyntaxHighlighter](src/app/ui/syntax_highlighter.py) highlights C and C++. The editor provides smart auto-indentation, VS Code–inspired Dark and Light themes, UI zoom with `Ctrl++` and `Ctrl+-` (`Ctrl+0` resets it), and auto-save. PyInstaller can package the editor as a standalone Windows app.

## Run from source

Use Windows and Python 3.11 or newer (CI tests Python 3.13). For compilation, provide a Turbo C++ installation containing `BIN\TCC.EXE`, `INCLUDE`, and `LIB\GRAPHICS.LIB`, plus `DOSBox.exe` somewhere under the Turbo C root. The editor checks common locations such as `DOSBox-0.74\DOSBox.exe` before searching that root.

```powershell
git clone https://github.com/nathanlobo/texteditor-for-turbo-c.git
cd texteditor-for-turbo-c
pip install -r requirements.txt
python -m src.app.main
```

1. Set the **Turbo C root** and **Project directory** in the startup prompt or Settings. Choose a writable Turbo C installation and keep the source project in a separate folder.
2. Open a `.c` or `.cpp` file. Use DOS 8.3-compatible names for the source and any project subfolders passed to the compiler. The current build command expects the Turbo C root folder name to match its DOS alias, `TC` or `TURBOC3`.
3. Press `Ctrl+Shift+B` to compile or `F5` to compile and run. Check the output panel for the compiler results.

## Build the Windows executable

Follow [CREATE_EXE.md](CREATE_EXE.md) to generate `dist/Turbo C Editor/Turbo C Editor.exe`. Distribute the full `dist/Turbo C Editor/` folder so the executable has its bundled runtime and assets. Set up Turbo C++ and DOSBox separately on the target machine.

## Tests and contributions

```powershell
python -m pip install pytest
python -m pytest
```

The parser tests run without a GUI or a Turbo C++ or DOSBox installation. See [CONTRIBUTING.md](CONTRIBUTING.md) for reporting issues, proposing changes, and testing the Windows workflow.

Released under the [MIT License](LICENSE). Find the project on [GitHub](https://github.com/nathanlobo/texteditor-for-turbo-c) and visit [Codinx](https://codinx.app).
