"""Shows a weather dict from the API (preview or stored report) as a row of metrics."""

import streamlit as st

COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def _wind(weather: dict) -> str:
    speed = weather.get("wind_speed_kmh")
    if speed is None:
        return "–"
    direction = weather.get("wind_direction_deg")
    suffix = f" {COMPASS[round(direction / 45) % 8]}" if direction is not None else ""
    return f"{speed:.0f} km/h{suffix}"


def _value(value, fmt: str) -> str:
    return "–" if value is None else fmt.format(value)


def render_weather(weather: dict | None) -> None:
    if not weather:
        st.caption("No weather data was saved for this jump.")
        return
    cols = st.columns(4)
    cols[0].metric("Conditions", weather.get("summary") or "–")
    cols[1].metric("Temperature", _value(weather.get("temperature_c"), "{:.1f} °C"))
    cols[2].metric("Wind", _wind(weather))
    cols[3].metric("Cloud cover", _value(weather.get("cloud_cover_pct"), "{} %"))
    observed = weather.get("observed_at")
    source = weather.get("source") or "open-meteo"
    if observed:
        st.caption(f"Observed {observed.replace('T', ' ')} local time · source: {source}")
