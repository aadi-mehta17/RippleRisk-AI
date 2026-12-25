param([switch]$RestartDashboard)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'ProviderSettings.ps1')
Set-Location -LiteralPath $root
$local = Join-Path $root '.local'
$ollama = Join-Path $local 'ollama-v0.40.25/ollama.exe'
if (!(Test-Path -LiteralPath $ollama)) { throw 'The verified portable Ollama runtime is missing.' }

$model = 'qwen2.5:1.5b-instruct'
$env:OLLAMA_HOST = '127.0.0.1:11434'
$env:OLLAMA_MODELS = Join-Path $local 'ollama-models'
$env:OLLAMA_NO_CLOUD = '1'
$listener = Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue
if ($listener) {
    $owned = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
    if ($owned.ExecutablePath -ne $ollama) { throw 'Another service is using port 11434.' }
} else {
    Start-Process -FilePath $ollama -ArgumentList 'serve' -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardError (Join-Path $local 'ollama-server.log') -RedirectStandardOutput (Join-Path $local 'ollama-server-out.log')
}

$version = $null
for ($i = 0; $i -lt 20; $i++) {
    try { $version = Invoke-RestMethod 'http://127.0.0.1:11434/api/version' -TimeoutSec 2; break }
    catch { Start-Sleep -Seconds 1 }
}
if (!$version) { throw 'Ollama did not become available. See .local/ollama-server.log.' }
Write-Output "Ollama $($version.version) is reachable on loopback."
& $ollama pull $model
if ($LASTEXITCODE -ne 0) { throw 'The official model pull did not succeed.' }

$probe = @{
    model = $model
    stream = $false
    messages = @(@{role='user';content='In one sentence, explain what a saved closing price means.'})
    options = @{num_ctx=2048;num_predict=48}
} | ConvertTo-Json -Depth 6
$reply = Invoke-RestMethod 'http://127.0.0.1:11434/api/chat' -Method Post -ContentType 'application/json' -Body $probe -TimeoutSec 120
if (!$reply.done -or [string]::IsNullOrWhiteSpace($reply.message.content)) { throw 'The local model did not answer the verification prompt.' }

$settings = Read-RippleRiskSettings
$settings.RR_OLLAMA_MODEL = ConvertTo-SecureString -String $model -AsPlainText -Force
$temp = "$script:ProviderPath.$PID.tmp"
$settings | Export-Clixml -LiteralPath $temp
Move-Item -LiteralPath $temp -Destination $script:ProviderPath -Force
Write-Output 'Local inference passed. The verified model is recorded in the private provider settings.'
if ($RestartDashboard) { & (Join-Path $PSScriptRoot 'Start-RippleRisk.ps1') -Restart }

