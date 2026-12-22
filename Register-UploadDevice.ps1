param([switch]$Check)
$ErrorActionPreference = 'Stop'
function Test-CollectorRegistration([string]$DeviceKey) {
    $url = 'https://personalab-collector-73742222823.asia-northeast3.run.app/v1/runs'
    # An empty batch fails validation after authentication, before any storage operation.
    try {
        $null = Invoke-WebRequest -UseBasicParsing -Method Post -Uri $url -MaximumRedirection 0 -TimeoutSec 20 -ContentType 'application/json' -Body '{}' -Headers @{Authorization="Bearer $DeviceKey"}
    } catch {
        if ($_.Exception.Response) {
            switch ([int]$_.Exception.Response.StatusCode) {
                422 { return 'REGISTERED' }
                401 { return 'REGISTRATION_REQUIRED' }
            }
        }
    }
    return 'CHECK_UNAVAILABLE'
}
if ($Check -and $env:PERSONALAB_DEVICE_KEY) {
    $plain = $env:PERSONALAB_DEVICE_KEY
} else {
    $dir = Join-Path $env:LOCALAPPDATA 'PersonaLab'
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
    $file = Join-Path $dir 'device.key.xml'
    if (!(Test-Path -LiteralPath $file)) {
        $existing = Join-Path $dir 'pc-01.key.xml'
        if (Test-Path -LiteralPath $existing) {
            $file = $existing
        } else {
            $bytes = New-Object byte[] 32
            $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
            try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
            $token = [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+','-').Replace('/','_')
            ConvertTo-SecureString $token -AsPlainText -Force | Export-Clixml -LiteralPath $file -NoClobber
        }
    }
    $plain = [Net.NetworkCredential]::new('', (Import-Clixml -LiteralPath $file)).Password
}
if ($plain -cnotmatch '^[A-Za-z0-9_-]{43}$') { throw 'Invalid device key format' }
if ($Check) {
    $state = Test-CollectorRegistration $plain
    Write-Output $state
    if ($state -ne 'REGISTRATION_REQUIRED') { return }
}
$digest = [Security.Cryptography.SHA256]::Create().ComputeHash([Text.Encoding]::ASCII.GetBytes($plain))
Write-Output 'Give ONLY this SHA256 digest to the collector administrator for registration.'
Write-Output ([BitConverter]::ToString($digest).Replace('-','').ToLowerInvariant())
