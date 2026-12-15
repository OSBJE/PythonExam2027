"""Token based login: /auth/login returns a signed token, other routes require it."""

from collections.abc import Callable #Det her er en function som vi kan kalde senere
from functools import wraps

from flask import current_app, g, request #Vi har 3 objekter i vores app: vores app, g som memory og request som HTTP
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from Logic.errors import AuthenticationError

_SALT = "skydive-logbook-auth"


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=_SALT)


def issue_token(user_id: int) -> str:
    return _serializer().dumps({"uid": user_id})

#Laver vores login token.
def read_token(token: str) -> int:
    try:
        data = _serializer().loads(token, max_age=current_app.config["TOKEN_MAX_AGE_SECONDS"])
    except SignatureExpired as exc:
        raise AuthenticationError("Your session expired. Log in again.") from exc
    except BadSignature as exc:
        raise AuthenticationError("Invalid login token.") from exc
    return int(data["uid"])

#Den her metode bliver wrapper så vi kan se tilhørende log ind data.
def login_required[F: Callable](view: F) -> F:
    @wraps(view) #Her fortæller vi at det her er the decorator function som skal kaldes ved vores HTTP kald
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        scheme, _, token = header.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise AuthenticationError("Log in first.")
        g.user_id = read_token(token)
        return view(*args, **kwargs)

    #login_required er endelig bare en wrapper kalles som returnere vores wrapper som cheaker om de er logget ind.

    return wrapper  # type: ignore[return-value]


def current_user_id() -> int:
    return g.user_id
