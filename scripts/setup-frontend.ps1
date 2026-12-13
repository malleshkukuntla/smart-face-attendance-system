$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\..\frontend"
npm install
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Write-Host "Frontend ready. Run: npm run dev"
