$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location (Join-Path $Root 'backend')
& '.\.venv\Scripts\Activate.ps1'
python manage.py runserver
