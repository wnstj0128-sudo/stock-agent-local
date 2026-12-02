$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path (Join-Path $Root '.env'))) { Copy-Item (Join-Path $Root '.env.example') (Join-Path $Root '.env') }
Push-Location (Join-Path $Root 'backend')
try {
    py -3.12 -m venv .venv
    & .\.venv\Scripts\python.exe -m pip install --upgrade pip
    & .\.venv\Scripts\python.exe -m pip install -e '.[dev]'
} finally { Pop-Location }
Push-Location (Join-Path $Root 'frontend')
try { npm install } finally { Pop-Location }
Write-Host 'Setup complete. Review .env, then run scripts\run-all.ps1.' -ForegroundColor Green

