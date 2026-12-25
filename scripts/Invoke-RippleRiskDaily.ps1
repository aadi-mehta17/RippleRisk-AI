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
& $python -m src.refresh *>> $log
if ($LASTEXITCODE -ne 0) {
    throw "Market refresh did not succeed. See $log."
}
$coverage = Get-Content (Join-Path $root 'data/coverage.json') -Raw | ConvertFrom-Json
& $python -m src.backup --weekly *>> $log
if ($LASTEXITCODE -ne 0) {
    Add-Content -LiteralPath $log -Value 'The rolling weekly backup did not finish. Existing verified backups are retained.'
}
$session = $now.ToString('yyyy-MM-dd')
if ($coverage.venue_end.NSE -ne $session -or $coverage.venue_end.BSE -ne $session) {
    Add-Content -LiteralPath $log -Value 'Both same-day closes are required for the market quote audit and automated alert delivery.'
    return
}
if ($now.DayOfWeek -eq 'Monday') {
    & $python -m src.bse_sectors --limit 10 *>> $log
    if ($LASTEXITCODE -ne 0) {
        Add-Content -LiteralPath $log -Value 'BSE sector review is waiting for source availability. Existing verified records are retained.'
    }
}
& $python -m checks.frozen_review --refresh-adjusted *>> $log
if ($LASTEXITCODE -ne 0) {
    Add-Content -LiteralPath $log -Value 'Frozen research evaluation is waiting for verified adjusted outcomes. The prior result is retained.'
}
if ($env:RR_KOTAK_ACCESS_TOKEN) {
    & $python -m src.kotak_coverage *>> $log
    if ($LASTEXITCODE -ne 0) {
        Add-Content -LiteralPath $log -Value 'Kotak quote coverage audit did not finish. The last complete audit is retained.'
    }
}
$send = $env:RR_SMTP_HOST -and $env:RR_SMTP_SENDER
if ($send) { & $python -m src.email_alerts --send *>> $log }
else { & $python -m src.email_alerts *>> $log }
exit $LASTEXITCODE
