"""
Page 1 — Welcome.

Responsibilities:
  - Entry method selection (league ID or manager ID).
  - Add one or more leagues to session state.
  - Once leagues are loaded, offer "Continue to setup →".
"""

import streamlit as st

from config import MANAGER_ID_HELP
from fpl_api import fetch_league_data, fetch_manager_leagues
from nav import go, render_breadcrumb


def render_welcome() -> None:
    render_breadcrumb()

    st.subheader("Find your league")
    st.caption(
        "Enter your FPL League ID or Manager ID to load your mini-league. "
        "You can add multiple leagues."
    )
    st.divider()

    entry_method = st.radio(
        "How would you like to add a league?",
        ["Enter a League ID", "Look up by my FPL Manager ID"],
        horizontal=True,
    )

    if entry_method == "Look up by my FPL Manager ID":
        _add_by_manager_id()
    else:
        _add_by_league_id()

    # ── Loaded leagues summary ────────────────────────────────────────────────
    active_ids: list[int] = st.session_state.get("league_ids", [])
    if not active_ids:
        return

    st.divider()
    st.write(f"**{len(active_ids)} league{'s' if len(active_ids) != 1 else ''} loaded:**")

    for lid in active_ids:
        col_name, col_rm = st.columns([5, 1])
        with col_name:
            try:
                name = fetch_league_data(lid)["name"]
            except Exception:
                name = f"League {lid}"
            st.write(f"• **{name}**")
        with col_rm:
            if st.button("Remove", key=f"welcome_rm_{lid}"):
                st.session_state["league_ids"].remove(lid)
                st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("Continue to setup →", type="primary", use_container_width=False):
        go("setup")


# ── Private helpers ───────────────────────────────────────────────────────────

def _add_by_league_id() -> None:
    col_in, col_btn = st.columns([3, 1])
    with col_in:
        league_str = st.text_input(
            "League ID",
            placeholder="e.g. 1234567",
            key="welcome_league_input",
            help="Found in the URL of your mini-league on fantasy.premierleague.com",
        )
    with col_btn:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Add league", use_container_width=True):
            if league_str.strip():
                try:
                    lid = int(league_str.strip())
                    if lid not in st.session_state.get("league_ids", []):
                        st.session_state.setdefault("league_ids", []).append(lid)
                        st.rerun()
                    else:
                        st.warning("This league is already added.")
                except ValueError:
                    st.error("League ID must be a whole number.")


def _add_by_manager_id() -> None:
    st.info(MANAGER_ID_HELP)
    manager_str = st.text_input("Your FPL Manager ID", placeholder="e.g. 1234567")

    if not manager_str.strip():
        return

    try:
        manager_id = int(manager_str.strip())
    except ValueError:
        st.error("Manager ID must be a whole number.")
        return

    with st.spinner("Fetching your leagues…"):
        try:
            my_leagues = fetch_manager_leagues(manager_id)
        except (ValueError, ConnectionError) as exc:
            st.error(str(exc))
            return

    if not my_leagues:
        st.warning("No private mini-leagues found for that Manager ID.")
        return

    st.write(f"Found **{len(my_leagues)}** private mini-league(s):")
    lid_map       = {lg["name"]: lg["id"] for lg in my_leagues}
    already_added = set(st.session_state.get("league_ids", []))
    available     = [lg["name"] for lg in my_leagues if lg["id"] not in already_added]

    if not available:
        st.success("All your leagues are already added.")
        return

    to_add = st.multiselect("Select leagues to add", options=available, default=available)
    if st.button("Add selected leagues", type="primary"):
        for name in to_add:
            lid = lid_map[name]
            if lid not in st.session_state.get("league_ids", []):
                st.session_state.setdefault("league_ids", []).append(lid)
        st.rerun()
