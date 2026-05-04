$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$BackendScript = Join-Path $Root "scripts\run-backend.ps1"
$FrontendScript = Join-Path $Root "scripts\run-frontend.ps1"

Start-Process powershell -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-File", $BackendScript) -WorkingDirectory $Root
Start-Process powershell -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-File", $FrontendScript) -WorkingDirectory $Root

Write-Host "Backend:  http://localhost:8000/docs"
Write-Host "Frontend: http://localhost:5173"
