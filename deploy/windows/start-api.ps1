param(
    [string]$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"

Set-Location $ProjectRoot

$envFile = Join-Path $ProjectRoot ".env.backend"
if (Test-Path $envFile) {
    Get-Content $envFile | ForEach-Object {
        $line = $_.Trim()
        if (-not $line -or $line.StartsWith("#") -or -not $line.Contains("=")) {
            return
        }

        $parts = $line.Split("=", 2)
        [Environment]::SetEnvironmentVariable($parts[0].Trim(), $parts[1].Trim(), "Process")
    }
}

$python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "Python virtual environment not found at $python. Run deploy\windows\install-api-task.ps1 first."
}

& $python -m uvicorn backend.main:app --host 0.0.0.0 --port $Port --timeout-keep-alive 30
