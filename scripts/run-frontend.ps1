$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Push-Location (Join-Path $Root 'frontend')
try { npm run dev -- --host 127.0.0.1 } finally { Pop-Location }

