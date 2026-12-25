param(
    [Parameter(Mandatory)]
    [ValidateSet('Google','Email','Upstox','Kotak','Ollama')]
    [string]$Provider,
    [switch]$FromClipboard
)
$ErrorActionPreference = 'Stop'
if ($FromClipboard -and $Provider -ne 'Kotak') { throw 'Clipboard import is available only for Kotak.' }
. (Join-Path $PSScriptRoot 'ProviderSettings.ps1')
$settings = Read-RippleRiskSettings

function Set-RippleRiskSetting([string]$Name, [string]$Prompt, [switch]$Secret, [switch]$Optional) {
    if ($Secret) {
        $entry = Read-Host "$Prompt (input hidden)" -AsSecureString
        if ($entry.Length) {
            $settings[$Name] = $entry
        } elseif (!$Optional -and !$settings.ContainsKey($Name)) {
            throw "$Name is required."
        }
        return
    }
    $entry = (Read-Host $Prompt).Trim()
    if ($entry) {
        $settings[$Name] = ConvertTo-SecureString -String $entry -AsPlainText -Force
    } elseif (!$Optional -and !$settings.ContainsKey($Name)) {
        throw "$Name is required."
    }
}

switch ($Provider) {
    Google {
        Write-Output 'Create a Google OAuth Web application with redirect URI http://127.0.0.1:5173/api/auth/google/callback.'
        Set-RippleRiskSetting RR_GOOGLE_CLIENT_ID 'Google OAuth client ID'
        Set-RippleRiskSetting RR_GOOGLE_CLIENT_SECRET 'Google OAuth client secret' -Secret
    }
    Email {
        Set-RippleRiskSetting RR_SMTP_HOST 'SMTP server hostname'
        Set-RippleRiskSetting RR_SMTP_PORT 'Direct TLS port (leave blank for 465)' -Optional
        Set-RippleRiskSetting RR_SMTP_SENDER 'Verified sender email address'
        Set-RippleRiskSetting RR_SMTP_USERNAME 'SMTP username (blank for no authentication)' -Optional
        Set-RippleRiskSetting RR_SMTP_PASSWORD 'SMTP app password or provider-issued SMTP credential' -Secret -Optional
        if ($settings.ContainsKey('RR_SMTP_USERNAME') -ne $settings.ContainsKey('RR_SMTP_PASSWORD')) {
            throw 'Supply both SMTP username and password or leave both blank.'
        }
    }
    Upstox {
        Set-RippleRiskSetting RR_UPSTOX_ACCESS_TOKEN 'Upstox read-only Analytics Token' -Secret
    }
    Kotak {
        if ($FromClipboard) {
            $token = (Get-Clipboard -Raw).Trim()
            $parsed = [guid]::Empty
            if (![guid]::TryParseExact($token, 'D', [ref]$parsed)) {
                throw 'The clipboard does not contain a complete Kotak Neo application token. Copy the full token from the Neo Trade API dashboard again.'
            }
            $settings['RR_KOTAK_ACCESS_TOKEN'] = ConvertTo-SecureString -String $token -AsPlainText -Force
            Remove-Variable token,parsed
        } else {
            Set-RippleRiskSetting RR_KOTAK_ACCESS_TOKEN 'Kotak Neo API dashboard token' -Secret
            $token = [System.Net.NetworkCredential]::new('', $settings['RR_KOTAK_ACCESS_TOKEN']).Password
            $parsed = [guid]::Empty
            if (![guid]::TryParseExact($token.Trim(), 'D', [ref]$parsed)) {
                throw 'Enter the complete Kotak Neo application token (36 characters). The settings have not been changed.'
            }
            $settings['RR_KOTAK_ACCESS_TOKEN'] = ConvertTo-SecureString -String $token.Trim() -AsPlainText -Force
            Remove-Variable token,parsed
        }
    }
    Ollama {
        Set-RippleRiskSetting RR_OLLAMA_MODEL 'Installed local Ollama model name'
    }
}

$homeDir = Split-Path -Parent $script:ProviderPath
New-Item -Path $homeDir -ItemType Directory -Force | Out-Null
$staged = "$script:ProviderPath.$PID.tmp"
$settings | Export-Clixml -LiteralPath $staged
Move-Item -LiteralPath $staged -Destination $script:ProviderPath -Force
Write-Output "$Provider saved for this Windows user. Restart RippleRisk with scripts/Start-RippleRisk.ps1 -Restart to apply it."
