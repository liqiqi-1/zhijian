param(
    [string]$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
    [string]$TaskName = "ZhijianYoloApi",
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"

Set-Location $ProjectRoot

if (-not (Test-Path (Join-Path $ProjectRoot "best.pt"))) {
    throw "Model file best.pt was not found in $ProjectRoot."
}

if (-not (Test-Path (Join-Path $ProjectRoot ".env.backend"))) {
    Copy-Item (Join-Path $ProjectRoot ".env.backend.example") (Join-Path $ProjectRoot ".env.backend")
    Write-Host "Created .env.backend from .env.backend.example. Edit ALLOWED_ORIGINS before production use."
}

$venvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    py -3.11 -m venv .venv
}

& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r backend\requirements.txt

$scriptPath = Join-Path $ProjectRoot "deploy\windows\start-api.ps1"
$arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$scriptPath`" -ProjectRoot `"$ProjectRoot`" -Port $Port"
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $arguments
$trigger = New-ScheduledTaskTrigger -AtStartup
$principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName

Write-Host "Installed and started scheduled task: $TaskName"
Write-Host "Check health with: curl http://127.0.0.1:$Port/health"
