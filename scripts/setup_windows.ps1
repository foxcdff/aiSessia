$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path '.env')) {
    Copy-Item '.env.example' '.env'
    Write-Host 'Created .env. Check DB credentials and replace DJANGO_SECRET_KEY before use.' -ForegroundColor Yellow
}

Write-Host 'Starting MySQL container...'
docker compose up -d db

if (-not (Test-Path 'backend/.venv')) {
    py -3 -m venv backend/.venv
}
$Python = Join-Path $Root 'backend/.venv/Scripts/python.exe'
& $Python -m pip install --upgrade pip
& $Python -m pip install -r backend/requirements.txt

Push-Location backend
try {
    & $Python manage.py migrate
    & $Python manage.py seed_demo
} finally {
    Pop-Location
}

Push-Location frontend
try {
    npm install
} finally {
    Pop-Location
}

Write-Host ''
Write-Host 'Setup complete.' -ForegroundColor Green
Write-Host 'Run scripts/run_backend_windows.ps1 and scripts/run_frontend_windows.ps1 in two terminals.'
