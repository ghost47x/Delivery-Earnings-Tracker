# Build a Windows executable after the regression suite passes.
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    py -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw "Tests failed; build stopped." }

    py -m PyInstaller --noconfirm --onefile --windowed --name DeliveryEarningsTracker desktop_release.py
    if ($LASTEXITCODE -ne 0) { throw "Packaging failed. Check that PyInstaller is installed." }

    $exe = Join-Path $PSScriptRoot "dist\DeliveryEarningsTracker.exe"
    if (-not (Test-Path $exe)) { throw "Expected executable was not generated." }
    Write-Host "Build complete: $exe"
    Write-Host "Try demo mode: .\dist\DeliveryEarningsTracker.exe --demo"
}
finally {
    Pop-Location
}
