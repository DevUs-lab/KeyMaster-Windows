# Build the standalone KeyMaster Windows application.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File build_windows.ps1
#
# Optional:
#   -SkipTests   do not run the functional test suite first

param(
    [switch]$SkipTests
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Write-Host "KeyMaster Windows build" -ForegroundColor Cyan
Write-Host "Project: $root"

if (-not $SkipTests) {
    Write-Host "`nRunning functional tests..." -ForegroundColor Cyan
    python tests\test_functional.py
    if ($LASTEXITCODE -ne 0) {
        throw "Functional tests failed. Fix the failures before building a release."
    }
}

Write-Host "`nBuilding with PyInstaller..." -ForegroundColor Cyan
python -m PyInstaller --clean --noconfirm KeyMaster.spec
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed."
}

$exe = Join-Path $root "dist\KeyMaster\KeyMaster.exe"
if (-not (Test-Path $exe)) {
    throw "Build finished but $exe was not created."
}

Write-Host "`nCreating complete source archive..." -ForegroundColor Cyan
python tools\make_source_bundle.py
if ($LASTEXITCODE -ne 0) {
    throw "Source archive creation failed."
}

$size = [math]::Round((Get-ChildItem (Join-Path $root "dist\KeyMaster") -Recurse |
    Measure-Object -Property Length -Sum).Sum / 1MB, 1)
Write-Host "`nBuild complete: $exe" -ForegroundColor Green
Write-Host "Bundle size: $size MB" -ForegroundColor Green
Write-Host "Next: powershell -ExecutionPolicy Bypass -File build_installer.ps1" -ForegroundColor Green
