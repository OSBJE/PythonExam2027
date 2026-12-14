"""Builds the SQL Server connection URL from environment variables.

This is the only place in the code base that knows how to connect to the database.
"""

import os
import re
from dataclasses import dataclass

from sqlalchemy.engine import URL

DEFAULT_DRIVER = "ODBC Driver 18 for SQL Server"
_DRIVER_PATTERN = re.compile(r"^ODBC Driver (\d+) for SQL Server$")


def detect_odbc_driver() -> str:
    """Return the newest installed "ODBC Driver NN for SQL Server", or the default name."""
    try:
        import pyodbc
    except ImportError:
        return DEFAULT_DRIVER
    versions = [
        (int(match.group(1)), name)
        for name in pyodbc.drivers()
        if (match := _DRIVER_PATTERN.match(name))
    ]
    return max(versions)[1] if versions else DEFAULT_DRIVER


@dataclass(frozen=True)
class DatabaseSettings:
    host: str
    port: int
    name: str
    user: str
    password: str
    driver: str

    @classmethod
    def from_env(cls) -> "DatabaseSettings":
        return cls(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "1433")),
            name=os.getenv("DB_NAME", "PythonExam"),
            user=os.getenv("DB_USER", "sa"),
            password=os.getenv("DB_PASSWORD", ""),
            driver=os.getenv("DB_DRIVER") or detect_odbc_driver(),
        )

    def url(self, database: str | None = None) -> URL:
        """mssql+pyodbc URL. Pass database="master" for server-level work."""
        return URL.create(
            "mssql+pyodbc",
            username=self.user,
            password=self.password,
            host=self.host,
            port=self.port,
            database=database or self.name,
            query={"driver": self.driver, "TrustServerCertificate": "yes"},
        )
