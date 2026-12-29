$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$state = Get-Content -LiteralPath (Join-Path $root '.local/share-state.json') -Raw | ConvertFrom-Json
$origin = [Uri]$state.url
if ($origin.Scheme -ne 'https' -or $origin.UserInfo -or $origin.AbsolutePath -ne '/') { throw 'Unexpected public origin.' }
Write-Output "Dashboard: $($state.url)"
Write-Output "Google redirect URI: $($state.url)/api/auth/google/callback"
Write-Output 'Google scopes used by RippleRisk: openid email'
try {
    $providers = Invoke-RestMethod -Uri "$($state.url)/api/auth/providers" -TimeoutSec 15
    Write-Output "Password login enabled: $($providers.password)"
    Write-Output "Google configured: $($providers.google)"
    Write-Output "Email configured: $($providers.email)"
} catch { Write-Output 'Public provider status unreachable. Check tunnel/DNS and verify the dashboard is running.' }
Write-Output 'This command does not read credentials. Follow documentation/shared-login-setup.md for the owner steps.'
