# Build the standalone Windows application.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File build_windows.ps1
#
# Optional:
#   -SkipTests   do not run the packaging smoke test first

param(
    [switch]$SkipTests
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Write-Host "KTouch Replica build" -ForegroundColor Cyan
Write-Host "Project: $root"

if (-not $SkipTests) {
    Write-Host "`nRunning import smoke test..." -ForegroundColor Cyan
    python -c "import ktouch_replica.app; print('imports OK')"
    if ($LASTEXITCODE -ne 0) {
        throw "Smoke test failed."
    }
}

Write-Host "`nBuilding with PyInstaller..." -ForegroundColor Cyan
python -m PyInstaller --clean --noconfirm KTouch.spec
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed."
}

$exe = Join-Path $root "dist\KTouch\KTouch.exe"
if (-not (Test-Path $exe)) {
    throw "Build finished but $exe was not created."
}

$size = [math]::Round((Get-ChildItem (Join-Path $root "dist\KTouch") -Recurse |
    Measure-Object -Property Length -Sum).Sum / 1MB, 1)
Write-Host "`nBuild complete: $exe" -ForegroundColor Green
Write-Host "Bundle size: $size MB" -ForegroundColor Green
