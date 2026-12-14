"""Overview of the jumper's last jump, with a share (copy to clipboard) function."""

import streamlit as st

from GUI.api_client import ApiClient
from GUI.components.jump_dialog import request_open
from GUI.components.share import render_share


def render(api: ApiClient) -> None:
    st.subheader("🕑 Your last jump")
    jump = api.latest_jump()
    if jump is None:
        st.info("No jumps logged yet. Add your first jump above.")
        return
    with st.container(border=True, key="latest_jump"):
        cols = st.columns([0.8, 1.3, 1.2, 1.1, 2.2])
        cols[0].metric("Jump nr", f"#{jump['jump_number']}")
        cols[1].metric("Date", jump["jump_date"])
        altitude = jump.get("altitude_ft")
        cols[2].metric("Altitude", f"{altitude:,} ft" if altitude is not None else "–")
        cols[3].metric("Type", jump["jump_type"])
        cols[4].metric("Location", jump["location"])
        b1, b2, _ = st.columns([1, 1, 3])
        with b1.popover("📋 Share", width="stretch"):
            render_share(api, jump["id"])
        if b2.button("🔍 Details", key="latest_details", width="stretch"):
            request_open(jump["id"])
            st.rerun()
