# Skydive Logbook (PythonExam2027)

En digital logbog til faldskærmsudspringere. Eksamensprojekt i Python.


link til video forklaring af Exams project
```
https://www.youtube.com/watch?v=72DDOVa0V0U
```

## Hvad er projektet?

Faldskærmsudspringere skal føre logbog over hvert eneste spring. De fleste bruger stadig en papirlogbog. Den tager tid at udfylde, man skal huske at have den med, og mister man den, er dataene svære at genskabe.

Skydive Logbook gemmer logbogen i en database, så den kan bruges fra en hvilken som helst browser. Med appen kan man:

- oprette en bruger og logge ind
- registrere et spring med springnummer, dato, sted, højde, udstyr, springtype og beskrivelse:
  - springnummeret foreslås automatisk
  - datoen er dagens dato fra start
  - springtypen vælges blandt FreeFly, Belly, Wingsuit, Angle og Other
- hente vejret for stedet og datoen med et klik på "Fetch weather". Vejrdata kommer fra [Open-Meteo](https://open-meteo.com), som er gratis og ikke kræver en API-nøgle.
- se sit seneste spring og kopiere det til udklipsholderen for at dele det
- se alle spring i en tabel, sortere efter springnummer og søge på et springnummer
- klikke på et spring og få et pop-up-vindue med kort over stedet (OpenStreetMap), vejret og en vurdering med 😞 / 😐 / 😀
- redigere sin profil eller logge ud via menuen øverst til højre

## Sådan kører du det

### Med Docker (anbefalet)

Det eneste, du skal bruge, er [Docker Desktop](https://www.docker.com/products/docker-desktop/). Kør fra projektmappen:

```powershell
docker compose up
```
Fra rootmappen af det clone projekt

Det starter tre containere:

| Container | Indhold | Adresse |
| --- | --- | --- |
| `pyexam-sql` | SQL Server 2022 med data i volumen `mssql-data` | `localhost:1433` |
| `api` | Flask-API'et (gunicorn) | http://localhost:5000 |
| `gui` | Streamlit-brugerfladen | http://localhost:8501 |

Åbn http://localhost:8501 og log ind med testbrugeren **`demo` / `demo`**. Ved opstart opretter API'et selv databasen og tabellerne og lægger testbrugeren ind med fem spring. Skal du have en ren installation uden testdata, så fjern `command:`-linjen under `api` i [docker-compose.yml](docker-compose.yml).


## Sådan er det bygget op

### Arkitektur

Projektet er delt i fire lag. Hvert lag må kun kalde laget til højre for sig:

```
Streamlit (GUI)  ──HTTP/JSON──▶  Flask (API)  ──▶  Logic  ──▶  DB  ──▶  SQL Server
                                                     └──▶ Open-Meteo (sted + vejr)
```

| Lag | Mappe | Ansvar |
| --- | --- | --- |
| **GUI** | `GUI/` | Brugerfladen i Streamlit. Taler kun med API'et via HTTP, gennem `GUI/api_client.py`. |
| **API** | `API/` | Flask-endpoints, login med signerede tokens, omsætning mellem JSON og objekter (`schemas.py`) og fejlhåndtering. |
| **Logic** | `Logic/` | Forretningslogikken: services for brugere, spring, vejr og deling. Kender hverken Flask eller Streamlit. |
| **DB** | `DB/` | Entiteter, repositories, forbindelsesopsætning og oprettelse af tabeller. Al databaseadgang ligger her. |

Designet følger SOLID:
- **Én opgave pr. klasse:** fx `UserService`, `JumpService`, `WeatherService` og `ShareService`.
- **Afhængigheder via abstraktioner:** services afhænger af abstrakte klasser (`UserRepository`, `JumpRepository`, `Geocoder`, `WeatherProvider`), ikke af konkrete klasser. Derfor kan testene bruge falske udgaver.
- **Ét sted at koble sammen:** de konkrete klasser kobles sammen ét sted, i `API/container.py`.

### Datamodel

Hver tabel i databasen har en tilsvarende klasse i `DB/models/`:

| Tabel | Klasse | Indhold |
| --- | --- | --- |
| `users` | `User` | brugernavn, hashet adgangskode (scrypt) og mail |
| `jumps` | `Jump` | ét spring: nummer, dato, sted, koordinater, højde, udstyr, type, beskrivelse og vurdering |
| `weather_reports` | `WeatherReport` | vejret ved et spring (højst ét pr. spring) |


### Mappestruktur

```
API/          Flask-app (create_app), routes/, login, JSON-schemas, fejlhåndtering, CLI (seed-demo)
DB/           models/ (entiteter), repositories/, config.py (forbindelse), bootstrap.py (tabeller)
Logic/        services/, adgangskode-hashing, integrations/ (Open-Meteo)
GUI/          app.py, views/ (sider), components/ (byggeklodser), static/ (baggrundsbillede)
tests/        logic/ og api/ (falske repositories), db/ (kræver SQL Server)
offline/      Python-pakker til netværk uden PyPI (Windows + Linux)
scripts/      download_packages.ps1 og install_offline.ps1
.env          demokonfiguration, committet med vilje så projektet kører med det samme
docker-compose.yml, Dockerfile.api, Dockerfile.gui
```

### Teknologivalg

| Valg | Hvorfor |
| --- | --- |
| **Python 3.12, uv** | Moderne Python; uv styrer pakker og `.venv` hurtigt og reproducerbart (`uv.lock`) |
| **Streamlit** | Hurtigt at bygge en brugerflade i ren Python |
| **Flask** | Et separat REST-API holder brugerfladen adskilt fra logikken, så den kan udskiftes |
| **SQL Server + SQLAlchemy** | En rigtig database i Docker; SQLAlchemy mapper tabeller til Python-klasser |
| **Open-Meteo** | Gratis, ingen nøgle, og har historisk vejr, fordi spring ofte logges dage senere |
| **Folium / OpenStreetMap** | Gratis kort uden nøgle |
| **Docker Compose** | Hele produktet, inklusive databasen, starter med én kommando |


