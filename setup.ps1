param([switch]$Notebook)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    & python -c 'import sys; assert sys.version_info >= (3, 11), "Python 3.11+ is required by this setup"'
    if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.11+ before setup.' }
    $projectPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $projectPython)) {
        & python -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Environment creation failed.' }
    }
    $requirements = if ($Notebook) { 'requirements-notebook.txt' } else { 'requirements.txt' }
    & $projectPython -m pip install -r $requirements
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    & $projectPython -m playwright install chromium
    if ($LASTEXITCODE -ne 0) { throw 'Chromium installation failed.' }
    Write-Host 'Environment ready. No scraper or notebook cell has been run.'
}
finally { Pop-Location }
