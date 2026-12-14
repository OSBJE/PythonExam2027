"""Turns exceptions into JSON error responses: {"error": <kind>, "message": <text>}."""

import logging

from flask import Flask
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException

from Logic.errors import (
    AuthenticationError,
    ConflictError,
    ExternalServiceError,
    LogbookError,
    NotFoundError,
    ValidationError,
)

log = logging.getLogger(__name__)

STATUS_BY_ERROR: dict[type[LogbookError], tuple[int, str]] = {
    ValidationError: (400, "validation_error"),
    AuthenticationError: (401, "unauthorized"),
    NotFoundError: (404, "not_found"),
    ConflictError: (409, "conflict"),
    ExternalServiceError: (502, "external_service_error"),
}


def _body(kind: str, message: str) -> dict[str, str]:
    return {"error": kind, "message": message}


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(LogbookError)
    def handle_logbook_error(exc: LogbookError):
        status, kind = STATUS_BY_ERROR.get(type(exc), (400, "error"))
        return _body(kind, str(exc)), status

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(exc: IntegrityError):
        from API.extensions import db

        db.session.rollback()
        log.info("Integrity error: %s", exc)
        return _body("conflict", "That entry already exists."), 409

    @app.errorhandler(HTTPException)
    def handle_http_error(exc: HTTPException):
        return _body(exc.name.lower().replace(" ", "_"), exc.description or exc.name), exc.code

    @app.errorhandler(Exception)
    def handle_unexpected(exc: Exception):
        log.exception("Unhandled error")
        return _body("internal_error", "Something went wrong on the server."), 500
