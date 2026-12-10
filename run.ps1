$ErrorActionPreference = 'Stop'
$projectPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $projectPython)) { throw 'Read docs/RECREATE.md and set up .venv first.' }
& $projectPython (Join-Path $PSScriptRoot 'tools\launch.py') scrape
if ($LASTEXITCODE -ne 0) { throw 'Scraper failed.' }
