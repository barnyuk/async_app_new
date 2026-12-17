
# Проверка проекта перед push

Set-Location (Split-Path -Parent $PSScriptRoot)

function Invoke-Check {
    param (
        [string]$Name,
        [scriptblock]$Command
    )

    Write-Host "`n========== $Name ==========" -ForegroundColor Cyan

    & $Command

    if ($LASTEXITCODE -ne 0) {
        Write-Host "`nОшибка: $Name" -ForegroundColor Red
        exit 1
    }

    Write-Host "OK: $Name" -ForegroundColor Green
}

Invoke-Check "Poetry" {
    poetry check
}

Invoke-Check "Ruff lint" {
    poetry run ruff check .
}

Invoke-Check "Ruff format" {
    poetry run ruff format --check .
}

Write-Host "`nВсе проверки успешно пройдены!" -ForegroundColor Green