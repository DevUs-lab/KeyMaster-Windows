# Build the per-user KeyMaster Windows installer.
#
# Prerequisites:
#   - Run build_windows.ps1 first (or use -Build)
#   - Inno Setup 6 or 7 installed
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File build_installer.ps1
#   powershell -ExecutionPolicy Bypass -File build_installer.ps1 -Build
#
# The installer never requests administrator rights.  It installs under
# %LOCALAPPDATA%\Programs\KeyMaster for the current user.

param(
    [switch]$Build
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

if ($Build) {
    & (Join-Path $root "build_windows.ps1")
    if ($LASTEXITCODE -ne 0) {
        throw "Application build failed."
    }
}

$exe = Join-Path $root "dist\KeyMaster\KeyMaster.exe"
if (-not (Test-Path $exe)) {
    throw "Application build not found. Run build_windows.ps1 first."
}

$version = (Select-String -Path (Join-Path $root "keymaster\__init__.py") `
    -Pattern '^__version__ = "([^"]+)"' | Select-Object -First 1).Matches.Groups[1].Value
if (-not $version) {
    throw "Could not read the application version."
}

$sourceZip = Join-Path $root "dist\KeyMaster-$version-source.zip"
if (-not (Test-Path $sourceZip)) {
    Write-Host "Creating complete source archive..." -ForegroundColor Cyan
    python tools\make_source_bundle.py
    if ($LASTEXITCODE -ne 0) {
        throw "Source archive creation failed."
    }
}

$iscc = $env:ISCC_PATH
if (-not $iscc) {
    $candidates = @(
        "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
    )
    $iscc = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $iscc) {
    throw "Inno Setup compiler not found. Set ISCC_PATH to ISCC.exe."
}

Write-Host "`nCompiling installer with $iscc" -ForegroundColor Cyan
& $iscc (Join-Path $root "installer\KeyMaster.iss")
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup compilation failed."
}

$installer = Join-Path $root "dist\installer\KeyMaster-$version-Setup.exe"
if (-not (Test-Path $installer)) {
    throw "Installer compilation finished but $installer was not created."
}

$size = [math]::Round((Get-Item $installer).Length / 1MB, 1)
Write-Host "`nInstaller complete: $installer" -ForegroundColor Green
Write-Host "Installer size: $size MB" -ForegroundColor Green
