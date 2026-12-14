"""Page styling: base CSS and the landing-page background picture."""

import base64
from pathlib import Path

import streamlit as st

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
BACKGROUND_NAMES = ("background.jpg", "background.jpeg", "background.png", "background.webp")
_MIME = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp"}

# Shown when GUI/static/background.* is missing: a plain sky gradient.
FALLBACK_BACKGROUND = "linear-gradient(180deg, #4dabf7 0%, #a5d8ff 55%, #e7f5ff 100%)"

BASE_CSS = """
<style>
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.2rem; }
.st-key-navbar {
    background: rgba(255, 255, 255, 0.95);
    border-radius: 12px;
    padding: 0.4rem 1rem;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
    margin-bottom: 1rem;
}
.st-key-navbar h3 { margin: 0; padding: 0.3rem 0; }
.st-key-latest_jump [data-testid="stMetricValue"] { font-size: 1.5rem; }
.st-key-login_box {
    background: rgba(255, 255, 255, 0.93);
    border-radius: 16px;
    padding: 1.5rem 1.5rem 1rem 1.5rem;
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.25);
    margin-top: 12vh;
}
</style>
"""


def apply_base_style() -> None:
    st.markdown(BASE_CSS, unsafe_allow_html=True)


def _background_css_value() -> str:
    for name in BACKGROUND_NAMES:
        path = STATIC_DIR / name
        if path.is_file():
            encoded = base64.b64encode(path.read_bytes()).decode("ascii")
            mime = _MIME[path.suffix.lower()]
            return f'url("data:image/{mime};base64,{encoded}") center / cover no-repeat fixed'
    return FALLBACK_BACKGROUND


def apply_landing_background() -> None:
    st.markdown(
        f"<style>.stApp {{ background: {_background_css_value()}; }}</style>",
        unsafe_allow_html=True,
    )
