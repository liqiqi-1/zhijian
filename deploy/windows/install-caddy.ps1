param(
    [string]$ApiDomain = "api.your-domain.com",
    [int]$ApiPort = 8000,
    [string]$InstallDir = "C:\caddy"
)

$ErrorActionPreference = "Stop"

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null

$caddyExe = Join-Path $InstallDir "caddy.exe"
if (-not (Test-Path $caddyExe)) {
    $downloadUrl = "https://caddyserver.com/api/download?os=windows&arch=amd64"
    $zipPath = Join-Path $InstallDir "caddy.zip"
    Invoke-WebRequest -Uri $downloadUrl -OutFile $zipPath
    Expand-Archive -Path $zipPath -DestinationPath $InstallDir -Force
    Remove-Item $zipPath -Force
}

$caddyfile = Join-Path $InstallDir "Caddyfile"
@"
$ApiDomain {
    encode gzip

    request_body {
        max_size 10MB
    }

    reverse_proxy 127.0.0.1:$ApiPort
}
"@ | Set-Content -Path $caddyfile -Encoding ASCII

& $caddyExe fmt --overwrite $caddyfile

$service = Get-Service -Name "caddy" -ErrorAction SilentlyContinue
if (-not $service) {
    & $caddyExe service install --config $caddyfile
} else {
    & $caddyExe reload --config $caddyfile
}

Start-Service caddy

Write-Host "Caddy is configured for https://$ApiDomain -> http://127.0.0.1:$ApiPort"
Write-Host "Make sure DNS points $ApiDomain to this server and Windows Firewall allows ports 80 and 443."
