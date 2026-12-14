# Task for an agent: download the Python packages and commit them

These are instructions for a coding agent (for example Claude Code) running on a **second PC that can reach PyPI**. A human can follow them too.

## Why this is needed

The main development PC is on a network that blocks `files.pythonhosted.org`, where PyPI serves its package files. `uv sync`, `pip install` and the Python step of `docker build` all fail there with a TLS handshake error. Other hosts work, including pypi.org, GitHub, astral.sh, Docker Hub, ghcr.io, deb.debian.org and packages.microsoft.com.

The fix is to download every Python package on a PC with open internet and commit the files to this repo under `offline/`. On the blocked network:
- `scripts\install_offline.ps1` installs the **Windows** wheels into `.venv` for local development.
- `Dockerfile.api` and `Dockerfile.gui` install the **Linux** wheels inside the images, using `--no-index`.

The Windows wheels were committed earlier (commit `c75fc90`). This run adds the Linux wheels and `offline/requirements-linux.txt`.

## What you are allowed to do

The repo owner explicitly asks you to **commit and push the files listed in step 5 to the `main` branch** of https://github.com/OSBJE/PythonExam2027. This overrides the "never commit or push unless asked" rule in `AGENTSPY.md`, for this task and these files only.

Do **not**:
- change application code (`API/`, `DB/`, `Logic/`, `GUI/`, `tests/`), `.env`, `pyproject.toml`, the Dockerfiles or the scripts
- commit `.venv/`, `offline/.tools/`, `offline/uv.exe` or `offline-packages.zip`
- force-push, rewrite history, or push to any branch other than `main`
- push Docker images

If something in these steps fails and fixing it would need any of the above, stop and report it.

## Requirements for the PC

- Windows x64 with PowerShell. The script runs there, but it downloads for both Windows and Linux.
- Git, with push access to `OSBJE/PythonExam2027`
- Internet access to pypi.org, files.pythonhosted.org, github.com and astral.sh
- uv. The download script installs it if it's missing.
- Optional: Docker Desktop, for the image check in step 3

## Steps

Run everything in PowerShell from the repo root.

### 1. Get the latest code

```powershell
git clone https://github.com/OSBJE/PythonExam2027.git
cd PythonExam2027
```

If the repo is already cloned, run `git checkout main` and `git pull` instead. Make sure `git status` is clean before you continue.

### 2. Download the packages

```powershell
powershell -ExecutionPolicy Bypass -File scripts\download_packages.ps1 -NoZip
```

The script:
1. runs `uv lock`. The committed `uv.lock` already pins every version, so normally nothing changes.
2. exports the pinned list to `offline\requirements.txt`
3. downloads every package as a Windows x64 / Python 3.12 wheel into `offline\wheelhouse\`, plus `hatchling`, the build backend
4. resolves the runtime packages for Linux into `offline\requirements-linux.txt`, then downloads their Linux x86_64 (manylinux) wheels into the same `offline\wheelhouse\`. Pure-Python wheels are shared, so only about 15 extra files should appear, among them pyodbc, numpy, pandas, pyarrow, SQLAlchemy and gunicorn.
5. copies `uv.lock` and `uv.exe` into `offline\`

At the end it prints the package count and total size. Expect roughly 70–80 wheels and 200–300 MB in total.

If pip says `No matching distribution found` for a package, that package has no wheel for the platform. Don't work around it with `--no-binary` or source builds. Report the package name and platform, and stop.

### 3. Check that the bundle works on its own

**Windows (local development):** this installs from `offline\` only, with no index, which is exactly what the blocked PC does:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install_offline.ps1 -Bundle offline
uv run --no-sync ruff check .
uv run --no-sync pytest
```

The install must succeed, and ruff and pytest are expected to pass. Tests marked `db` are skipped when no SQL Server is reachable, which is fine. **Don't fix code.** If something fails, put the details in your report.

**Linux (Docker images):** only if Docker is installed. Both Dockerfiles install Python packages with `--no-index` from `offline/wheelhouse`, so a successful build proves the Linux wheels are complete:

```powershell
docker build -f Dockerfile.api -t skydive-logbook-api:check .
docker build -f Dockerfile.gui -t skydive-logbook-gui:check .
```

If the build fails at the `uv pip sync` step, a Linux wheel is missing. Report the error and stop. Without Docker, skip this and say so in your report.

### 4. Check file sizes

GitHub rejects files over 100 MB.

```powershell
Get-ChildItem offline -Recurse -File | Where-Object Length -gt 95MB | Select-Object FullName, @{n="MB";e={[math]::Round($_.Length/1MB,1)}}
```

This should print nothing. If it lists a file, don't commit it; report it.

### 5. Commit and push

Stage only `uv.lock` and the `offline/` folder:

```powershell
git add -A uv.lock offline
git status --short
```

`git status` must show only `uv.lock` (if it changed at all) and files under `offline/`, including the new `offline/requirements-linux.txt` and the new Linux wheels. Unstage anything else with `git restore --staged <path>`. `.venv/`, `offline/.tools/`, `offline/uv.exe` and `offline-packages.zip` are already in `.gitignore`.

```powershell
git commit -m "Add Linux wheels for the Docker images to the offline wheelhouse" -m "Downloaded on a PC with PyPI access so the Docker images can be built where files.pythonhosted.org is blocked. Installed by Dockerfile.api and Dockerfile.gui with --no-index."
git push origin main
```

If the push is rejected because `main` moved, run `git pull --rebase origin main` and push again. Never force-push.

### 6. Report back

Tell the repo owner:
- the commit hash, and that the push succeeded
- how many wheels were added, and how many MB
- whether `uv.lock` changed
- the results from step 3: the Windows install, ruff and pytest, and the Docker builds (or that Docker wasn't available)

## What happens next (on the blocked PC)

```powershell
git pull
docker compose up --build
```

For local development, as before:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install_offline.ps1
uv run --no-sync pytest
```

`--no-sync` stops uv from trying to reach PyPI.

## Updating the packages later

When a dependency in `pyproject.toml` changes, repeat steps 1–6. The download script deletes and rebuilds `offline\`, and `git add -A` also records wheels that were removed.
