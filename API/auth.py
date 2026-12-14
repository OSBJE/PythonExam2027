"""Token based login: /auth/login returns a signed token, other routes require it."""

from collections.abc import Callable
from functools import wraps

from flask import current_app, g, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from Logic.errors import AuthenticationError

_SALT = "skydive-logbook-auth"


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=_SALT)


def issue_token(user_id: int) -> str:
    return _serializer().dumps({"uid": user_id})


def read_token(token: str) -> int:
    try:
        data = _serializer().loads(token, max_age=current_app.config["TOKEN_MAX_AGE_SECONDS"])
    except SignatureExpired as exc:
        raise AuthenticationError("Your session expired. Log in again.") from exc
    except BadSignature as exc:
        raise AuthenticationError("Invalid login token.") from exc
    return int(data["uid"])


def login_required[F: Callable](view: F) -> F:
    @wraps(view)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        scheme, _, token = header.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise AuthenticationError("Log in first.")
        g.user_id = read_token(token)
        return view(*args, **kwargs)

    return wrapper  # type: ignore[return-value]


def current_user_id() -> int:
    return g.user_id
