$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$RunDir = Join-Path $Root '.run'
New-Item -ItemType Directory -Path $RunDir -Force | Out-Null
$Backend = Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',(Join-Path $PSScriptRoot 'run-backend.ps1') -WindowStyle Hidden -PassThru
$Frontend = Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',(Join-Path $PSScriptRoot 'run-frontend.ps1') -WindowStyle Hidden -PassThru
Set-Content (Join-Path $RunDir 'backend.pid') $Backend.Id
Set-Content (Join-Path $RunDir 'frontend.pid') $Frontend.Id
Write-Host "Stock Agent Lab started: http://127.0.0.1:5173 (API: http://127.0.0.1:8100/docs)" -ForegroundColor Green

