"""Flask API. Start with `uv run flask --app API run`."""

import logging
import os  # tillade Python at læse vores os.env for lokal miljø variabler"""
from typing import Any

from dotenv import load_dotenv
from flask import Flask

# Nedstående imports er fra vores API mappe som init skal kende for at kunne køre"""
from API.cli import register_cli  # tilføjer muligheden for seed-demo"""
from API.container import ServiceContainer, build_container  # Laver services såsom users, vejr"""
from API.errors import register_error_handlers  # Lave fejl ind til JSON fejl"""
from API.extensions import db  # Importere database funktioner"""

# Her har vi alle vores ruting fra URL (HTTP) kald,
# kommer fra API.routers.init.register_blueprints"
from API.routes import register_blueprints

# Det her betyder vi kan sætte en test DB up"""
from DB.bootstrap import create_tables, ensure_database
from DB.config import DatabaseSettings  # COnfiguere ens database"""

"""For at starte appen skal vi have en function der hedder create_app som initiates det hele """
""" Det her betyder at vi kan starte app i forskellige configurationer,
herunder starter vi i test_config"""
def create_app(
    test_config: dict[str, Any] | None = None, container: ServiceContainer | None = None
) -> Flask:
    load_dotenv()
    logging.basicConfig(level=logging.INFO)

    # Metoden betyder at den kan tage et input i format test_config eller ingen ting.
    # Det samme med service container"""

    # Det her er hvad vi kalder vores app, som er API som den bruger til at finde
    # vores mappen struktur"""
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-secret"),
        TOKEN_MAX_AGE_SECONDS=int(os.getenv("TOKEN_MAX_AGE_SECONDS", "86400")),
        BOOTSTRAP_DB=True,
    )
    if test_config:
        app.config.update(test_config)

    if container is None:
        settings = DatabaseSettings.from_env()
        app.config["SQLALCHEMY_DATABASE_URI"] = settings.url().render_as_string(hide_password=False)
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}
        db.init_app(app)
        if app.config["BOOTSTRAP_DB"]:
            ensure_database(settings)
            with app.app_context():
                create_tables(db.engine)
        container = build_container(db.session)

    # Det her er vigtigt da det fortæller vores API hvordan vi kommunikere med vores backend
    # via vores services filer."""
    app.extensions["services"] = container
    register_blueprints(app)
    register_error_handlers(app)
    register_cli(app)
    return app
