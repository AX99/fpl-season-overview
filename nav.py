"""
Navigation helpers: page routing and breadcrumb.

Page keys: "welcome" | "setup" | "chart"
"""

import streamlit as st

_PAGES = [
    ("welcome", "Find league"),
    ("setup",   "Configure"),
    ("chart",   "Visualisation"),
]


def go(page: str) -> None:
    """Navigate to a page and trigger a rerun."""
    st.session_state["page"] = page
    st.rerun()


def current_page() -> str:
    return st.session_state.get("page", "welcome")


def render_breadcrumb() -> None:
    """
    Render a lightweight step indicator showing the current page.
    Uses opacity rather than colour so it adapts to both day/night themes.
    """
    parts = []
    for key, label in _PAGES:
        active = key == current_page()
        style  = "font-weight:500;" if active else "opacity:0.38;"
        parts.append(f'<span style="{style}">{label}</span>')

    sep  = ' <span style="opacity:0.22; margin:0 4px;">›</span> '
    html = sep.join(parts)
    st.markdown(
        f'<div style="font-size:12px;letter-spacing:0.02em;margin-bottom:20px;">'
        f'{html}</div>',
        unsafe_allow_html=True,
    )
