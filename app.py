"""
FPL Mini-League Bump Chart — entry point.

Run with:  streamlit run app.py
"""

import streamlit as st

# set_page_config must be the first Streamlit call in the script.
st.set_page_config(
    page_title="FPL Season Overview",
    page_icon="⚽",
    layout="wide",
)

from nav import current_page
from pages.visualisation import render_visualisation
from pages.welcome import render_welcome
from pages.setup import render_setup
from theme import inject_theme, render_header
from url_state import read_url


def main() -> None:
    inject_theme()
    render_header()

    # Initialise league_ids from URL on first load
    if "league_ids" not in st.session_state:
        url_state = read_url()
        st.session_state["league_ids"] = url_state["league_ids"] or []

    page = current_page()
    _ROUTES = {
        "welcome": render_welcome,
        "setup":   render_setup,
        "chart":   render_visualisation,
    }
    _ROUTES.get(page, render_welcome)()


if __name__ == "__main__":
    main()
