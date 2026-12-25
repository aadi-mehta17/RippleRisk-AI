$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$job = Join-Path $PSScriptRoot 'Invoke-RippleRiskDaily.ps1'
$zone = [System.TimeZoneInfo]::FindSystemTimeZoneById('India Standard Time')
$evening = [DateTime]::SpecifyKind([DateTime]::Today.AddHours(19).AddMinutes(25), 'Unspecified')
$localTime = [System.TimeZoneInfo]::ConvertTime($evening, $zone, [System.TimeZoneInfo]::Local)
$action = New-ScheduledTaskAction -Execute (Get-Command pwsh.exe).Source -Argument ('-NoProfile -NonInteractive -WindowStyle Hidden -File "{0}"' -f $job) -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Daily -At $localTime
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 35)
Register-ScheduledTask -TaskName 'RippleRisk Daily Market Refresh' -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Refreshes saved exchange data and emails opted-in alerts only after both same-day closes are present.' -Force
Get-ScheduledTaskInfo -TaskName 'RippleRisk Daily Market Refresh' | Select-Object NextRunTime,LastTaskResult
