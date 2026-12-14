"""Helpers around st.session_state: login token, current page, one-shot toasts."""

import os

import streamlit as st

from GUI.api_client import ApiClient

PAGE_HOME = "home"
PAGE_PROFILE = "profile"


def api_url() -> str:
    return os.getenv("API_URL", "http://127.0.0.1:5000")


def client() -> ApiClient:
    return ApiClient(api_url(), token=st.session_state.get("token"))


def is_logged_in() -> bool:
    return bool(st.session_state.get("token"))


def log_in(token: str, user: dict) -> None:
    st.session_state["token"] = token
    st.session_state["user"] = user
    st.session_state["page"] = PAGE_HOME


def log_out(message: str | None = None) -> None:
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    if message:
        flash(message)


def current_user() -> dict:
    return st.session_state.get("user") or {}


def set_user(user: dict) -> None:
    st.session_state["user"] = user


def current_page() -> str:
    return st.session_state.get("page", PAGE_HOME)


def go_to(page: str) -> None:
    st.session_state["page"] = page


def flash(message: str, icon: str = "✅") -> None:
    """Queue a toast that survives the next st.rerun()."""
    st.session_state.setdefault("_toasts", []).append((message, icon))


def show_flashes() -> None:
    for message, icon in st.session_state.pop("_toasts", []):
        st.toast(message, icon=icon)


def bump(name: str) -> None:
    """Increase a counter used in widget keys; a new key resets that widget."""
    st.session_state[name] = st.session_state.get(name, 0) + 1


def version(name: str) -> int:
    return st.session_state.get(name, 0)
