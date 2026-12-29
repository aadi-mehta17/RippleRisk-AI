param([switch]$Stop)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$statePath = Join-Path $root '.local/share-state.json'
$client = Join-Path $root '.local/cloudflared/cloudflared.exe'
if (Test-Path -LiteralPath $statePath) {
    $state = Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
    if (!$Stop) {
        $existing = Get-Process -Id $state.tunnel_pid -ErrorAction SilentlyContinue
        if ($existing) { Write-Output $state.url; return }
    } else {
        foreach ($processId in @($state.tunnel_pid, $state.server_pid)) {
            $info = Get-CimInstance Win32_Process -Filter "ProcessId=$processId"
            if ($info -and ($info.ExecutablePath -eq $client -or $info.CommandLine -match 'uvicorn\s+src\.web:app.*5190')) {
                Stop-Process -Id $processId
            }
        }
        Write-Output 'Public sharing stopped. The normal local dashboard was not stopped.'
        return
    }
}
if ($Stop) { return }
if (!(Test-Path -LiteralPath $client)) { throw 'Install the verified official cloudflared client into .local/cloudflared first.' }
if (Get-NetTCPConnection -LocalPort 5190 -State Listen -ErrorAction SilentlyContinue) { throw 'Port 5190 is already in use.' }
$stamp = [Guid]::NewGuid().ToString('N')
$tunnelLog = Join-Path $root ".local/share-tunnel-$stamp.log"
$tunnelOut = Join-Path $root ".local/share-tunnel-$stamp-out.log"
# Publish only a fresh archive of the public source repository. Never copy
# account databases, backups, provider settings, logs or personal portfolios.
$cleanRoot = Join-Path $root ".local/public-share-$stamp"
$archive = Join-Path $root ".local/public-share-$stamp.zip"
& git -C $root archive --format=zip "--output=$archive" HEAD
if ($LASTEXITCODE -ne 0) { throw 'Public source archive failed.' }
Expand-Archive -LiteralPath $archive -DestinationPath $cleanRoot
Copy-Item -LiteralPath (Join-Path $root 'frontend/web/dist') -Destination (Join-Path $cleanRoot 'frontend/web') -Recurse
$cleanLocal = Join-Path $cleanRoot '.local'
New-Item -ItemType Directory -Path $cleanLocal -Force | Out-Null
$index = Join-Path $root '.local/supplier-document-index.json'
if (Test-Path -LiteralPath $index) {
    $pages = @(Get-Content -LiteralPath $index -Raw | ConvertFrom-Json)
    $publicPages = @($pages | Where-Object { $_.url -match '^https://(www\.)?(fiemindustries\.com|lumaxworld\.in|endurancegroup\.com)/' })
    $publicPages | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $cleanLocal 'supplier-document-index.json')
}
$model = Join-Path $root '.local/models/all-MiniLM-L6-v2'
if (Test-Path -LiteralPath $model) {
    New-Item -ItemType Directory -Path (Join-Path $cleanLocal 'models') -Force | Out-Null
    Copy-Item -LiteralPath $model -Destination (Join-Path $cleanLocal 'models') -Recurse
}
if (Get-ChildItem -LiteralPath $cleanLocal -Filter '*.sqlite3*') { throw 'Unexpected database in clean copy.' }
$tunnel = Start-Process -FilePath $client -ArgumentList 'tunnel','--url','http://127.0.0.1:5190','--protocol','http2','--no-autoupdate' -WorkingDirectory $cleanRoot -WindowStyle Hidden -RedirectStandardError $tunnelLog -RedirectStandardOutput $tunnelOut -PassThru
$url = $null
for ($attempt = 0; $attempt -lt 45; $attempt++) {
    if (Test-Path -LiteralPath $tunnelLog) {
        $match = [regex]::Match([string](Get-Content -LiteralPath $tunnelLog -Raw), 'https://[a-z0-9-]+\.trycloudflare\.com')
        if ($match.Success) { $url = $match.Value; break }
    }
    if ($tunnel.HasExited) { throw "Tunnel failed. Inspect $tunnelLog." }
    Start-Sleep -Seconds 1
}
if (!$url) { Stop-Process -Id $tunnel.Id; throw "No sharing URL received. Inspect $tunnelLog." }
foreach ($setting in @(Get-ChildItem Env: | Where-Object Name -like 'RR_*')) {
    [Environment]::SetEnvironmentVariable($setting.Name, $null, 'Process')
}
$env:RR_APP_ORIGIN = $url
# A random temporary domain is not registered in the existing Google OAuth app.
# Password login, new portfolios, public research and local AI remain available.
$env:RR_GOOGLE_CLIENT_ID = ''
$env:RR_GOOGLE_CLIENT_SECRET = ''
$env:RR_OLLAMA_MODEL = 'qwen2.5:1.5b-instruct'
$python = Join-Path $root '.venv/Scripts/python.exe'
$server = Start-Process -FilePath $python -ArgumentList '-m','uvicorn','src.web:app','--host','127.0.0.1','--port','5190','--proxy-headers','--forwarded-allow-ips','127.0.0.1','--no-access-log' -WorkingDirectory $cleanRoot -WindowStyle Hidden -RedirectStandardError (Join-Path $root '.local/share-server.log') -RedirectStandardOutput (Join-Path $root '.local/share-server-out.log') -PassThru
for ($attempt=0; $attempt -lt 60; $attempt++) {
    $listener=Get-NetTCPConnection -LocalPort 5190 -State Listen -ErrorAction SilentlyContinue
    if ($listener) { break }
    Start-Sleep -Seconds 1
}
if (!$listener) { Stop-Process -Id $tunnel.Id; throw 'Clean server did not become ready; tunnel stopped.' }
 $serverId=$listener.OwningProcess
@{url=$url;tunnel_pid=$tunnel.Id;server_pid=$serverId;log=$tunnelLog;temporary=$true;clean_root=$cleanRoot;private_credentials_copied=$false} | ConvertTo-Json | Set-Content -LiteralPath $statePath
Write-Output $url
Write-Output 'Temporary sharing: keep this laptop online. Use password login on this URL.'
