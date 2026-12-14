<#
.SYNOPSIS
    Installs the project into .venv from offline-packages.zip, without access to PyPI.

.DESCRIPTION
    Use this on a network that blocks files.pythonhosted.org. Build the zip first with
    scripts\download_packages.ps1 on a PC that can reach PyPI.

    uv itself (if missing) and Python 3.12 are downloaded from GitHub / astral.sh, which are
    usually not blocked. If they are, uv.exe from the bundle is used.

    By default it uses offline-packages.zip if present, otherwise the committed offline\ folder.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\install_offline.ps1
    powershell -ExecutionPolicy Bypass -File scripts\install_offline.ps1 -Bundle C:\Downloads\offline-packages.zip
#>
param(
    [string]$Bundle = ""
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path $PSScriptRoot -Parent
Set-Location $repoRoot

function Invoke-Checked {
    param([string]$Exe, [string[]]$Arguments)
    Write-Host ">> $Exe $($Arguments -join ' ')" -ForegroundColor DarkGray
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "'$Exe' failed with exit code $LASTEXITCODE" }
}

# 1. Unpack the bundle ------------------------------------------------------------------------
$offlineDir = Join-Path $repoRoot "offline"
if (-not $Bundle) {
    $Bundle = if (Test-Path "offline-packages.zip") { "offline-packages.zip" } else { "offline" }
}
if ($Bundle -like "*.zip") {
    if (-not (Test-Path $Bundle)) { throw "Bundle '$Bundle' not found. Run download_packages.ps1 first." }
    if (Test-Path $offlineDir) { Remove-Item -Recurse -Force $offlineDir }
    Expand-Archive -Path $Bundle -DestinationPath $repoRoot -Force
} else {
    $offlineDir = (Resolve-Path $Bundle).Path
}
$wheelhouse = Join-Path $offlineDir "wheelhouse"
$requirements = Join-Path $offlineDir "requirements.txt"
if (-not (Test-Path $requirements)) { throw "No requirements.txt in $offlineDir." }

# 2. uv -----------------------------------------------------------------------------------------
$uvCommand = Get-Command uv -ErrorAction SilentlyContinue
$uvDir = Join-Path $env:USERPROFILE ".local\bin"
$bundledUv = Join-Path $offlineDir "uv.exe"
if ($uvCommand) {
    $uv = $uvCommand.Source
} elseif (Test-Path (Join-Path $uvDir "uv.exe")) {
    $uv = Join-Path $uvDir "uv.exe"
} elseif (Test-Path $bundledUv) {
    New-Item -ItemType Directory -Force $uvDir | Out-Null
    Copy-Item $bundledUv (Join-Path $uvDir "uv.exe") -Force
    $uv = Join-Path $uvDir "uv.exe"
    Write-Host "Installed uv from the bundle to $uvDir." -ForegroundColor Yellow
} else {
    # Official installer; downloads from astral.sh / GitHub, not from PyPI.
    Write-Host "uv not found, installing it with the official installer..." -ForegroundColor Cyan
    Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
    $uv = Join-Path $uvDir "uv.exe"
}
$env:Path = "$(Split-Path $uv -Parent);$env:Path"
Write-Host "Using uv at $uv" -ForegroundColor Cyan

# 3. Lock file ------------------------------------------------------------------------------------
if (-not (Test-Path "uv.lock")) {
    Copy-Item (Join-Path $offlineDir "uv.lock") "uv.lock"
    Write-Host "Copied uv.lock from the bundle (commit it so Docker builds can use it)." -ForegroundColor Yellow
}

# 4. Python 3.12 + virtual environment ----------------------------------------------------------
Invoke-Checked $uv @("python", "install", "3.12")
if (Test-Path ".venv") { Remove-Item -Recurse -Force ".venv" }
Invoke-Checked $uv @("venv", ".venv", "--python", "3.12")

# 5. Packages from the wheelhouse only (no index) ---------------------------------------------
Invoke-Checked $uv @(
    "pip", "sync", "--python", ".venv", "--no-index", "--find-links", $wheelhouse, $requirements
)
# The project itself, editable, so `import GUI`, `import API`, ... work from anywhere.
Invoke-Checked $uv @(
    "pip", "install", "--python", ".venv", "--no-index", "--find-links", $wheelhouse,
    "--no-deps", "--editable", "."
)

Write-Host ""
Write-Host "Done. .venv is ready." -ForegroundColor Green
Write-Host "Use --no-sync so uv does not try to reach PyPI:"
Write-Host "    uv run --no-sync ruff check ."
Write-Host "    uv run --no-sync pytest"
Write-Host "    uv run --no-sync flask --app API run"
Write-Host "    uv run --no-sync streamlit run GUI/app.py"
