# Run on demand only. No service, task creation, private data or broker calls.
[CmdletBinding()]
param(
    [ValidateRange(1,168)] [int]$Hours = 1,
    [string]$Folder,
    [ValidateSet('gen3','gen4')] [string]$Generation = 'gen3'
)
$ErrorActionPreference = 'Stop'
$scriptName = if ($Generation -eq 'gen4') { 'gen4_watch.py' } else { 'gen3.py' }
if (-not $Folder) {
    $run = if ($Generation -eq 'gen4') { 'ev-v1' } else { 'meta-v1' }
    $Folder = Join-Path $PSScriptRoot "../quantlab-results/$run"
}
$program = Join-Path $PSScriptRoot $scriptName
$ledger = Join-Path $Folder 'paper.sqlite3'
for ($i = 0; $i -lt $Hours; $i++) {
    if ($i -gt 0) {
        # One observation per new hour; do not recreate missed timestamps after suspension.
        $now = [DateTime]::UtcNow
        $next = $now.Date.AddHours($now.Hour + 1).AddMinutes(3)
        Start-Sleep -Seconds ([Math]::Ceiling(($next - $now).TotalSeconds))
    }
    & python -B $program --out $Folder --observe $ledger
    if ($LASTEXITCODE -ne 0) { throw 'Observação interrompida. Verifique a hora, a fonte de preços e a integridade do diário.' }
}
