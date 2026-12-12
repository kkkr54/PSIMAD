$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
New-Item -ItemType Directory -Force evidence | Out-Null
docker compose config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Ошибка конфигурации Compose' }
docker compose up -d --build
if ($LASTEXITCODE -ne 0) { throw 'Не удалось запустить стенд' }
docker compose ps | Tee-Object -FilePath evidence/docker-compose-ps.txt
Write-Host 'Подождите 60 секунд, затем выполните: python scripts/verify.py'
Write-Host 'Сделайте скриншот этого окна и сохраните screenshots/01-docker-compose-ps.png'
