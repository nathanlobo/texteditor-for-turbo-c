# Build, Package, and Install

This project uses PyInstaller in onedir mode for faster startup and safer in-place updates.

## Local Build

1. Install dependencies:

```powershell
python -m pip install -r requirements.txt
python -m pip install pyinstaller
```

2. Build the application:

```powershell
pyinstaller --noconfirm --clean TurboCEditor.spec
```

3. Output folder:

```text
dist/TurboCEditor/
```

The executable is:

```text
dist/TurboCEditor/TurboCEditor.exe
```

## Install Location

For auto-updates to work, install the built folder to:

```text
%LOCALAPPDATA%/Programs/TurboCEditor
```

You can do that with:

```powershell
./scripts/install_to_localappdata.ps1
```

## Release Package

Create a zip that can be uploaded to GitHub Releases:

```powershell
Compress-Archive -Path "dist/TurboCEditor/*" -DestinationPath "TurboCEditor-win64.zip" -Force
```

## CI Release Workflow

The GitHub Actions workflow at .github/workflows/release.yml is triggered by pushing tags that start with v (example: v1.2.0).
It builds in onedir mode, zips the dist directory, signs the zip with Ed25519, and uploads both files to the GitHub Release:

- TurboCEditor-win64.zip
- TurboCEditor-win64.zip.sig

The workflow expects a GitHub secret named UPDATE_SIGNING_PRIVATE_KEY.
That secret must contain the Ed25519 private key in base64 (32-byte raw private key).

The app verifies signatures using TURBOCEDITOR_UPDATE_PUBLIC_KEY.
Set this environment variable to the matching Ed25519 public key in base64 (32-byte raw public key) before running the packaged app.

Example PowerShell for local launch:

```powershell
$env:TURBOCEDITOR_UPDATE_PUBLIC_KEY = "<base64-public-key>"
./dist/TurboCEditor/TurboCEditor.exe
```
