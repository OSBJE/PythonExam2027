from flask import Blueprint, request

from API.auth import current_user_id, login_required
from API.routes import services
from API.schemas import jump_detail, jump_summary, parse_new_jump, parse_rating
from Logic.errors import ValidationError

#Her bliver der different the string som er xxx/jumps/@bp.get"""
#Det fungere samme med flask og lader os lave forskellige end points i applicationen"""
bp = Blueprint("jumps", __name__, url_prefix="/jumps")


@bp.get("")
@login_required #All steder med @login_required call in function in auth.py"""
def list_jumps():
    sort = request.args.get("sort", "desc").lower()
    if sort not in ("asc", "desc"):
        raise ValidationError("sort must be 'asc' or 'desc'.")
    search = request.args.get("search", "").strip()
    try:
        number = int(search) if search else None
    except ValueError as exc:
        raise ValidationError("Search by jump number (digits only).") from exc
    jumps = services().jumps.list_jumps(
        current_user_id(), descending=sort == "desc", jump_number=number
    )
    return {"jumps": [jump_summary(j) for j in jumps]}


@bp.get("/latest")
@login_required
def latest():
    jump = services().jumps.latest_jump(current_user_id())
    return {"jump": jump_detail(jump) if jump else None}


@bp.get("/next-number")
@login_required
def next_number():
    return {"next_number": services().jumps.next_jump_number(current_user_id())}


@bp.post("")
@login_required
def create():
    data = parse_new_jump(request.get_json(silent=True) or {})
    jump = services().jumps.create_jump(current_user_id(), data)
    return jump_detail(jump), 201


@bp.get("/<int:jump_id>")
@login_required
def detail(jump_id: int):
    return jump_detail(services().jumps.get_jump(current_user_id(), jump_id))


@bp.patch("/<int:jump_id>/rating")
@login_required
def rate(jump_id: int):
    body = request.get_json(silent=True) or {}
    jump = services().jumps.rate_jump(current_user_id(), jump_id, parse_rating(body.get("rating")))
    return jump_detail(jump)


@bp.get("/<int:jump_id>/share")
@login_required
def share(jump_id: int):
    jump = services().jumps.get_jump(current_user_id(), jump_id)
    return {"text": services().share.format(jump)}
