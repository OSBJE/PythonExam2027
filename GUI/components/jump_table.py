"""Feature 3 + 5: table of jumps with sort and search. Clicking a row opens the pop-up."""

import pandas as pd
import streamlit as st

from GUI import state
from GUI.api_client import ApiClient
from GUI.components.jump_dialog import request_open

TABLE_VERSION = "jump_table_version"
SORT_OPTIONS = {"Highest jump nr first": True, "Lowest jump nr first": False}


def render(api: ApiClient) -> None:
    st.subheader("📒 Logbook")
    c1, c2 = st.columns([2, 1])
    search = c1.text_input("Search jump nr", placeholder="e.g. 42", key="jump_search").strip()
    sort_label = c2.selectbox("Sort", list(SORT_OPTIONS), key="jump_sort")

    if search and not search.isdigit():
        st.warning("Search by jump number: use digits only.")
        return

    jumps = api.list_jumps(descending=SORT_OPTIONS[sort_label], search=search)
    if not jumps:
        st.info(f"No jump #{search} in your logbook." if search else "Your logbook is empty.")
        return

    table = pd.DataFrame(
        {
            "Jump nr": [j["jump_number"] for j in jumps],
            "Date": [j["jump_date"] for j in jumps],
            "Altitude (ft)": [j["altitude_ft"] for j in jumps],
            "Jump type": [j["jump_type"] for j in jumps],
        }
    )
    ids = [j["id"] for j in jumps]
    key = f"jump_table_{state.version(TABLE_VERSION)}"
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        key=key,
        on_select=lambda: _on_select(key, ids),
        selection_mode="single-row",
        column_config={
            "Jump nr": st.column_config.NumberColumn(format="#%d"),
            "Altitude (ft)": st.column_config.NumberColumn(format="%d ft"),
        },
    )
    st.caption("Click a row to see the map, the weather and to rate the jump.")


def _on_select(key: str, ids: list[int]) -> None:
    rows = st.session_state[key]["selection"]["rows"]
    if rows:
        request_open(ids[rows[0]])
        # A fresh table key clears the selection, so the pop-up does not open again by itself.
        state.bump(TABLE_VERSION)
