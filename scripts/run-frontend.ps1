$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Frontend = Join-Path $Root "frontend"

Set-Location $Frontend

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
  throw "npm was not found. Install Node.js 22+, then rerun scripts\run-frontend.ps1."
}

if (-not (Test-Path "node_modules")) {
  npm install
}

npm run dev -- --host 0.0.0.0
