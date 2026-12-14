from flask import Blueprint, request

from API.auth import current_user_id, login_required
from API.routes import services
from API.schemas import user_to_dict

bp = Blueprint("users", __name__, url_prefix="/users")


@bp.get("/me")
@login_required
def me():
    return user_to_dict(services().users.get(current_user_id()))


@bp.put("/me")
@login_required
def update_me():
    body = request.get_json(silent=True) or {}
    user = services().users.update_profile(
        current_user_id(),
        username=body.get("username"),
        password=body.get("password"),
        email=body.get("email"),
    )
    return user_to_dict(user)
