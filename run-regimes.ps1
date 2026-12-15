# PowerShell 7; local data only. Start from the repository or pass absolute paths.
[CmdletBinding()]
param(
    [string]$Data = (Join-Path $PSScriptRoot '../oracle-backtest-data'),
    [string]$Out = (Join-Path $PSScriptRoot '../quantlab-results'),
    [string]$BtcAstra,
    [switch]$ReportOnly
)
$ErrorActionPreference = 'Stop'
$pairArgs = @()
$cases = @(
    @{ Name='btc'; Symbol='BTCUSD'; Start='2026-10-13'; Split='2026-10-21'; End='2026-10-29'; Bundle='deriv-mt5-2026-sep.json.gz' },
    @{ Name='gold'; Symbol='XAUUSD'; Start='2026-09-07'; Split='2026-09-18'; End='2026-10-01'; Bundle='deriv-mt5-2026-sep.json.gz' },
    @{ Name='v75'; Symbol='Volatility 75 Index'; Start='2026-11-27'; Split='2026-12-01'; End='2026-12-04'; Bundle='sinteticos-2026-11/deriv.json.gz' }
)
foreach ($case in $cases) {
    $train = Join-Path $Out ('regime-' + $case.Name + '-train')
    $test = Join-Path $Out ('regime-' + $case.Name + '-test')
    $reference = Join-Path $train 'results.json'
    $pairArgs += @('--pair', $reference, (Join-Path $test 'results.json'))
    if ($ReportOnly) { continue }
    $common = @('-B',(Join-Path $PSScriptRoot 'quant.py'),'replay','--symbol',$case.Symbol,'--bundle',(Join-Path $Data $case.Bundle))
    if ($case.Name -eq 'btc') { $common += @('--btc-bars',(Join-Path $Data 'deriv-mt5-btc-2026-oct.json.gz')) }
    & python @common --regimes --start $case.Start --end $case.Split --out $train
    if ($LASTEXITCODE -ne 0) { throw "Falhou a seleção de $($case.Symbol)." }
    & python @common --regime-from $reference --start $case.Split --end $case.End --out $test
    if ($LASTEXITCODE -ne 0) { throw "Falhou a validação de $($case.Symbol)." }
}
if ($BtcAstra) { $pairArgs += @('--btc-astra', $BtcAstra) }
& python -B (Join-Path $PSScriptRoot 'risk_report.py') @pairArgs --out (Join-Path $Out 'risk')
if ($LASTEXITCODE -ne 0) { throw 'Relatório não concluído. Verifique as entradas.' }
Write-Output (Join-Path $Out 'risk/risk.html')
