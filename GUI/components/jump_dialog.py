"""Feature 6: pop-up with the map, the weather and a smiley rating for one jump."""

import folium
import streamlit as st
from streamlit_folium import st_folium

from GUI import state
from GUI.api_client import ApiError
from GUI.components.dialogs import dialog
from GUI.components.share import render_share
from GUI.components.weather_view import render_weather

OPEN_KEY = "open_jump_id"
LABEL_KEY = "dialog_jump_label"
RATING_LABELS = {"Sad": "😞 Sad", "Neutral": "😐 Neutral", "Happy": "😀 Happy"}


def request_open(jump_id: int) -> None:
    """Ask for the pop-up on the next script run (safe to call from widget callbacks)."""
    st.session_state[OPEN_KEY] = jump_id


def open_if_requested() -> None:
    jump_id = st.session_state.pop(OPEN_KEY, None)
    if jump_id is not None:
        _jump_dialog(jump_id)


def _notify_saved() -> None:
    label = st.session_state.pop(LABEL_KEY, "Jump")
    state.flash(f"{label} is saved in your logbook.", icon="💾")


@dialog("Jump details", width="large", on_dismiss=_notify_saved)
def _jump_dialog(jump_id: int) -> None:
    api = state.client()
    try:
        jump = api.get_jump(jump_id)
    except ApiError as exc:
        st.error(str(exc))
        return
    st.session_state[LABEL_KEY] = f"Jump #{jump['jump_number']}"

    st.markdown(f"### 🪂 Jump #{jump['jump_number']} · {jump['jump_date']}")
    left, right = st.columns([3, 2])
    with left:
        _render_map(jump)
    with right:
        altitude = jump.get("altitude_ft")
        st.markdown(
            "\n".join(
                [
                    f"**Location:** {jump['location']}",
                    f"**Altitude:** {f'{altitude:,} ft' if altitude is not None else '–'}",
                    f"**Jump type:** {jump['jump_type']}",
                    f"**Equipment:** {jump.get('equipment') or '–'}",
                ]
            ).replace("\n", "  \n")
        )
        if jump.get("description"):
            st.markdown(f"**Description:**  \n{jump['description']}")

    st.markdown("#### 🌤️ Weather")
    render_weather(jump.get("weather"))

    st.markdown("#### How was the jump?")
    choice = st.segmented_control(
        "Rating",
        options=list(RATING_LABELS),
        format_func=RATING_LABELS.get,
        default=jump.get("rating"),
        key=f"rating_{jump_id}",
        label_visibility="collapsed",
    )
    if choice != jump.get("rating"):
        try:
            api.rate_jump(jump_id, choice)
            # Inline, not a toast: a toast sits on top of the dialog's close button.
            st.caption("⭐ Rating saved.")
        except ApiError as exc:
            st.error(f"Could not save the rating: {exc}")

    with st.expander("📋 Share this jump"):
        render_share(api, jump_id)

    if st.button("Close", type="primary", width="stretch"):
        _notify_saved()
        st.rerun()


def _render_map(jump: dict) -> None:
    lat, lon = jump.get("latitude"), jump.get("longitude")
    if lat is None or lon is None:
        st.info("No map: the location had no coordinates. Fetch the weather when logging a jump.")
        return
    fmap = folium.Map(location=[lat, lon], zoom_start=11, tiles="OpenStreetMap")
    folium.Marker(
        [lat, lon],
        tooltip=jump["location"],
        icon=folium.Icon(color="red", icon="plane", prefix="fa"),
    ).add_to(fmap)
    st_folium(
        fmap,
        height=300,
        use_container_width=True,
        returned_objects=[],
        key=f"map_{jump['id']}",
    )
