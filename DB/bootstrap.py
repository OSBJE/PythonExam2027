"""Creates the database (if missing) and all tables. Runs when the API starts.

No migrations before first deployment (see AGENTSPY.md), so create_all() is enough.
"""

import logging
import time

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError

from DB import models  # noqa: F401  (registers every entity on Base.metadata)
from DB.base import Base
from DB.config import DatabaseSettings

log = logging.getLogger(__name__)


def ensure_database(settings: DatabaseSettings, *, attempts: int = 30, delay: float = 2.0) -> None:
    """Create the database on the server if it does not exist.

    Retries while SQL Server is still starting (common right after `docker run`).
    """
    engine = create_engine(settings.url("master"), isolation_level="AUTOCOMMIT")
    try:
        for attempt in range(1, attempts + 1):
            try:
                with engine.connect() as conn:
                    conn.execute(
                        text(
                            "IF DB_ID(:name) IS NULL "
                            "BEGIN DECLARE @sql NVARCHAR(300) = "
                            "N'CREATE DATABASE ' + QUOTENAME(:name); EXEC (@sql) END"
                        ),
                        {"name": settings.name},
                    )
                return
            except DBAPIError as exc:
                if attempt == attempts:
                    raise
                log.warning("Database not reachable yet (%s/%s): %s", attempt, attempts, exc)
                time.sleep(delay)
    finally:
        engine.dispose()


def create_tables(engine: Engine) -> None:
    Base.metadata.create_all(engine)


def drop_tables(engine: Engine) -> None:
    Base.metadata.drop_all(engine)
