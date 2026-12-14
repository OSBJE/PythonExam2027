# Task for an agent: download the Python packages and commit them

These are instructions for a coding agent (for example Claude Code) running on a **second PC that can reach PyPI**. A human can follow them too.

## Why this is needed

The main development PC is on a network that blocks `files.pythonhosted.org`, where PyPI serves its package files. `uv sync` and `pip install` fail there with a TLS handshake error. Docker containers on that network fail the same way. Other hosts work, including pypi.org, GitHub and astral.sh.

The fix is to download every Python package on a PC with open internet, commit the files to this repo, and install from the committed files on the blocked PC.

## What you are allowed to do

The repo owner explicitly asks you to **commit and push the files listed in step 5 to the `main` branch** of https://github.com/OSBJE/PythonExam2027. This overrides the "never commit or push unless asked" rule in `AGENTSPY.md`, for this task and these files only.

Do **not**:
- change application code (`API/`, `DB/`, `Logic/`, `GUI/`, `tests/`), `.env`, `pyproject.toml` or the scripts
- commit `.venv/`, `offline/.tools/`, `offline/uv.exe` or `offline-packages.zip`
- force-push, rewrite history, or push to any branch other than `main`
- push Docker images

If something in these steps fails and fixing it would need any of the above, stop and report it.

## Requirements for the PC

- Windows x64. The packages are downloaded for Windows / CPython 3.12, and the scripts are PowerShell.
- Git, with push access to `OSBJE/PythonExam2027`
- Internet access to pypi.org, files.pythonhosted.org, github.com and astral.sh
- uv. The download script installs it if it's missing.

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
1. creates or updates `uv.lock` in the repo root, which pins exact versions of every dependency
2. exports the pinned list to `offline\requirements.txt`
3. downloads every package as a Windows x64 / Python 3.12 wheel into `offline\wheelhouse\`, plus `hatchling`, the build backend
4. copies `uv.lock` and `uv.exe` into `offline\`

At the end it prints the package count and total size. Expect roughly 60–100 wheels and 100–200 MB.

If pip says `No matching distribution found` for a package, that package has no Windows wheel for Python 3.12. Don't work around it with `--no-binary` or source builds. Report the package name and stop.

### 3. Check that the bundle installs on its own

This installs from `offline\` only, with no index, which is exactly what the blocked PC will do:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install_offline.ps1 -Bundle offline
uv run --no-sync ruff check .
uv run --no-sync pytest
```

- The install must succeed. If it fails, a wheel is missing: report the error and stop.
- ruff and pytest results are for information only. The code was written on a PC that couldn't install anything, so it has never run. Tests marked `db` are skipped when no SQL Server is reachable, which is fine. **Don't fix code.** Copy the summary lines into your report (and failure details if any).

### 4. Check file sizes

GitHub rejects files over 100 MB.

```powershell
Get-ChildItem offline -Recurse -File | Where-Object Length -gt 95MB | Select-Object FullName, @{n="MB";e={[math]::Round($_.Length/1MB,1)}}
```

This should print nothing. If it lists a file, don't commit it; report it.

### 5. Commit and push

Stage only these paths:

```powershell
git add uv.lock offline/requirements.txt offline/uv.lock offline/wheelhouse
git status --short
```

`git status` must show only `uv.lock` and files under `offline/`. Unstage anything else with `git restore --staged <path>`. `.venv/`, `offline/.tools/`, `offline/uv.exe` and `offline-packages.zip` are already in `.gitignore`.

```powershell
git commit -m "Add uv.lock and offline Python wheelhouse (Windows, Python 3.12)" -m "Downloaded on a PC with PyPI access so the project can be installed where files.pythonhosted.org is blocked. Install with scripts/install_offline.ps1."
git push origin main
```

If the push is rejected because `main` moved, run `git pull --rebase origin main` and push again. Never force-push.

### 6. Report back

Tell the repo owner:
- the commit hash, and that the push succeeded
- how many wheels and how many MB were committed
- the install result from step 3
- the ruff and pytest summaries from step 3, plus details of any failures

## What happens next (on the blocked PC)

```powershell
git pull
powershell -ExecutionPolicy Bypass -File scripts\install_offline.ps1
uv run --no-sync pytest
uv run --no-sync flask --app API run
uv run --no-sync streamlit run GUI/app.py
```

`--no-sync` stops uv from trying to reach PyPI.

## Updating the packages later

When a dependency in `pyproject.toml` changes, repeat steps 1–6. The download script deletes and rebuilds `offline\`. Commit removed wheels as well, using `git add -A offline` instead of the `git add` line in step 5.

## Not covered

The wheels are Windows-only, so `docker compose up --build` still needs PyPI access inside the containers. Building the Docker images on the blocked network would also need Linux (manylinux) wheels and Dockerfiles that install from them.
