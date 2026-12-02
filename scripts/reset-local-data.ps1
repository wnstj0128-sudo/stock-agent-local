param([switch]$Force)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
if (-not $Force) {
    $answer = Read-Host 'Stock Agent Lab의 로컬 DB와 Parquet 데이터를 삭제합니다. RESET을 입력하세요'
    if ($answer -ne 'RESET') { Write-Host '취소했습니다.'; exit 0 }
}
$targets = @((Join-Path $Root 'data\stock_agent.db'), (Join-Path $Root 'data\raw\candles'), (Join-Path $Root 'data\features\technical_features.parquet'))
foreach ($target in $targets) {
    $resolvedRoot = [IO.Path]::GetFullPath($Root)
    $full = [IO.Path]::GetFullPath($target)
    if (-not $full.StartsWith($resolvedRoot, [StringComparison]::OrdinalIgnoreCase)) { throw "Unsafe target: $full" }
    if (Test-Path -LiteralPath $full) { Remove-Item -LiteralPath $full -Recurse -Force }
}
Write-Host '로컬 데이터가 삭제되었습니다. Git 소스와 .env는 유지했습니다.' -ForegroundColor Yellow

