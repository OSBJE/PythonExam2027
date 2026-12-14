"""Feature 4: the "add a new jump" box at the top of the front page.

The weather is fetched manually: "Fetch weather" calls the API with the location and date, and
the result is saved together with the jump when the user presses "Save jump".
"""

from datetime import date

import streamlit as st

from GUI import state
from GUI.api_client import ApiClient, ApiError
from GUI.components.weather_view import render_weather

FORM_VERSION = "jump_form_version"
PREVIEW_KEY = "weather_preview"
DEFAULT_ALTITUDE_FT = 13000


def render(api: ApiClient, jump_types: list[str]) -> None:
    form_id = f"jump_form_{state.version(FORM_VERSION)}"
    with st.container(border=True):
        st.subheader("➕ Add a new jump")
        with st.form(form_id, border=False):
            c1, c2, c3 = st.columns(3)
            number = c1.number_input(
                "Jump nr", min_value=1, value=api.next_jump_number(), step=1
            )
            day = c2.date_input("Date", value=date.today(), format="YYYY-MM-DD")
            altitude = c3.number_input(
                "Altitude (ft)", min_value=0, value=DEFAULT_ALTITUDE_FT, step=500
            )
            c4, c5 = st.columns(2)
            location = c4.text_input("Location", placeholder="Town or drop zone, e.g. Gryttjom")
            jump_type = c5.selectbox("Jump type", jump_types)
            equipment = st.text_input("Equipment", placeholder="Canopy, container, suit…")
            description = st.text_area("Description", placeholder="How did it go?")
            b1, b2 = st.columns(2)
            fetch = b1.form_submit_button("🌤️ Fetch weather", width="stretch")
            save = b2.form_submit_button("💾 Save jump", type="primary", width="stretch")

        location = location.strip()
        if fetch:
            _fetch_weather(api, location, day)

        weather = _render_preview(location, day)

        if save:
            _save(
                api,
                {
                    "jump_number": int(number),
                    "jump_date": day.isoformat(),
                    "location": location,
                    "altitude_ft": int(altitude),
                    "equipment": equipment,
                    "jump_type": jump_type,
                    "description": description,
                    "weather": weather,
                },
            )


def _fetch_weather(api: ApiClient, location: str, day: date) -> None:
    if not location:
        st.warning("Enter a location first, then fetch the weather.")
        return
    try:
        with st.spinner("Asking the weather service…"):
            data = api.weather(location, day)
    except ApiError as exc:
        st.session_state.pop(PREVIEW_KEY, None)
        st.warning(f"No weather data: {exc}")
        return
    st.session_state[PREVIEW_KEY] = {"location": location, "date": day.isoformat(), "data": data}


def _render_preview(location: str, day: date) -> dict | None:
    """Show fetched weather. Returns it only if it still matches the location and date."""
    preview = st.session_state.get(PREVIEW_KEY)
    if not preview:
        st.caption("Tip: press “Fetch weather” to add the weather for this location and date.")
        return None
    matches = preview["location"] == location and preview["date"] == day.isoformat()
    data = preview["data"]
    st.markdown(f"**Weather at {data['place']['label']}** on {preview['date']}")
    render_weather(data)
    if not matches:
        st.info("Location or date changed since the weather was fetched. Fetch it again.")
        return None
    return data


def _save(api: ApiClient, payload: dict) -> None:
    try:
        jump = api.create_jump(payload)
    except ApiError as exc:
        st.error(f"Could not save the jump: {exc}")
        return
    st.session_state.pop(PREVIEW_KEY, None)
    state.bump(FORM_VERSION)  # new form key = empty form with the next jump number
    state.flash(f"Jump #{jump['jump_number']} saved to your logbook.")
    st.rerun()
