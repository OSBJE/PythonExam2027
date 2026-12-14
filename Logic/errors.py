class LogbookError(Exception):
    """Base class for every error the business logic raises on purpose."""


class ValidationError(LogbookError):
    pass


class AuthenticationError(LogbookError):
    pass


class NotFoundError(LogbookError):
    pass


class ConflictError(LogbookError):
    pass


class ExternalServiceError(LogbookError):
    """An external API (weather, geocoding) failed or could not be reached."""
