# PhytonExam2027 Project Context

## Tech Stack

- **Language**: Python 3.12
- **Framework**: Flask
- **UI**: Streamlit
- **Database**: MSSQL (SQL Server 2022, run in Docker)
- **ORM**: Flask-SQLAlchemy (driver: pyodbc, ODBC Driver 18 for SQL Server; locally the newest installed `ODBC Driver NN for SQL Server` is auto-detected, override with `DB_DRIVER`)
- **External APIs**: Open-Meteo (geocoding + weather, no key), OpenStreetMap tiles via Folium / streamlit-folium
- **Platform**:Docker 
- **Package/env management**: uv, `pyproject.toml`, project virtual environment in `.venv`
- **Lint**: ruff
- **Build**: Docker images via `docker compose build` (`Dockerfile.api`, `Dockerfile.gui`, `docker-compose.yml`)

## Source Layout

```
GUI/    All code related to the UI (Streamlit): app.py, views/, components/, api_client.py
API/    The layer all API calls go through (Flask): create_app(), routes/, auth, container.py
Logic/  Business logic and data transformation: services/, integrations/ (Open-Meteo)
DB/     All DB calls: models/ (one entity per table), repositories/, config.py, bootstrap.py
tests/  logic/ + api/ use in-memory fakes; db/ (marker `db`) needs the SQL Server container
```

- Entities are plain SQLAlchemy classes on `DB.base.Base`; Flask-SQLAlchemy only provides the engine and request-scoped session (in `API/extensions.py`).
- Services get repository / provider abstractions via the constructor; `API/container.py` is the only place concrete classes are wired.
- Do not name a GUI folder `pages/`: Streamlit turns it into sidebar pages automatically.

Layer direction: `GUI -> API -> Logic -> DB`.

- GUI only talks to the API, never to Logic or DB directly.
- Logic does not import Flask or Streamlit.
- All database access lives in `DB/`.

Design principles: SOLID.

## Commands

Always run Python through uv.

```powershell
uv sync                      # install dependencies into .venv
uv run ruff check .          # lint
uv run ruff format .         # format
uv run pytest                # tests
uv run pytest -m db           # only DB repository tests (needs pyexam-sql running)
uv run flask --app API run   # start the API on :5000 (creates DB + tables on startup)
uv run flask --app API seed-demo  # demo user demo/demo with 5 jumps
uv run streamlit run GUI/app.py   # start the UI on :8501
docker compose up --build    # whole product (db + api + gui) in Docker
```

## Configuration

- Configuration comes from environment variables, loaded from a local `.env` file in development.
- `.env` is always committed since this is a school project must run on out of the box.
- Never write real passwords or secrets into code, `AGENTS.md`, README or Dockerfiles.

| Variable | Purpose |
| --- | --- |
| `MSSQL_SA_PASSWORD` | SA password for the SQL Server container (must meet MSSQL complexity rules) |
| `DB_HOST` | DB host, default `localhost` |
| `DB_PORT` | DB port, default `1433` |
| `DB_NAME` | Database name |
| `DB_USER` | DB user |
| `DB_PASSWORD` | DB password |
| `DB_DRIVER` | Optional ODBC driver name; empty = newest installed |
| `SECRET_KEY` | Signs login tokens (itsdangerous) |
| `TOKEN_MAX_AGE_SECONDS` | Login token lifetime, default `86400` |
| `API_URL` | Base URL of the Flask API, used by the Streamlit UI |

Connection string (built in `DB/`, not hard-coded elsewhere):

```
mssql+pyodbc://<DB_USER>:<DB_PASSWORD>@<DB_HOST>:<DB_PORT>/<DB_NAME>?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes
```

## Databases

Container name: `pyexam-sql`. Start it (PowerShell):

```powershell
docker run -e "ACCEPT_EULA=Y" -e "MSSQL_SA_PASSWORD=PythonExam2027" -e "MSSQL_PID=Evaluation" -p 1433:1433 --name pyexam-sql --hostname pyexam-sql -d mcr.microsoft.com/mssql/server:2022-preview-ubuntu-22.04
```

## Running SQL commands

The SQL Server runs in the Docker container `pyexam-sql` (user `sa`, password `PythonExam2027`).
Run queries with `sqlcmd` inside the container:

    MSYS_NO_PATHCONV=1 docker exec pyexam-sql /opt/mssql-tools/bin/sqlcmd -S localhost -U sa -P "PythonExam2027" -d <database> -Q "<query>" -W

- The `MSYS_NO_PATHCONV=1` prefix is required in Git Bash. Without it, `/opt/...` is rewritten to a Windows path and the command fails. In PowerShell, drop the prefix.
- This image has `sqlcmd` at `/opt/mssql-tools/bin/sqlcmd`, not `mssql-tools18`. Do not pass `-C`.
- Use `-d master` when creating databases. Use `-d PythonExam` for everything else.
- `-W` trims trailing whitespace in the output.

Examples:

    # Create the database
    MSYS_NO_PATHCONV=1 docker exec pyexam-sql /opt/mssql-tools/bin/sqlcmd -S localhost -U sa -P "PythonExam2027" -d master -Q "CREATE DATABASE PythonExam" -W

    # List tables
    MSYS_NO_PATHCONV=1 docker exec pyexam-sql /opt/mssql-tools/bin/sqlcmd -S localhost -U sa -P "PythonExam2027" -d PythonExam -Q "SELECT name FROM sys.tables" -W

(`-C` trusts the server certificate. If the image only has `/opt/mssql-tools/bin/sqlcmd`, use that path and drop `-C`.)

- The Docker DB is the full database with all data and is what ships to the customer.
- **Schema changes**: the schema may be changed freely (including destructive changes) until the product is deployed. No migration scripts needed before first deployment. After deployment, schema changes need migrations and must be confirmed with the user first.

## Packaging and Shipping

- Keep `README.md` up to date with: what the product is (What, How, Why), repository structure, and deployment.
- Use `pyproject.toml` for project metadata and dependencies.
- Run `uv run ruff check .` before delivering changes.
- Use the project virtual environment (`.venv`).
- Ship as a Docker image (including the DB image above), pushed to the GitHub container registry. Only push when the user asks.
- The dev network blocks `files.pythonhosted.org`. Python packages come from the committed `offline/wheelhouse` (Windows wheels for `.venv` via `scripts/install_offline.ps1`, Linux wheels for the Dockerfiles, installed with `--no-index`). Use `uv run --no-sync ...` locally. When dependencies change, refresh `offline/` on a PC with PyPI access (see `PYTHON-DOWNLOADS.md`).

## Rules

- **Never commit or push to Git unless explicitly asked.** This includes pushing Docker images.
- Keep `AGENTS.md` up to date when the project changes, and keep the copy in the repo in sync. Only push it when asked.
- In your initial response after reading this file, acknowledge that you've read it.
