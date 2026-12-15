$ErrorActionPreference = 'Stop'
$report = Join-Path $PSScriptRoot 'report.py'
$output = Join-Path $PSScriptRoot '..\..\quantlab-results\BTC-30-dias.html'
python -B $report $output
if ($LASTEXITCODE) { throw "Falha ao atualizar a leitura da VPS." }
Invoke-Item -LiteralPath $output
