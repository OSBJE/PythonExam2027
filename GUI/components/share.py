import streamlit as st

from GUI.api_client import ApiClient, ApiError


def render_share(api: ApiClient, jump_id: int) -> None:
    """Share text in a code box. Its copy icon (top right) puts the text on the clipboard."""
    try:
        text = api.share_text(jump_id)
    except ApiError as exc:
        st.warning(f"Could not build the share text: {exc}")
        return
    st.code(text, language=None, wrap_lines=True)
    st.caption("Click the copy icon in the box to copy the jump to your clipboard.")
