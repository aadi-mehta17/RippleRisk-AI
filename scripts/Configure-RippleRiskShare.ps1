param([Parameter(Mandatory)][ValidateSet('Google','Email')][string]$Provider,
      [switch]$UseExistingGoogleClient)
$ErrorActionPreference = 'Stop'
if ($UseExistingGoogleClient -and $Provider -ne 'Google') {
    throw 'UseExistingGoogleClient is available only for Google origin updates.'
}
Import-Module Microsoft.PowerShell.Security -ErrorAction Stop
Import-Module Microsoft.PowerShell.Utility -ErrorAction Stop
$root = Split-Path -Parent $PSScriptRoot
$path = Join-Path $root '.local/share-provider-settings.clixml'
$state = Get-Content -LiteralPath (Join-Path $root '.local/share-state.json') -Raw | ConvertFrom-Json
# This dedicated file never imports or reuses the private provider settings.
$settings = if (Test-Path -LiteralPath $path) { Import-Clixml -LiteralPath $path } else { @{} }
function Read-PublicSetting([string]$Name, [string]$Prompt, [switch]$Optional) {
    $value = Read-Host $Prompt -AsSecureString
    if ($value.Length) { $settings[$Name] = $value }
    elseif (!$Optional -and !$settings.ContainsKey($Name)) { throw "$Name is required." }
}
if ($Provider -eq 'Google') {
    Write-Output "Create a dedicated Google OAuth Web client for the shared dashboard. Register this exact redirect URI: $($state.url)/api/auth/google/callback"
    Write-Output 'If the temporary tunnel URL changes, update the registered redirect and run this command again. A stable host avoids that step.'
    if ($UseExistingGoogleClient) {
        foreach ($key in @('RR_GOOGLE_CLIENT_ID', 'RR_GOOGLE_CLIENT_SECRET')) {
            if (!$settings.ContainsKey($key) -or !$settings[$key].Length) {
                throw 'Configure a dedicated public Google client before updating only its origin.'
            }
        }
        Write-Output 'Retaining the existing encrypted public client. Its Google Console redirect must already match the address above.'
    } else {
        Read-PublicSetting RR_GOOGLE_CLIENT_ID 'Public Google client ID'
        Read-PublicSetting RR_GOOGLE_CLIENT_SECRET 'Public Google client secret'
    }
    $settings.RR_SHARED_GOOGLE_ORIGIN = ConvertTo-SecureString -String $state.url -AsPlainText -Force
} else {
    Write-Output 'Use a sender you authorize for the public dashboard, separate from private project settings.'
    Read-PublicSetting RR_SMTP_HOST 'Public SMTP hostname'
    Read-PublicSetting RR_SMTP_PORT 'Direct TLS port (blank for 465)' -Optional
    Read-PublicSetting RR_SMTP_SENDER 'Verified public sender address'
    Read-PublicSetting RR_SMTP_USERNAME 'SMTP username (blank for none)' -Optional
    Read-PublicSetting RR_SMTP_PASSWORD 'SMTP app password (blank for none)' -Optional
    if ($settings.ContainsKey('RR_SMTP_USERNAME') -ne $settings.ContainsKey('RR_SMTP_PASSWORD')) { throw 'Supply both SMTP username and password or neither.' }
}
$staged = "$path.$PID.tmp"
$settings | Export-Clixml -LiteralPath $staged
Move-Item -LiteralPath $staged -Destination $path -Force
Write-Output 'Public settings saved with Windows user encryption. Apply them with scripts/Share-RippleRisk.ps1 -RestartServer.'
