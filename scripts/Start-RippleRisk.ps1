param([switch]$Restart)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'ProviderSettings.ps1')
Import-RippleRiskProviderEnvironment -Names RR_OLLAMA_MODEL
Set-Location -LiteralPath $root
$listener = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue
if ($listener) {
    $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
    if ($processInfo.CommandLine -notmatch 'uvicorn\s+src\.web:app.*5173') {
        throw 'Port 5173 is in use by another program.'
    }
    if (!$Restart) {
        Write-Output 'RippleRisk is already running at http://127.0.0.1:5173/.'
        return
    }
    Stop-Process -Id $processInfo.ProcessId
}
$python = Join-Path $root '.venv/Scripts/python.exe'
$logs = Join-Path $root '.local'
New-Item -Path $logs -ItemType Directory -Force | Out-Null
if (Test-Path -LiteralPath (Join-Path $logs 'cloud-maintenance.enabled')) {
    $savedPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & $python -m src.maintenance_sync --pull-cloud *>> (Join-Path $logs 'cloud-startup-sync.log')
    } finally {
        $ErrorActionPreference = $savedPreference
    }
}

if ($env:RR_OLLAMA_MODEL) {
    $portable = Join-Path $root '.local/ollama-v0.40.25/ollama.exe'
    $ollama = if (Test-Path -LiteralPath $portable) { $portable } else { (Get-Command ollama -ErrorAction SilentlyContinue).Source }
    if ($ollama -and !(Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue)) {
        $env:OLLAMA_HOST = '127.0.0.1:11434'
        $env:OLLAMA_MODELS = Join-Path $logs 'ollama-models'
        $env:OLLAMA_NO_CLOUD = '1'
        Start-Process -FilePath $ollama -ArgumentList 'serve' -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardError (Join-Path $logs 'ollama-server.log') -RedirectStandardOutput (Join-Path $logs 'ollama-server-out.log')
    }
}
Import-RippleRiskProviderEnvironment
Start-Process -FilePath $python -ArgumentList '-m','uvicorn','src.web:app','--host','127.0.0.1','--port','5173','--no-access-log' -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardError (Join-Path $logs 'provider-server.log') -RedirectStandardOutput (Join-Path $logs 'provider-server-out.log')
Write-Output 'Starting RippleRisk at http://127.0.0.1:5173/.'

