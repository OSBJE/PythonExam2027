"""Top navigation bar. Logged in: a profile menu on the right with Edit profile and Log out."""

import streamlit as st

from GUI import state
from GUI.components.create_user import create_user_dialog

TITLE = "### 🪂 Skydive Logbook"


def render_logged_out() -> None:
    with st.container(key="navbar"):
        left, right = st.columns([5, 1], vertical_alignment="center")
        left.markdown(TITLE)
        if right.button("Create user", key="nav_create_user", width="stretch"):
            create_user_dialog()


def render_logged_in() -> None:
    user = state.current_user()
    with st.container(key="navbar"):
        left, right = st.columns([5, 1], vertical_alignment="center")
        left.markdown(TITLE)
        with right.popover(f"👤 {user.get('username', 'Profile')}", width="stretch"):
            if st.button("✏️ Edit profile", key="nav_profile", width="stretch"):
                state.go_to(state.PAGE_PROFILE)
                st.rerun()
            if st.button("🏠 My logbook", key="nav_home", width="stretch"):
                state.go_to(state.PAGE_HOME)
                st.rerun()
            if st.button("🚪 Log out", key="nav_logout", width="stretch"):
                state.log_out("You are logged out. Blue skies!")
                st.rerun()
