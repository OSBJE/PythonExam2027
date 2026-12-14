# Skydive Logbook (PythonExam2027)

A digital logbook for skydivers. University exam project.

## What

Skydivers must log every jump. Most still use a paper logbook, which takes time to fill in and is hard to replace if it gets lost. This app stores the logbook in a database, so it's available from any browser.

With the app you can:

- create a user and log in
- add a jump: jump number (suggested automatically), date (today by default), location, altitude, equipment, jump type (FreeFly, Belly, Wingsuit, Angle, Other) and a description
- fetch the weather for the location and date at the press of a button ([Open-Meteo](https://open-meteo.com), free, no API key)
- see your last jump and copy it to the clipboard for sharing
- browse all jumps in a table, sorted by jump number (highest or lowest first), and search by jump number
- click a jump to open a pop-up with a map of the location (OpenStreetMap via Folium), the weather, and a 😞 / 😐 / 😀 rating
- edit your profile or log out from the menu at the top right

## How

```
Streamlit UI  ──HTTP/JSON──▶  Flask API  ──▶  Logic (services)  ──▶  DB (SQLAlchemy)  ──▶  SQL Server
   GUI/                          API/            Logic/                DB/                  Docker
                                                    └──▶ Open-Meteo (geocoding + weather)
```

- **GUI**: Streamlit. Talks only to the API, through `GUI/api_client.py`.
- **API**: Flask. Token login (signed with `SECRET_KEY`), JSON endpoints, error handling. `API/container.py` is the composition root, the one place where concrete classes are wired together.
- **Logic**: services for users, jumps, weather and sharing. Contains no Flask or Streamlit code. Services depend on repository and weather-provider *abstractions* (SOLID).
- **DB**: one entity class per table (`User`, `Jump`, `WeatherReport`), repositories, connection settings, and table creation at startup.

### API endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health`, `/meta` | Liveness check; jump types and ratings for the UI |
| POST | `/auth/register`, `/auth/login` | Create a user; log in (returns a token) |
| GET/PUT | `/users/me` | Read or update the profile |
| GET | `/jumps?sort=desc\|asc&search=<nr>` | List jumps |
| GET | `/jumps/latest`, `/jumps/next-number` | Last jump; suggested next jump number |
| POST | `/jumps` | Create a jump (with the weather fetched earlier, if any) |
| GET | `/jumps/<id>`, `/jumps/<id>/share` | Jump details; share text |
| PATCH | `/jumps/<id>/rating` | `{"rating": "Sad" \| "Neutral" \| "Happy" \| null}` |
| GET | `/weather?location=..&date=YYYY-MM-DD` | Weather preview (nothing saved) |

Every endpoint except `/health`, `/meta` and `/auth/*` needs `Authorization: Bearer <token>`.

## Why

- **Streamlit + Flask**: the UI is quick to build, and the separate REST API keeps the UI swappable.
- **Open-Meteo**: free with no key, and it has historical weather. Jumps are often logged days later.
- **SQL Server in Docker**: the whole product, data included, ships as containers.

## Repository structure

```
API/          Flask app factory, routes, auth, JSON schemas, error handlers, CLI (seed-demo)
DB/           entities (models/), repositories, connection settings, bootstrap
Logic/        services, password hashing, Open-Meteo integration
GUI/          Streamlit app.py, views/ (pages), components/, static/ (background picture)
tests/        logic/ and api/ (in-memory fakes), db/ (needs the SQL Server container)
.env          demo configuration (committed on purpose)
offline/      committed Python wheels (Windows + Linux) for networks that block PyPI
scripts/      download_packages.ps1, install_offline.ps1
docker-compose.yml, Dockerfile.api, Dockerfile.gui
```

## Run locally (development)

You need [uv](https://docs.astral.sh/uv/), Docker, and the Microsoft ODBC Driver 17 or 18 for SQL Server. The app picks the newest installed driver; set `DB_DRIVER` in `.env` to force one.

1. Start SQL Server:

   ```powershell
   docker run -e "ACCEPT_EULA=Y" -e "MSSQL_SA_PASSWORD=PythonExam2027" -e "MSSQL_PID=Evaluation" -p 1433:1433 --name pyexam-sql --hostname pyexam-sql -d mcr.microsoft.com/mssql/server:2022-preview-ubuntu-22.04
   ```

2. Install dependencies:

   ```powershell
   uv sync
   ```

3. Start the API. It creates the `PythonExam` database and tables on first start.

   ```powershell
   uv run flask --app API run
   ```

4. Optional: create the demo user `demo` / `demo` with five jumps:

   ```powershell
   uv run flask --app API seed-demo
   ```

5. Start the UI in a second terminal and open http://localhost:8501:

   ```powershell
   uv run streamlit run GUI/app.py
   ```

### Network that blocks PyPI

Some company networks block `files.pythonhosted.org`, where PyPI serves the packages. [PYTHON-DOWNLOADS.md](PYTHON-DOWNLOADS.md) explains how to download the packages on another PC and commit them to `offline/`. After that, `scripts\install_offline.ps1` installs from the committed folder. To use a zip file instead:

1. On a Windows PC that can reach PyPI, clone the repo and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\download_packages.ps1
   ```

   This creates `uv.lock` and `offline-packages.zip`, which holds every package (Windows x64 and, for Docker, Linux x86_64; Python 3.12) plus `uv.exe`.

2. Copy `offline-packages.zip` into the repo folder on the blocked PC and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\install_offline.ps1
   ```

3. Add `--no-sync` to every `uv run` command, for example `uv run --no-sync pytest`, so uv doesn't try to reach PyPI.

Commit `uv.lock` afterwards.

Lint and test:

```powershell
uv run ruff check .
uv run pytest
```

`uv run pytest -m db` runs only the repository tests. They use a separate `PythonExamTest` database and are skipped when SQL Server isn't reachable.

## Deployment (Docker)

```powershell
docker compose up --build
```

This starts SQL Server (container `pyexam-sql`, data in the `mssql-data` volume), the API on port 5000 and the UI on port 8501. The images install Python packages only from the committed `offline/wheelhouse` (with `--no-index`), so they build without PyPI access. After changing dependencies, refresh that folder as described in [PYTHON-DOWNLOADS.md](PYTHON-DOWNLOADS.md). If you already started `pyexam-sql` with `docker run`, stop and remove that container first, because the names clash.

Images are pushed to the GitHub container registry only on request.

## Configuration

All configuration is in `.env`:

| Variable | Purpose |
| --- | --- |
| `MSSQL_SA_PASSWORD` | SA password for the SQL Server container |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | Database connection |
| `DB_DRIVER` | Optional ODBC driver name (default: newest installed) |
| `SECRET_KEY` | Signs login tokens |
| `TOKEN_MAX_AGE_SECONDS` | Login lifetime (default 86400) |
| `API_URL` | Where the UI finds the API |

## Background picture

Put the landing-page picture in `GUI/static/background.jpg`. Without it the page shows a sky-blue gradient.
