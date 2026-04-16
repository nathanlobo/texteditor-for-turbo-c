param(
    [string]$SourceDir = "dist/TurboCEditor"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $SourceDir)) {
    throw "Build output not found: $SourceDir"
}

$targetDir = Join-Path $env:LOCALAPPDATA "Programs/TurboCEditor"
$backupDir = "${targetDir}_backup"

if (Test-Path $backupDir) {
    Remove-Item -Path $backupDir -Recurse -Force
}

if (Test-Path $targetDir) {
    Rename-Item -Path $targetDir -NewName (Split-Path $backupDir -Leaf)
}

New-Item -Path $targetDir -ItemType Directory -Force | Out-Null
Copy-Item -Path (Join-Path $SourceDir "*") -Destination $targetDir -Recurse -Force

if (Test-Path $backupDir) {
    Remove-Item -Path $backupDir -Recurse -Force
}

Write-Host "Installed TurboCEditor to $targetDir"
Write-Host "Launch: $targetDir/TurboCEditor.exe"
