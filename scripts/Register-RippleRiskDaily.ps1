$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$job = Join-Path $PSScriptRoot 'Invoke-RippleRiskDaily.ps1'
$zone = [System.TimeZoneInfo]::FindSystemTimeZoneById('India Standard Time')
$cloud = Test-Path -LiteralPath (Join-Path $root '.local/cloud-maintenance.enabled')
$eveningTime = if ($cloud) { [DateTime]::Today.AddHours(20).AddMinutes(45) } else { [DateTime]::Today.AddHours(19).AddMinutes(25) }
$evening = [DateTime]::SpecifyKind($eveningTime, 'Unspecified')
$localTime = [System.TimeZoneInfo]::ConvertTime($evening, $zone, [System.TimeZoneInfo]::Local)
$runner = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
if (!(Test-Path -LiteralPath $runner)) { $runner = (Get-Process -Id $PID).Path }
$action = New-ScheduledTaskAction -Execute $runner -Argument ('-NoProfile -NonInteractive -WindowStyle Hidden -File "{0}"' -f $job) -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Daily -At $localTime
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 35) -RestartCount 2 -RestartInterval (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskName 'RippleRisk Daily Market Refresh' -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Refreshes exchange data, retries unresolved dependencies, verifies backups and synchronizes generated GitHub maintenance results.' -Force
Get-ScheduledTaskInfo -TaskName 'RippleRisk Daily Market Refresh' | Select-Object NextRunTime,LastTaskResult
