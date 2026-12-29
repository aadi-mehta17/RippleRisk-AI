$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$runner = Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe'
$job = Join-Path $PSScriptRoot 'Share-RippleRisk.ps1'
$action = New-ScheduledTaskAction -Execute $runner -Argument ('-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}"' -f $job) -WorkingDirectory $root
$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 2) -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'RippleRisk Public Dashboard' -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Starts the persistent isolated public dashboard and a free temporary tunnel after Windows sign-in. Private accounts and providers are excluded.' -Force | Out-Null
Write-Output 'Public dashboard will start after Windows sign-in. Run Share-RippleRisk.ps1 to print its current link.'
