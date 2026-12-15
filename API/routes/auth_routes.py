from flask import Blueprint, request

from API.auth import issue_token
from API.routes import services
from API.schemas import user_to_dict

bp = Blueprint("auth", __name__, url_prefix="/auth")

"""Simple normal måde at registere sig i systemet på"""
@bp.post("/register")
def register():
    body = request.get_json(silent=True) or {}
    user = services().users.register(
        username=str(body.get("username") or ""),
        password=str(body.get("password") or ""),
        email=body.get("email"),
    )
    return user_to_dict(user), 201

"""Lad dig logge ind og giver dig en identication token"""
@bp.post("/login")
def login():
    body = request.get_json(silent=True) or {}
    user = services().users.authenticate(
        str(body.get("username") or ""), str(body.get("password") or "")
    )
    return {"token": issue_token(user.id), "user": user_to_dict(user)}
