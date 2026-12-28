param([switch]$DryRun)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'ProviderSettings.ps1')
Import-RippleRiskProviderEnvironment
Set-Location -LiteralPath $root
$python = Join-Path $root '.venv/Scripts/python.exe'
if ($DryRun) {
    & $python -m src.email_alerts
    exit $LASTEXITCODE
}
$now = [System.TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTimeOffset]::Now, 'India Standard Time')
if ($now.DayOfWeek -in 'Saturday','Sunday' -or $now.Hour -lt 19) {
    Write-Output 'Refresh skipped outside the weekday post-close window.'
    return
}
$log = Join-Path $root ('.local/daily-job-{0}.log' -f $now.ToString('yyyy-MM-dd'))
New-Item -ItemType Directory -Path (Split-Path -Parent $log) -Force | Out-Null

function Invoke-RippleRiskStep {
    param([string[]]$Arguments)
    $ErrorActionPreference = 'Continue'
    & $python @Arguments *>> $log
    return $LASTEXITCODE
}
if (Test-Path -LiteralPath (Join-Path $root '.local/cloud-maintenance.enabled')) {
    $stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'src.maintenance_sync', '--pull-cloud')
    if ($stepExit -ne 0) { Add-Content -LiteralPath $log -Value 'Cloud synchronization deferred; continuing local maintenance.' }
}
if ($now.DayOfWeek -eq 'Monday') {
    $stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'src.daily', '--retry-paired')
    if ($stepExit -ne 0) {
        Add-Content -LiteralPath $log -Value 'Older one-venue archive review deferred.'
    }
    $stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'src.bse_sectors', '--limit', '10')
    if ($stepExit -ne 0) {
        Add-Content -LiteralPath $log -Value 'BSE sector review is waiting for source availability. Existing verified records are retained.'
    }
    $stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'src.calendar_refresh')
    if ($stepExit -ne 0) {
        Add-Content -LiteralPath $log -Value 'Corporate-action calendar review did not finish. Existing records are retained.'
    }
}
$stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'src.refresh')
if ($stepExit -ne 0) {
    throw "Market refresh did not succeed. See $log."
}
$coverage = Get-Content (Join-Path $root 'data/coverage.json') -Raw | ConvertFrom-Json
$stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'src.backup', '--weekly')
if ($stepExit -ne 0) {
    Add-Content -LiteralPath $log -Value 'The rolling weekly backup did not finish. Existing verified backups are retained.'
}
$session = $now.ToString('yyyy-MM-dd')
if ($coverage.venue_end.NSE -ne $session -or $coverage.venue_end.BSE -ne $session) {
    Add-Content -LiteralPath $log -Value 'Both same-day closes are required for the market quote audit and automated alert delivery.'
    $stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'src.maintenance_sync')
    # Filing discovery does not depend on both exchanges publishing today's closes.
    $stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'src.prospective_suppliers')
    if ($stepExit -eq 0) {
        $stepExit = Invoke-RippleRiskStep -Arguments @('scripts/index_supplier_documents.py')
    }
    return
}
$stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'checks.frozen_review', '--refresh-adjusted')
if ($stepExit -ne 0) {
    Add-Content -LiteralPath $log -Value 'Frozen research evaluation is waiting for verified adjusted outcomes. The prior result is retained.'
}
if ($env:RR_KOTAK_ACCESS_TOKEN) {
    $stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'src.kotak_coverage')
    if ($stepExit -ne 0) {
        Add-Content -LiteralPath $log -Value 'Kotak quote coverage audit did not finish. The last complete audit is retained.'
    }
}
$stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'src.maintenance_sync')
if ($stepExit -ne 0) {
    Add-Content -LiteralPath $log -Value 'GitHub maintenance synchronization deferred. Local verified results are retained.'
}
$stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'src.prospective_suppliers')
if ($stepExit -eq 0) {
    $stepExit = Invoke-RippleRiskStep -Arguments @('scripts/index_supplier_documents.py')
    if ($stepExit -ne 0) {
        Add-Content -LiteralPath $log -Value 'RAG filing-index refresh deferred; existing local index retained.'
    }
}
$send = $env:RR_SMTP_HOST -and $env:RR_SMTP_SENDER
if ($send) { $stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'src.email_alerts', '--send') }
else { $stepExit = Invoke-RippleRiskStep -Arguments @('-m', 'src.email_alerts') }
exit $stepExit
