$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Venv = Join-Path $Backend ".venv"
$Activate = Join-Path $Venv "Scripts\Activate.ps1"
$LocalEnv = Join-Path $Root ".env.local.example"
$BackendEnv = Join-Path $Backend ".env"

Set-Location $Backend

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
  throw "Python was not found. Install Python 3.12+ from python.org, then rerun scripts\run-backend.ps1."
}

if (-not (Test-Path $Venv)) {
  python -m venv $Venv
}

. $Activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if (-not (Test-Path $BackendEnv)) {
  Copy-Item $LocalEnv $BackendEnv
}

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
