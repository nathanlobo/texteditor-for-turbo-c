# Build and Zip Commands (Windows PowerShell)

Run these commands from the project root.

## 1. Install dependencies

```powershell
python -m pip install -r requirements.txt
python -m pip install pyinstaller
```

## 2. Build executable (onedir)

```powershell
pyinstaller --noconfirm --clean TurboCEditor.spec
```

## 3. Zip the built app folder

```powershell
s
```

## Output paths

- Executable: `dist/TurboCEditor/TurboCEditor.exe`
- Zip: `TurboCEditor-win64.zip`

## One-shot command

```powershell
python -m pip install -r requirements.txt; python -m pip install pyinstaller; pyinstaller --noconfirm --clean TurboCEditor.spec; Compress-Archive -Path "dist/TurboCEditor/*" -DestinationPath "TurboCEditor-win64-new.zip" -Force
```
