# Run from the project root:  .\scripts\setup-backend.ps1
$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\..\backend"
py -3.11 -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env; Write-Host "Created backend\.env - edit the secrets!" }
.\venv\Scripts\python.exe ..\scripts\download_models.py
.\venv\Scripts\python.exe -m flask --app run init-db
Write-Host "Backend ready. Next: create admin ->  flask --app run create-admin"
