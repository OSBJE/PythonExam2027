"""Feature 7: edit profile (username, mail, password)."""

import streamlit as st

from GUI import state
from GUI.api_client import ApiError


def render() -> None:
    api = state.client()
    user = api.me()
    _, middle, _ = st.columns([1, 2, 1])
    with middle, st.container(border=True):
        st.subheader("✏️ Edit profile")
        with st.form("profile_form", border=False):
            username = st.text_input("Username", value=user["username"])
            email = st.text_input("Mail", value=user.get("email") or "")
            password = st.text_input(
                "New password", type="password", help="Leave empty to keep your password."
            )
            save = st.form_submit_button("Save profile", type="primary", width="stretch")
        if save:
            try:
                updated = api.update_profile(
                    username=username, email=email, password=password or None
                )
            except ApiError as exc:
                st.error(str(exc))
            else:
                state.set_user(updated)
                state.flash("Profile saved.")
                state.go_to(state.PAGE_HOME)
                st.rerun()
        if st.button("← Back to my logbook", width="stretch"):
            state.go_to(state.PAGE_HOME)
            st.rerun()
