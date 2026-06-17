$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$frontendLog = Join-Path $root "dev-server.log"
$backendLog = Join-Path $root "api-server.log"
$watchdogLog = Join-Path $root "service-watchdog.log"

function Write-WatchdogLog {
  param([string]$Message)

  $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Message
  Add-Content -LiteralPath $watchdogLog -Value $line
}

function Test-PortListening {
  param([int]$Port)

  $connection = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
  return $null -ne $connection
}

function Start-ManagedService {
  param(
    [string]$Name,
    [string]$Command,
    [string]$LogPath
  )

  Write-WatchdogLog "Starting ${Name}: $Command"
  return Start-Process powershell -WindowStyle Hidden -PassThru -ArgumentList @(
    "-NoProfile",
    "-ExecutionPolicy",
    "Bypass",
    "-Command",
    "Set-Location -LiteralPath '$root'; $Command *> '$LogPath'"
  )
}

$frontendProcess = $null
$backendProcess = $null

Write-WatchdogLog "Watchdog started for frontend:5173 and backend:8000"

while ($true) {
  if (-not (Test-PortListening 5173)) {
    if ($null -eq $frontendProcess -or $frontendProcess.HasExited) {
      $frontendProcess = Start-ManagedService "frontend" "npm run dev" $frontendLog
    }
  }

  if (-not (Test-PortListening 8000)) {
    if ($null -eq $backendProcess -or $backendProcess.HasExited) {
      $backendProcess = Start-ManagedService "backend" "npm run api" $backendLog
    }
  }

  Start-Sleep -Seconds 15
}
