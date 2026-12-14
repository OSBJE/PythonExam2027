import inspect
from collections.abc import Callable
from typing import Any

import streamlit as st


def dialog(title: str, **options: Any) -> Callable:
    """st.dialog, passing only the options this Streamlit version supports (e.g. on_dismiss)."""
    supported = inspect.signature(st.dialog).parameters
    return st.dialog(title, **{k: v for k, v in options.items() if k in supported})
