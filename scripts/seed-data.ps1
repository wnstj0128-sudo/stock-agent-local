$ErrorActionPreference = 'Stop'
$response = Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8100/api/v1/market-data/seed'
$response | ConvertTo-Json

