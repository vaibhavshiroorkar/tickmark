# Deploy the public demo to a Hugging Face Space (Docker SDK).
# Needs: `hf auth login` done once, the Infosys report in data/samples and its
# recorded snapshot in data/docs. The Gemini key is NOT uploaded: add
# GEMINI_API_KEY as a secret in the Space's settings.
# Run: powershell -File scripts/deploy_space.ps1 [-Space owner/name]
param([string]$Space = "vaibhavshiroorkar/tickmark-app")
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

$demoPdf = Join-Path $root "data/samples/infosys-ar-25.pdf"
$demoMetrics = Join-Path $root "data/docs/a2b9acdfbe79/metrics.json"
foreach ($f in $demoPdf, $demoMetrics) {
    if (-not (Test-Path $f)) { throw "Missing $f. Ingest the Infosys report and build its snapshot first." }
}

# Stage only what the image needs; .env and the rest of data/ never leave this machine.
$stage = Join-Path ([IO.Path]::GetTempPath()) "tickmark-space"
if (Test-Path $stage) { Remove-Item -Recurse -Force $stage }
New-Item -ItemType Directory -Force "$stage/backend", "$stage/frontend", "$stage/demo" | Out-Null

Copy-Item (Join-Path $root "deploy/space/*") $stage
foreach ($f in "pyproject.toml", "uv.lock", ".python-version") { Copy-Item (Join-Path $root "backend/$f") "$stage/backend" }
Copy-Item -Recurse (Join-Path $root "backend/tickmark") "$stage/backend/tickmark"
foreach ($f in "package.json", "package-lock.json", "index.html", "vite.config.js") { Copy-Item (Join-Path $root "frontend/$f") "$stage/frontend" }
Copy-Item -Recurse (Join-Path $root "frontend/src") "$stage/frontend/src"
Get-ChildItem $stage -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
Copy-Item $demoPdf, $demoMetrics "$stage/demo"

$commit = git -C $root rev-parse --short HEAD
hf repos create $Space --repo-type space --space-sdk docker --exist-ok
if ($LASTEXITCODE -ne 0) { throw "Could not create or find the Space $Space" }
# --delete removes files the Space has that this upload does not.
hf upload $Space $stage . --repo-type space --delete "*" --commit-message "Deploy $commit"
if ($LASTEXITCODE -ne 0) { throw "Upload to $Space failed" }

Write-Host "Deployed $commit to https://huggingface.co/spaces/$Space" -ForegroundColor Green
