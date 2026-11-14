# Local CI: every check that must pass before a push. Stops at the first failure.
# Run from anywhere: powershell -File scripts/ci_local.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

function Invoke-Step($name, $dir, [scriptblock]$cmd) {
    Write-Host "== $name" -ForegroundColor Cyan
    Push-Location (Join-Path $root $dir)
    try {
        & $cmd
        if ($LASTEXITCODE -ne 0) { throw "$name failed (exit $LASTEXITCODE)" }
    } finally { Pop-Location }
}

Invoke-Step "lock file is current" "backend" { uv lock --check }
Invoke-Step "lint (ruff)" "backend" { uv run ruff check tickmark tests scripts }
Invoke-Step "tests (pytest)" "backend" { uv run pytest }
# npm install, not npm ci: ci deletes node_modules first, which fails on
# Windows while the Vite dev server holds a native binary open.
Invoke-Step "frontend install" "frontend" { npm install --no-audit --no-fund }
Invoke-Step "frontend build" "frontend" { npm run build }

Write-Host "All checks passed." -ForegroundColor Green
