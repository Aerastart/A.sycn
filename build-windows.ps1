$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
python -m unittest discover -p 'test_*.py' -v
if ($LASTEXITCODE -ne 0) { throw 'Unit tests failed; packaging aborted.' }
python -m PyInstaller --noconfirm --clean --onefile --windowed --name A.sync app.py
if ($LASTEXITCODE -ne 0) { throw 'Packaging failed.' }
$modules = @('runner.py','engine.py','incremental.py','policy.py','remote_index.py')
foreach ($module in $modules) {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $module) -Destination (Join-Path $PSScriptRoot 'dist') -Force
}
Write-Host 'Artifact: dist/A.sync.exe (plus script-generator runtime modules)'
