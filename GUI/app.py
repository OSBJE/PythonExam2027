"""Streamlit entry point: `uv run streamlit run GUI/app.py`."""

import streamlit as st
from dotenv import load_dotenv

from GUI import state
from GUI.api_client import ApiError
from GUI.components import navbar
from GUI.components.style import apply_base_style
from GUI.views import home, landing, profile


def main() -> None:
    load_dotenv()
    st.set_page_config(page_title="Skydive Logbook", page_icon="🪂", layout="wide")
    apply_base_style()
    state.show_flashes()

    try:
        if not state.is_logged_in():
            landing.render()
            return
        navbar.render_logged_in()
        if state.current_page() == state.PAGE_PROFILE:
            profile.render()
        else:
            home.render()
    except ApiError as exc:
        if exc.is_unauthorized and state.is_logged_in():
            state.log_out("Your session expired. Please log in again.")
            st.rerun()
        st.error(f"⚠️ {exc}")


main()
