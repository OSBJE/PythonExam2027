from flask import Blueprint

from DB.models import JumpRating, JumpType

bp = Blueprint("meta", __name__)


@bp.get("/health")
def health():
    return {"status": "ok"}


@bp.get("/meta")
def meta():
    """Choices the UI needs for drop-down lists, so it never imports DB or Logic."""
    return {
        "jump_types": [t.value for t in JumpType],
        "ratings": [r.value for r in JumpRating],
    }
