"""Feature 3: the logged-in front page. Add-jump box on top, last jump, then the logbook table."""

import streamlit as st

from GUI import state
from GUI.components import jump_form, jump_table, latest_jump
from GUI.components.jump_dialog import open_if_requested


def render() -> None:
    api = state.client()
    meta = api.meta()
    jump_form.render(api, meta["jump_types"])
    st.divider()
    latest_jump.render(api)
    st.divider()
    jump_table.render(api)
    open_if_requested()
