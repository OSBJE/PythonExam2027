"""Feature 8: "Create user" pop-up. No field checks, as the spec asks (demo)."""

import streamlit as st

from GUI import state
from GUI.api_client import ApiError
from GUI.components.dialogs import dialog


@dialog("Create user")
def create_user_dialog() -> None:
    with st.form("create_user_form", border=False):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        email = st.text_input("Mail")
        submitted = st.form_submit_button("Create user", type="primary", width="stretch")
    if not submitted:
        return
    try:
        state.client().register(username, password, email)
    except ApiError as exc:
        st.error(str(exc))
        return
    state.flash(f"User '{username}' created. You can log in now.")
    st.rerun()
