# Implementation Plan: Digital Skydiving Logbook (PythonExam2027)

Status: draft, 2026-12-14. The repo holds only `AGENTSPY.md` and `CLAUDE.md` so far, so this plan starts from nothing.

The plan follows `AGENTSPY.md`: Python 3.12, uv, Flask API, Streamlit UI, MSSQL in Docker, Flask-SQLAlchemy with pyodbc, ruff, pytest, and the layer order `GUI -> API -> Logic -> DB`.

---

## 1. Key decisions

| Topic | Decision | Why |
| --- | --- | --- |
| Weather API | **Open-Meteo** (geocoding API, plus the forecast or historical-archive API depending on the date) | Free, no API key, and it handles past dates. That matters because jumps are often logged days later. |
| Map | **Folium + `streamlit-folium`** with OpenStreetMap tiles, showing one marker at the jump coordinates | Free with no key, and shows a real pin. `st.map` is the simpler fallback. |
| Location → coordinates | Geocode the location text once, when weather is fetched. Store `latitude` and `longitude` on the jump. | Both the weather lookup and the pop-up map need coordinates, and storing them avoids geocoding again every time the pop-up opens. |
| Pop-up window | `@st.dialog` (Streamlit ≥ 1.36) | Streamlit's built-in modal. |
| Clicking a table row | `st.dataframe(..., on_select="rerun", selection_mode="single-row")` | Built in. No custom component needed. |
| Copy to clipboard | The Share button opens the jump as text in `st.code(...)`, which has a built-in copy icon | Works reliably. A JavaScript `navigator.clipboard` call from a component iframe is often blocked by the browser sandbox. |
| Auth | The API issues a signed token (`itsdangerous.URLSafeTimedSerializer`) at login. The GUI keeps it in `st.session_state` and sends it as `Authorization: Bearer <token>`. | Stateless and simple. Uses no extra dependency, because `itsdangerous` already ships with Flask. |
| Password storage | Hashed with stdlib `hashlib.scrypt` and a per-user salt. No validation rules, as the spec asks. | No input checks is fine for a demo, but plain-text passwords would still look bad to an examiner. |
| ORM style | Models are plain SQLAlchemy 2.0 `DeclarativeBase` classes in `DB/`, registered through `SQLAlchemy(model_class=Base)`. Repositories take a `Session`. | Logic can import entities without importing Flask, and repositories can be tested outside Flask. |
| Schema creation | `create_all()` at API startup, after a "create database if missing" step against `master` | AGENTSPY.md says no migrations are needed before first deployment. |
| "Attitude" in the spec | Treated as **Altitude**, stored as an integer in feet | Almost certainly a typo. The unit needs confirming (see §10). |

---

## 2. Repository layout

```
PythonExam2027/
├── pyproject.toml
├── uv.lock
├── .env                      # committed (school project), demo values only
├── .env.example
├── docker-compose.yml        # db + api + gui
├── Dockerfile.api
├── Dockerfile.gui
├── README.md
├── AGENTSPY.md / CLAUDE.md
├── DB/
│   ├── __init__.py
│   ├── base.py               # DeclarativeBase
│   ├── config.py             # builds the connection URL from env vars (only place)
│   ├── bootstrap.py          # create DB if missing, create_all
│   ├── models/
│   │   ├── user.py           # User entity
│   │   ├── jump.py           # Jump entity + JumpType / JumpRating enums
│   │   └── weather.py        # WeatherReport entity
│   └── repositories/
│       ├── base.py           # abstract UserRepository, JumpRepository (ABCs)
│       ├── user_repository.py
│       └── jump_repository.py
├── Logic/
│   ├── __init__.py
│   ├── errors.py             # NotFound, AuthError, ExternalServiceError
│   ├── security.py           # PasswordHasher (scrypt)
│   ├── services/
│   │   ├── user_service.py   # register, authenticate, update profile
│   │   ├── jump_service.py   # create, list/sort/search, get, rate, next jump nr
│   │   ├── weather_service.py# location+date -> WeatherReport
│   │   └── share_service.py  # format a jump as shareable text
│   └── integrations/
│       ├── weather_provider.py   # WeatherProvider ABC + Geocoder ABC
│       └── open_meteo.py         # Open-Meteo implementation (httpx)
├── API/
│   ├── __init__.py           # create_app() factory -> `flask --app API run`
│   ├── extensions.py         # db = SQLAlchemy(model_class=Base)
│   ├── container.py          # composition root: wires repos -> services
│   ├── auth.py               # token issue/verify, @login_required
│   ├── schemas.py            # request/response (de)serialization
│   └── routes/
│       ├── auth_routes.py
│       ├── user_routes.py
│       ├── jump_routes.py
│       └── weather_routes.py
├── GUI/
│   ├── app.py                # entry: `streamlit run GUI/app.py`
│   ├── api_client.py         # the ONLY place the GUI talks HTTP (requests)
│   ├── state.py              # session_state helpers (token, user)
│   ├── components/
│   │   ├── navbar.py         # top bar + right-side profile menu
│   │   ├── background.py     # CSS background image injection
│   │   ├── jump_form.py      # "add new jump" box
│   │   ├── jump_table.py     # overview table, sort + search
│   │   ├── latest_jump.py    # last-jump card + share
│   │   └── jump_dialog.py    # pop-up: map, weather, rating
│   ├── pages/
│   │   ├── landing.py        # login box + "Create user" dialog
│   │   ├── home.py           # logged-in front page
│   │   └── profile.py        # edit profile
│   └── static/
│       └── background.jpg    # supplied by the team (see §10)
└── tests/
    ├── conftest.py
    ├── logic/                # services with in-memory fake repos
    ├── api/                  # Flask test client
    └── db/                   # repository tests against Docker MSSQL (marked)
```

---

## 3. Data model

Each table has a matching class in `DB/models/`, which meets the requirement that every database entry is an object in the code base.

### `users`
| Column | Type | Notes |
| --- | --- | --- |
| id | INT PK identity | |
| username | NVARCHAR(100) UNIQUE NOT NULL | |
| password_hash | VARBINARY(64) NOT NULL | scrypt |
| password_salt | VARBINARY(16) NOT NULL | |
| email | NVARCHAR(255) NULL | no validation (spec) |
| created_at | DATETIME2 NOT NULL | default now |

### `jumps`
| Column | Type | Notes |
| --- | --- | --- |
| id | INT PK identity | |
| user_id | INT FK → users.id NOT NULL | |
| jump_number | INT NOT NULL | UNIQUE (user_id, jump_number) |
| jump_date | DATE NOT NULL | GUI defaults to today |
| location | NVARCHAR(200) NOT NULL | free text, e.g. "Skydive Stockholm, Gryttjom" |
| latitude / longitude | FLOAT NULL | filled when weather is fetched |
| altitude_ft | INT NULL | |
| equipment | NVARCHAR(300) NULL | free text (canopy, container…) |
| jump_type | NVARCHAR(20) NOT NULL | enum: FREEFLY, BELLY, WINGSUIT, ANGLE, OTHER |
| description | NVARCHAR(MAX) NULL | |
| rating | NVARCHAR(10) NULL | enum: SAD, NEUTRAL, HAPPY |
| created_at / updated_at | DATETIME2 | |

### `weather_reports` (one per jump)
| Column | Type | Notes |
| --- | --- | --- |
| id | INT PK identity | |
| jump_id | INT FK → jumps.id UNIQUE, ON DELETE CASCADE | |
| temperature_c | FLOAT | |
| wind_speed_kmh | FLOAT | |
| wind_direction_deg | INT | |
| cloud_cover_pct | INT | |
| weather_code | INT | WMO code |
| summary | NVARCHAR(100) | e.g. "Partly cloudy" (mapped from WMO code) |
| source | NVARCHAR(50) | "open-meteo" |
| fetched_at | DATETIME2 | |

`JumpType` and `JumpRating` are Python `enum.Enum`s, stored as strings so the values stay readable in sqlcmd.

---

## 4. SOLID mapping

| Principle | Where it shows |
| --- | --- |
| **S**ingle responsibility | One service per use-case area (users, jumps, weather, sharing). `api_client.py` is the only HTTP client in the GUI. `DB/config.py` is the only place that builds the connection string. |
| **O**pen/closed | `WeatherProvider` and `Geocoder` are ABCs. A different weather source is a new class, and the services don't change. The same goes for `JumpType`, which only needs a new enum value. |
| **L**iskov | Tests use fake repositories and fake weather providers that are fully interchangeable with the real ones. |
| **I**nterface segregation | `Geocoder` is separate from `WeatherProvider`, and `UserRepository` is separate from `JumpRepository`. |
| **D**ependency inversion | Services receive repository and provider *abstractions* through the constructor. `API/container.py` is the only place that builds concrete objects. |

---

## 5. REST API (Flask)

Every endpoint except register, login and health needs `Authorization: Bearer <token>`. Requests and responses are JSON.

| Method | Path | Purpose | Feature |
| --- | --- | --- | --- |
| GET | `/health` | liveness, used by docker-compose | – |
| POST | `/auth/register` | `{username, password, email}` → 201 | F8 |
| POST | `/auth/login` | `{username, password}` → `{token, user}` | F2 |
| GET | `/users/me` | current profile | F7 |
| PUT | `/users/me` | update username / password / email | F7 |
| GET | `/jumps?sort=desc\|asc&search=<jump_nr>` | the user's jumps, default newest number first | F3, F5 |
| GET | `/jumps/latest` | the highest jump number | §2 overview |
| GET | `/jumps/next-number` | max + 1, pre-fills the form | F4 |
| POST | `/jumps` | create a jump, with an optional `weather` object | F4 |
| GET | `/jumps/<id>` | full detail: weather, coordinates, rating | F6 |
| PATCH | `/jumps/<id>/rating` | `{rating}` | F6 |
| GET | `/jumps/<id>/share` | `{text}`, a preformatted share text | §2 share |
| GET | `/weather?location=..&date=YYYY-MM-DD` | geocode + weather preview, nothing saved | F4 |

Errors return `{error, message}` with 400 / 401 / 404 / 409 (duplicate jump number) / 502 (weather API down).

---

## 6. External integrations

**Open-Meteo**, in `Logic/integrations/open_meteo.py`, using `httpx` with a 10 s timeout:
1. Geocoding: `https://geocoding-api.open-meteo.com/v1/search?name=<location>&count=1` returns lat/lon. If nothing matches, the API answers 404 with "Location not found". The user can still save the jump without weather.
2. Weather:
   - For a date in the past (older than about 5 days): `https://archive-api.open-meteo.com/v1/archive`
   - For a recent date or today: `https://api.open-meteo.com/v1/forecast` with `past_days`
   - Request the hourly `temperature_2m, wind_speed_10m, wind_direction_10m, cloud_cover, weather_code` and pick 12:00 local time. Jump times aren't captured, so this is an assumption (see §10).
3. Map WMO weather codes to a short text summary.

"Manually" (spec): the form has a **Fetch weather** button. Weather is fetched only when the user clicks it. The result is shown in the form and sent along with `POST /jumps`.

**Map**: `folium.Map(location=[lat, lon], zoom_start=12)` plus a `Marker`, rendered with `st_folium` inside the dialog. If the jump has no coordinates, show an info message instead.

---

## 7. GUI (Streamlit) by feature

| Feature | Implementation |
| --- | --- |
| F1 Landing | `landing.py`: CSS injection puts `static/background.jpg` behind the page as a full-page background. A centered login box sits in a middle `st.columns([1,2,1])`. The navbar shows the app name on the left. |
| F2 Login | `api_client.login()` → token stored in `st.session_state`, then `st.rerun()` into `home.py`. A wrong login shows `st.error`. |
| F8 Create user | A "Create user" button on the landing page opens `@st.dialog` with username, password and email fields. No validation. Calls `POST /auth/register`, then shows a success toast. |
| F7 Navbar | `navbar.py`: a top row of `st.columns`, with an `st.popover("👤 <username>")` on the right containing **Edit profile** and **Log out**. Log out clears session_state. |
| F4 Add jump | `jump_form.py`: an `st.form` (or a container, so the weather button can live outside the submit button). The jump number is pre-filled from `/jumps/next-number`, the date defaults to `date.today()`, and there are location, altitude and equipment inputs, a jump type `st.selectbox` and a description text area. A **Fetch weather** button shows a weather preview. **Save jump** posts the jump. |
| §2 Last jump + share | `latest_jump.py`: a card with the latest jump. **Share** opens the share text in `st.code` with its copy icon. |
| F3/F5 Table | `jump_table.py`: a search box (jump number), a sort toggle (desc/asc, default desc) and `st.dataframe` with columns Jump nr, Date, Altitude, Jump type, using single-row selection. |
| F6 Pop-up | `jump_dialog.py`: an `@st.dialog` that opens for the selected row and shows details, a Folium map, weather, and three rating buttons (😞 / 😐 / 😀). The rating is saved with `PATCH`. A **Close** button shows `st.toast("Jump saved")` and clears the selection. The dialog's X button doesn't trigger a callback, so saving happens as soon as the user clicks a rating. The toast confirms it. |
| Profile | `profile.py`: a form pre-filled from `/users/me` that saves with `PUT /users/me`. |

The GUI talks only to the API, through `GUI/api_client.py`, using `API_URL` from the environment.

---

## 8. Configuration & Docker

Add to the env table in AGENTSPY.md:

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Signs auth tokens (demo value in `.env`) |
| `TOKEN_MAX_AGE_SECONDS` | Token lifetime, default 86400 |

`docker-compose.yml`:
- `db`: `mcr.microsoft.com/mssql/server:2022-preview-ubuntu-22.04`, container `pyexam-sql`, port 1433, a healthcheck with sqlcmd, and a named volume.
- `api`: `Dockerfile.api` (python:3.12-slim + Microsoft's apt repo for `msodbcsql18` + `unixodbc`, `uv sync --frozen`), run with `gunicorn "API:create_app()"`, `depends_on: db (healthy)`, `DB_HOST=db`.
- `gui`: `Dockerfile.gui`, `streamlit run GUI/app.py --server.port 8501`, `API_URL=http://api:5000`.

On startup the API connects to `master`, runs `IF DB_ID('PythonExam') IS NULL CREATE DATABASE PythonExam`, then `create_all()`. An optional `--seed` creates a demo user with a handful of jumps, which helps during the exam demo.

Images get pushed to GHCR **only when asked** (AGENTSPY.md rule).

---

## 9. Build order (milestones)

Each milestone ends with `uv run ruff check .` and `uv run pytest` passing.

1. **Scaffold**: `uv init`, `pyproject.toml` (flask, flask-sqlalchemy, pyodbc, streamlit, streamlit-folium, folium, httpx, requests, python-dotenv, gunicorn; dev: ruff, pytest, respx), the folder skeleton, `.env` / `.env.example`, ruff config, `create_app()` with `/health`. Start the DB container from AGENTSPY.md.
2. **DB layer**: `Base`, the three models, `config.py` connection URL, `bootstrap.py`, repository ABCs and implementations. Repository tests run against Docker MSSQL and are marked `@pytest.mark.db`.
3. **Logic layer**: `PasswordHasher`, `UserService`, `JumpService` (next number, sort, search, duplicate-number check, rating), `ShareService`, `WeatherService` + `OpenMeteoClient`. Unit tests use fake repositories, and `respx` mocks for Open-Meteo.
4. **API layer**: the container wiring, token auth, every route from §5, and error handlers. Tests use the Flask test client with the services swapped for fakes.
5. **GUI: landing & auth**: `api_client.py`, background, navbar, login, Create-user dialog, logout (F1, F2, F7, F8).
6. **GUI: home page**: add-jump form with Fetch weather, latest-jump card + share, table with sort and search (F3, F4, F5, §2).
7. **GUI: pop-up & profile**: dialog with map, weather, rating and the saved toast. Edit profile page (F6, F7).
8. **Docker**: both Dockerfiles, `docker-compose.yml`, bootstrap on start, seed data. Verify `docker compose up` from a clean clone.
9. **Docs & polish**: README (What / How / Why, structure, deployment), update the commands and env table in AGENTSPY.md and resolve its TODOs (entry points become `flask --app API run` and `streamlit run GUI/app.py`). End-to-end walkthrough of every acceptance criterion in §3 of the spec.

### Acceptance checklist (from the spec)
- [ ] F1 Landing page shows the navbar, a centered login box and the background image
- [ ] F2 Logging in with username and password goes to the user front page
- [ ] F3 Front page has the add-jump box on top and the list below, sorted by jump number descending, with sort and search by jump number
- [ ] F4 Add jump: all 7 fields, date defaults to today, jump type is a dropdown, weather is fetched manually from location + date
- [ ] F5 Table columns are Jump nr, Date, Altitude, Jump type, and clicking a row opens the pop-up
- [ ] F6 Pop-up shows the map, weather and a 3-smiley rating, and a "saved" notice appears on exit
- [ ] F7 Right-side menu with Log out and Edit profile
- [ ] F8 Create user pop-up (username, password, email) with no validation
- [ ] §2 Last-jump overview with a share-to-clipboard function

---

## 10. Open questions

1. **Background image**: Pikachu is Nintendo / The Pokémon Company IP. That's fine inside a university demo, but the image would be baked into a public GHCR image. Do you want the team to supply the file, or should we use a neutral skydiving photo in the shipped image?
2. **Altitude unit**: feet (the usual unit in skydiving) or meters?
3. **Weather time of day**: jump time isn't collected, so the plan uses 12:00 local. Should we add an optional time field?
4. **Jump number**: auto-suggest max + 1 but keep it editable (planned), or make it fully automatic?
5. **Editing or deleting jumps**: the spec doesn't mention either. They're left out of v1 unless you want them.
6. **Agent file name**: AGENTSPY.md refers to `AGENTS.md` in a few places, but the file is called `AGENTSPY.md`. Should we rename it or fix the references?
