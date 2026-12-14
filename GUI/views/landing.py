"""Feature 1 + 2: front page with background picture, navbar and a centered login box."""

import streamlit as st

from GUI import state
from GUI.api_client import ApiError
from GUI.components import navbar
from GUI.components.create_user import create_user_dialog
from GUI.components.style import apply_landing_background


def render() -> None:
    apply_landing_background()
    navbar.render_logged_out()

    _, middle, _ = st.columns([1, 1.2, 1])
    with middle, st.container(key="login_box"):
        st.markdown("#### Log in to your logbook")
        with st.form("login_form", border=False):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log in", type="primary", width="stretch")
        if submitted:
            _log_in(username, password)
        if st.button("No account yet? Create user", key="login_create_user", width="stretch"):
            create_user_dialog()


def _log_in(username: str, password: str) -> None:
    try:
        result = state.client().login(username, password)
    except ApiError as exc:
        st.error(str(exc))
        return
    state.log_in(result["token"], result["user"])
    state.flash(f"Welcome back, {result['user']['username']}!", icon="🪂")
    st.rerun()
