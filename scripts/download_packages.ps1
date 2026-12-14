<#
.SYNOPSIS
    Builds an offline package bundle. Run this on a Windows PC whose network can reach PyPI.

.DESCRIPTION
    1. Installs uv if it is missing.
    2. Creates uv.lock (exact versions of every dependency).
    3. Downloads all Python packages (wheels) for Windows x64 / Python 3.12 into offline\wheelhouse.
    4. Adds the Linux x86_64 wheels the Docker images need (runtime packages only) to the same
       folder, and writes offline\requirements-linux.txt. Pure-Python wheels are shared.
    5. Zips everything into offline-packages.zip.

    Copy offline-packages.zip (and uv.lock, or commit it) to the PC without PyPI access and run
    scripts\install_offline.ps1 there.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\download_packages.ps1
#>
param(
    [string]$OutDir = "offline",
    [string]$ZipName = "offline-packages.zip",
    # Skip the zip (use this when the offline\ folder is committed to git instead).
    [switch]$NoZip,
    # Skip the Linux wheels for the Docker images.
    [switch]$SkipLinux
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

# 1. uv ---------------------------------------------------------------------------------------
$uvCommand = Get-Command uv -ErrorAction SilentlyContinue
if (-not $uvCommand) {
    Write-Host "uv not found, installing it..." -ForegroundColor Cyan
    Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
    $uvCommand = Get-Command uv -ErrorAction Stop
}
$uv = $uvCommand.Source
Write-Host "Using uv at $uv" -ForegroundColor Cyan

# 2. Lock file + flat requirements list ----------------------------------------------------------
Invoke-Checked $uv @("lock")

if (Test-Path $OutDir) { Remove-Item -Recurse -Force $OutDir }
$wheelhouse = Join-Path $OutDir "wheelhouse"
New-Item -ItemType Directory -Force $wheelhouse | Out-Null

$requirements = Join-Path $OutDir "requirements.txt"
Invoke-Checked $uv @(
    "export", "--frozen", "--all-groups", "--no-emit-project",
    "--format", "requirements-txt", "--output-file", $requirements
)

# 3. Download wheels with pip (uv has no download command) ------------------------------------
$toolsVenv = Join-Path $OutDir ".tools"
Invoke-Checked $uv @("venv", $toolsVenv, "--python", "3.12", "--seed")
$python = Join-Path $toolsVenv "Scripts\python.exe"

$platformArgs = @(
    "--dest", $wheelhouse,
    "--only-binary=:all:",
    "--platform", "win_amd64",
    "--python-version", "3.12",
    "--implementation", "cp"
)
# Every runtime and dev dependency, pinned by uv.lock.
Invoke-Checked $python (@("-m", "pip", "download", "--requirement", $requirements) + $platformArgs)
# The build backend, needed to install the project itself in editable mode.
Invoke-Checked $python (@("-m", "pip", "download", "hatchling") + $platformArgs)

# 3b. Linux wheels for the Docker images (python:3.12-slim-bookworm, glibc 2.36) -----------------
if (-not $SkipLinux) {
    # pip judges markers such as `sys_platform != 'win32'` by the PC it runs on, not the target.
    # So let uv resolve the runtime packages for Linux first, then download exactly that list.
    $runtime = Join-Path $toolsVenv "runtime.txt"
    Invoke-Checked $uv @(
        "export", "--frozen", "--no-dev", "--no-emit-project",
        "--format", "requirements-txt", "--output-file", $runtime
    )
    $linuxRequirements = Join-Path $OutDir "requirements-linux.txt"
    Invoke-Checked $uv @(
        "pip", "compile", $runtime,
        "--python-platform", "x86_64-manylinux_2_28", "--python-version", "3.12",
        "--generate-hashes", "--no-header", "--no-annotate",
        "--output-file", $linuxRequirements
    )
    $linuxArgs = @(
        "--dest", $wheelhouse,
        "--only-binary=:all:",
        "--no-deps",
        "--python-version", "3.12",
        "--implementation", "cp",
        "--platform", "manylinux1_x86_64",
        "--platform", "manylinux2010_x86_64",
        "--platform", "manylinux2014_x86_64"
    )
    foreach ($minor in 5..36) { $linuxArgs += @("--platform", "manylinux_2_$($minor)_x86_64") }
    Invoke-Checked $python (@("-m", "pip", "download", "--requirement", $linuxRequirements) + $linuxArgs)
}

Remove-Item -Recurse -Force $toolsVenv

# 4. Bundle --------------------------------------------------------------------------------------
Copy-Item uv.lock (Join-Path $OutDir "uv.lock")
Copy-Item $uv (Join-Path $OutDir "uv.exe")

$count = (Get-ChildItem $wheelhouse -File).Count
if ($NoZip) {
    $sizeMb = [math]::Round(((Get-ChildItem $wheelhouse -File | Measure-Object Length -Sum).Sum) / 1MB, 1)
    Write-Host ""
    Write-Host "Done: $count packages in $wheelhouse ($sizeMb MB)." -ForegroundColor Green
    return
}

if (Test-Path $ZipName) { Remove-Item -Force $ZipName }
Compress-Archive -Path $OutDir -DestinationPath $ZipName

$sizeMb = [math]::Round((Get-Item $ZipName).Length / 1MB, 1)
Write-Host ""
Write-Host "Done: $count packages in $ZipName ($sizeMb MB)." -ForegroundColor Green
Write-Host "Copy $ZipName to the other PC, put it in the repo folder and run:"
Write-Host "    powershell -ExecutionPolicy Bypass -File scripts\install_offline.ps1"
