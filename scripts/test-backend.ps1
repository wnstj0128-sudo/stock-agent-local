$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Push-Location (Join-Path $Root 'backend')
try { & .\.venv\Scripts\python.exe -m pytest } finally { Pop-Location }

