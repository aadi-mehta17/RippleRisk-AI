param([switch]$Stop, [switch]$RestartServer, [switch]$RestartTunnel, [switch]$Update)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$local = Join-Path $root '.local'
$statePath = Join-Path $local 'share-state.json'
$client = Join-Path $local 'cloudflared/cloudflared.exe'
$state = if (Test-Path -LiteralPath $statePath) { Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json } else { $null }
$tunnelLog = if ($state) { $state.log } else { $null }

function Save-ShareState([string]$Origin, $TunnelProcessId, $ServerProcessId, [string]$LogPath) {
    $stagedState = "$statePath.$PID.tmp"
    @{url=$Origin;tunnel_pid=$TunnelProcessId;server_pid=$ServerProcessId;log=$LogPath;temporary=$true;clean_root=$cleanRoot;private_credentials_copied=$false;accounts_persist=$true} |
        ConvertTo-Json | Set-Content -LiteralPath $stagedState
    Move-Item -LiteralPath $stagedState -Destination $statePath -Force
}

function Get-ShareProcess($ProcessId, [string]$Kind) {
    if (!$ProcessId) { return $null }
    $info = Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId" -ErrorAction SilentlyContinue
    if (!$info) { return $null }
    if ($Kind -eq 'tunnel' -and $info.ExecutablePath -eq $client -and $info.CommandLine -match 'http://127\.0\.0\.1:5190') { return $info }
    if ($Kind -eq 'server' -and $info.CommandLine -match 'uvicorn\s+src\.web:app.*--port\s+5190(?:\s|$)') { return $info }
    return $null
}
$tunnel = if ($state) { Get-ShareProcess $state.tunnel_pid 'tunnel' } else { $null }
$server = if ($state) { Get-ShareProcess $state.server_pid 'server' } else { $null }
if ($Stop) {
    if ($server) { Stop-Process -Id $server.ProcessId }
    if ($tunnel) { Stop-Process -Id $tunnel.ProcessId }
    Write-Output 'Sharing stopped. Public accounts and portfolios are retained; the private local dashboard was not stopped.'
    return
}
if ($tunnel -and !$tunnelLog) {
    # Older server-only restarts lost the log path; recover only our GUID logs.
    $previousLog = Get-ChildItem -LiteralPath $local -Filter 'share-tunnel-*.log' |
        Where-Object { $_.Name -match '^share-tunnel-[a-f0-9]{32}\.log$' } |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($previousLog) { $tunnelLog = $previousLog.FullName }
}
if ($tunnel -and $tunnelLog -and (Test-Path -LiteralPath $tunnelLog)) {
    $recentLog = (Get-Content -LiteralPath $tunnelLog -Tail 25) -join "`n"
    if ($recentLog.LastIndexOf('Tunnel not found') -gt $recentLog.LastIndexOf('Registered tunnel connection')) {
        Write-Warning 'The temporary tunnel registration expired. Starting a new public link; public accounts are retained.'
        $RestartTunnel = $true
    }
}
if ($RestartTunnel -and $tunnel) { Stop-Process -Id $tunnel.ProcessId; $tunnel = $null }
if (!$RestartServer -and !$RestartTunnel -and !$Update -and $tunnel -and $server) {
    try {
        $health = Invoke-RestMethod -Uri "$($state.url)/api/health" -TimeoutSec 15
        if ($health.status -ne 'ok') { throw 'Unhealthy public route' }
    } catch { throw 'The public route could not be verified. Retry when online, or use -RestartTunnel to create a new temporary link.' }
    Write-Output $state.url
    return
}
if (!(Test-Path -LiteralPath $client)) { throw 'Install the verified official cloudflared client into .local/cloudflared first.' }
if ($server) { Stop-Process -Id $server.ProcessId; Start-Sleep -Seconds 1 }
if (Get-NetTCPConnection -LocalPort 5190 -State Listen -ErrorAction SilentlyContinue) { throw 'Port 5190 is in use by an unexpected process.' }
$newCopy = $true
if ($state -and $state.clean_root -and $state.private_credentials_copied -eq $false) {
    $cleanRoot = [IO.Path]::GetFullPath($state.clean_root)
    $prefix = [IO.Path]::GetFullPath((Join-Path $local 'public-share-'))
    if (!$cleanRoot.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) -or !(Test-Path -LiteralPath $cleanRoot -PathType Container)) { throw 'Unexpected public instance path.' }
    $newCopy = $false
} else { $cleanRoot = Join-Path $local ('public-share-' + [Guid]::NewGuid().ToString('N')) }

# Only committed public source is archived. Never overwrite existing .local state.
if ($newCopy -or $Update) {
    $stamp = [Guid]::NewGuid().ToString('N')
    $archive = Join-Path $local "public-code-$stamp.zip"
    $staged = Join-Path $local "public-code-$stamp"
    & git -C $root archive --format=zip "--output=$archive" HEAD
    if ($LASTEXITCODE -ne 0) { throw 'Public source archive failed.' }
    Expand-Archive -LiteralPath $archive -DestinationPath $staged
    if (Test-Path -LiteralPath (Join-Path $staged '.local')) { throw 'Unexpected private-state directory in public archive.' }
    New-Item -ItemType Directory -Path $cleanRoot -Force | Out-Null
    foreach ($entry in Get-ChildItem -LiteralPath $staged -Force) { Copy-Item -LiteralPath $entry.FullName -Destination $cleanRoot -Recurse -Force }
    Copy-Item -LiteralPath (Join-Path $root 'frontend/web/dist') -Destination (Join-Path $cleanRoot 'frontend/web') -Recurse -Force
}
$cleanLocal = Join-Path $cleanRoot '.local'
New-Item -ItemType Directory -Path $cleanLocal -Force | Out-Null
if ($newCopy -or $Update) {
    # Public model weights only; never copy a general .local directory.
    $englishOcr = Join-Path $local 'models/en_PP-OCRv3_rec_infer.onnx'
    if (Test-Path -LiteralPath $englishOcr) {
        $expectedOcrHash = 'ef7abd8bd3629ae57ea2c28b425c1bd258a871b93fd2fe7c433946ade9b5d9ea'
        if ((Get-FileHash -LiteralPath $englishOcr -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedOcrHash) {
            throw 'The optional public English OCR model failed checksum verification.'
        }
        $publicModels = Join-Path $cleanLocal 'models'
        New-Item -ItemType Directory -Path $publicModels -Force | Out-Null
        Copy-Item -LiteralPath $englishOcr -Destination $publicModels -Force
    }
}
$marker = Join-Path $cleanLocal 'public-instance.json'
if (!(Test-Path -LiteralPath $marker)) {
    # Adopt only the earlier approved public instance, never the private database.
    @{schema=1; instance_id=[Guid]::NewGuid().ToString('N'); accounts='public-only'} | ConvertTo-Json | Set-Content -LiteralPath $marker
}
if ($newCopy) {
    $index = Join-Path $local 'supplier-document-index.json'
    if (Test-Path -LiteralPath $index) {
        $pages = @(Get-Content -LiteralPath $index -Raw | ConvertFrom-Json)
        $registry = Join-Path $root 'data/issuer_document_sources.json'
        $approvedSources = if (Test-Path -LiteralPath $registry) { @((Get-Content -LiteralPath $registry -Raw | ConvertFrom-Json).url) } else { @() }
        $publicIndex = @($pages | Where-Object {
            $_.url -match '^https://(www\.)?(fiemindustries\.com|lumaxworld\.in|endurancegroup\.com)/' -or
            $approvedSources -contains ($_.url -replace '#.*$', '')
        }) | ConvertTo-Json -Depth 8
        [IO.File]::WriteAllText((Join-Path $cleanLocal 'supplier-document-index.json'), $publicIndex, [Text.UTF8Encoding]::new($false))
    }
    $model = Join-Path $local 'models/all-MiniLM-L6-v2'
    if (Test-Path -LiteralPath $model) {
        New-Item -ItemType Directory -Path (Join-Path $cleanLocal 'models') -Force | Out-Null
        Copy-Item -LiteralPath $model -Destination (Join-Path $cleanLocal 'models') -Recurse
    }
}
$url = if ($tunnel) { $state.url } else { $null }
if (!$tunnel) {
    $stamp = [Guid]::NewGuid().ToString('N')
    $tunnelLog = Join-Path $local "share-tunnel-$stamp.log"
    $tunnelOut = Join-Path $local "share-tunnel-$stamp-out.log"
    $tunnel = Start-Process -FilePath $client -ArgumentList 'tunnel','--url','http://127.0.0.1:5190','--protocol','http2','--no-autoupdate' -WorkingDirectory $cleanRoot -WindowStyle Hidden -RedirectStandardError $tunnelLog -RedirectStandardOutput $tunnelOut -PassThru
    for ($attempt = 0; $attempt -lt 45; $attempt++) {
        if (Test-Path -LiteralPath $tunnelLog) {
            $logContents = Get-Content -LiteralPath $tunnelLog -Raw
            if ($logContents) {
                $match = [regex]::Match($logContents, 'https://[a-z0-9-]+\.trycloudflare\.com')
                if ($match.Success) { $url = $match.Value; break }
            }
        }
        if ($tunnel.HasExited) { throw "Tunnel failed. Inspect $tunnelLog." }
        Start-Sleep -Seconds 1
    }
    if (!$url) { Stop-Process -Id $tunnel.Id; throw "No sharing URL received. Inspect $tunnelLog." }
}
$tunnelId = if ($tunnel.PSObject.Properties.Name -contains 'ProcessId') { $tunnel.ProcessId } else { $tunnel.Id }
# Persist the valid tunnel before optional configuration/server startup so a
# scheduled retry can reuse it instead of leaving an unrecorded background process.
Save-ShareState $url $tunnelId $null $tunnelLog

# Only separately configured public credentials are eligible; private settings are never read.
foreach ($setting in @(Get-ChildItem Env: | Where-Object Name -like 'RR_*')) { [Environment]::SetEnvironmentVariable($setting.Name, $null, 'Process') }
$publicSettings = Join-Path $local 'share-provider-settings.clixml'
if (Test-Path -LiteralPath $publicSettings) {
    $settings = Import-Clixml -LiteralPath $publicSettings
    $names = @('RR_GOOGLE_CLIENT_ID','RR_GOOGLE_CLIENT_SECRET','RR_SMTP_HOST','RR_SMTP_PORT','RR_SMTP_SENDER','RR_SMTP_USERNAME','RR_SMTP_PASSWORD')
    $googleOrigin = if ($settings.ContainsKey('RR_SHARED_GOOGLE_ORIGIN')) { [Net.NetworkCredential]::new('', $settings.RR_SHARED_GOOGLE_ORIGIN).Password } else { '' }
    foreach ($name in $names) {
        if ($name -like 'RR_GOOGLE_*' -and $googleOrigin -ne $url) { continue }
        if ($settings.ContainsKey($name) -and $settings[$name] -is [securestring]) { [Environment]::SetEnvironmentVariable($name, [Net.NetworkCredential]::new('', $settings[$name]).Password, 'Process') }
    }
}
$env:RR_APP_ORIGIN = $url
$env:RR_OLLAMA_MODEL = 'qwen2.5:1.5b-instruct'
$env:RR_PUBLIC_SHARE = '1'
$env:RR_PUBLIC_SOURCE_ROOT = $root
$portable = Join-Path $local 'ollama-v0.40.25/ollama.exe'
$ollama = if (Test-Path -LiteralPath $portable) { $portable } else { (Get-Command ollama -ErrorAction SilentlyContinue).Source }
if ($ollama -and !(Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue)) {
    $env:OLLAMA_HOST = '127.0.0.1:11434'
    $env:OLLAMA_MODELS = Join-Path $local 'ollama-models'
    $env:OLLAMA_NO_CLOUD = '1'
    Start-Process -FilePath $ollama -ArgumentList 'serve' -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardError (Join-Path $local 'share-ollama.log') -RedirectStandardOutput (Join-Path $local 'share-ollama-out.log')
}
$python = Join-Path $root '.venv/Scripts/python.exe'
$server = Start-Process -FilePath $python -ArgumentList '-m','uvicorn','src.web:app','--host','127.0.0.1','--port','5190','--proxy-headers','--forwarded-allow-ips','127.0.0.1','--no-access-log' -WorkingDirectory $cleanRoot -WindowStyle Hidden -RedirectStandardError (Join-Path $local 'share-server.log') -RedirectStandardOutput (Join-Path $local 'share-server-out.log') -PassThru
for ($attempt=0; $attempt -lt 90; $attempt++) {
    $listener=Get-NetTCPConnection -LocalPort 5190 -State Listen -ErrorAction SilentlyContinue
    if ($listener) { break }
    Start-Sleep -Seconds 1
}
if (!$listener) { throw 'Public server did not become ready; public data was retained.' }
Save-ShareState $url $tunnelId $listener.OwningProcess $tunnelLog
Write-Output $url
Write-Output 'Public accounts are retained across restarts. Keep this laptop online. The URL changes when the tunnel restarts.'
