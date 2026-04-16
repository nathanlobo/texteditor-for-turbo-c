# Testing Guide

This guide helps you validate the app after the recent settings migration, updater, UI, and crash-handling work.

## 1. Quick Final Verification (Recommended Every Time)

Run from project root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
```

Expected result:
- All tests pass.
- No traceback is printed.

## 2. Static Diagnostics Check in VS Code

- Open the Problems panel.
- Ensure there are no errors in `src` or `tests`.

## 3. Launch Check (Manual)

```powershell
python -m src.app.main
```

Validate:
- App opens.
- Existing project and Turbo C paths load from settings.
- No startup crash dialog appears.

## 4. Settings Migration Test

### Setup
1. Close the app.
2. Put a legacy file at one of these old locations:
- project root: `settings.json` or `config.json`
- user home legacy folder: `.turbo_c_upgrade\settings.json`

### Verify
1. Launch app.
2. Confirm settings are loaded.
3. Confirm migrated settings now exist at AppData:
- `%APPDATA%\TurboCEditor\settings.json`
4. Confirm legacy file is removed.

## 5. Update System Test Matrix

## 5.1 Auto-update ON (silent download path)

Preconditions:
- `auto_update` is enabled in app settings.
- A newer release exists on GitHub.
- Release has both assets:
  - `TurboCEditor-win64.zip`
  - `TurboCEditor-win64.zip.sig`
- `TURBOCEDITOR_UPDATE_PUBLIC_KEY` is set in environment.

Validate:
1. Start app.
2. Status shows download progress text while fetching update.
3. Ready indicator appears when complete.
4. Clicking the indicator opens Update Details dialog.
5. "Restart and Install Now" is visible.

## 5.2 Auto-update OFF (manual download path)

Preconditions:
- Disable `auto_update` in settings.

Validate:
1. App detects update and opens Update Details dialog.
2. "Download now" is visible.
3. After download, "Restart and Install Now" appears.
4. "Later" closes and suppresses prompt for current session.

## 5.3 Signature Verification Failure

Preconditions:
- Provide wrong `TURBOCEDITOR_UPDATE_PUBLIC_KEY`, or corrupt `.sig`.

Validate:
1. Update does not apply.
2. App does not crash.
3. Error is logged in `%APPDATA%\TurboCEditor\logs\app.log`.

## 5.4 Swap/Rollback Failure Path

Force a failure scenario during swap (for example by blocking file operations with permissions).

Validate:
1. Update script attempts rollback.
2. `rollback.log` is created/updated in `%APPDATA%\TurboCEditor\updates`.
3. App remains recoverable.

## 6. Unsaved Work Safety Check

1. Open or create a file.
2. Make unsaved edits.
3. Trigger "Restart and Install Now" from Update Details.
4. Verify prompt asks to Save/Discard/Cancel.
5. Cancel keeps app open.

## 7. Crash/Error Handling Validation

## 7.1 Nonfatal UI Action Error

Goal:
- Confirm guarded action handling shows user-safe message and logs details.

Method:
- Temporarily inject a deliberate exception in one action callback.

Expected:
- App does not terminate abruptly.
- User sees a controlled error dialog.
- Stack trace appears in `%APPDATA%\TurboCEditor\logs\app.log`.

## 7.2 Unhandled Exception Logging

Goal:
- Confirm global exception hooks log crash context.

Method:
- Run a small script in app context that raises an unhandled exception.

Expected:
- Exception details are written to app log.
- Fatal path shows restart/close guidance.

## 7.3 Native Fault Dump

Goal:
- Confirm fault handler output file exists.

Expected:
- Crash details are written to `%APPDATA%\TurboCEditor\logs\crash.log`.

## 8. Release Pipeline Checklist (Before Publishing)

1. Tag release with `v*` format.
2. Ensure GitHub secret exists:
- `UPDATE_SIGNING_PRIVATE_KEY`
3. Confirm workflow artifacts include:
- `TurboCEditor-win64.zip`
- `TurboCEditor-win64.zip.sig`
4. Download release assets and perform a local signature-verified update test.

## 9. Suggested Ongoing Routine

For each update build:
1. Run quick verification section.
2. Perform one auto-update ON run.
3. Perform one auto-update OFF run.
4. Check logs folder for unexpected errors.
5. Validate release assets and signature presence on GitHub.
