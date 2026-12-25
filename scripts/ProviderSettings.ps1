# Imported only by local RippleRisk PowerShell scripts.
$script:ProviderNames = @(
    'RR_APP_ORIGIN', 'RR_GOOGLE_CLIENT_ID', 'RR_GOOGLE_CLIENT_SECRET',
    'RR_SMTP_HOST', 'RR_SMTP_PORT', 'RR_SMTP_SENDER', 'RR_SMTP_USERNAME', 'RR_SMTP_PASSWORD',
    'RR_UPSTOX_ACCESS_TOKEN', 'RR_KOTAK_ACCESS_TOKEN', 'RR_OLLAMA_MODEL'
)
$script:ProviderPath = Join-Path $PSScriptRoot '../.local/provider-settings.clixml'

function Read-RippleRiskSettings {
    if (Test-Path -LiteralPath $script:ProviderPath) {
        return Import-Clixml -LiteralPath $script:ProviderPath
    }
    return @{}
}

function Import-RippleRiskProviderEnvironment {
    param([string[]]$Names = $script:ProviderNames)
    $settings = Read-RippleRiskSettings
    foreach ($name in $Names) {
        if ($name -notin $script:ProviderNames) { throw 'Unknown provider setting.' }
        if ($settings.ContainsKey($name) -and $settings[$name] -is [securestring]) {
            $value = [System.Net.NetworkCredential]::new('', $settings[$name]).Password
            [Environment]::SetEnvironmentVariable($name, $value, 'Process')
        }
    }
}
