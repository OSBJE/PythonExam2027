"""Flask API. Start with `uv run flask --app API run`."""

import logging
import os
from typing import Any

from dotenv import load_dotenv
from flask import Flask

from API.cli import register_cli
from API.container import ServiceContainer, build_container
from API.errors import register_error_handlers
from API.extensions import db
from API.routes import register_blueprints
from DB.bootstrap import create_tables, ensure_database
from DB.config import DatabaseSettings


def create_app(
    test_config: dict[str, Any] | None = None, container: ServiceContainer | None = None
) -> Flask:
    """App factory. Tests pass their own `container` (with fakes) and no database is touched."""
    load_dotenv()
    logging.basicConfig(level=logging.INFO)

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
        app.config["SQLALCHEMY_DATABASE_URI"] = settings.url().render_as_string(
            hide_password=False
        )
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}
        db.init_app(app)
        if app.config["BOOTSTRAP_DB"]:
            ensure_database(settings)
            with app.app_context():
                create_tables(db.engine)
        container = build_container(db.session)

    app.extensions["services"] = container
    register_blueprints(app)
    register_error_handlers(app)
    register_cli(app)
    return app
