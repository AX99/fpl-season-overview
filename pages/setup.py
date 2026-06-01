"""
Page 2 — League setup.

Responsibilities:
  - Show loaded leagues (tabs for multiple).
  - Member multiselect per league.
  - "Generate chart" triggers build_ranked_df; result stored in session state.
  - Navigate back to Welcome or forward to Visualisation.
"""

import streamlit as st

from data import build_ranked_df
from fpl_api import fetch_league_data
from nav import go, render_breadcrumb
from url_state import read_url, write_url


def render_setup() -> None:
    render_breadcrumb()

    active_ids: list[int] = st.session_state.get("league_ids", [])
    if not active_ids:
        st.warning("No leagues loaded.")
        if st.button("← Add a league"):
            go("welcome")
        return

    url_state = read_url()
    write_url(active_ids, url_state["members_by_league"])

    st.subheader("Configure your leagues")
    st.caption("Select which managers to include, then generate the chart data.")

    # ── Add/remove leagues expander ──────────────────────────────────────────
    with st.expander(
        f"Manage leagues ({len(active_ids)} loaded)",
        expanded=len(active_ids) == 0,
    ):
        st.caption("Remove a league to close its tab. Re-adding is instant (data cached).")
        for lid in list(active_ids):
            c_name, c_rm = st.columns([4, 1])
            with c_name:
                try:
                    name = fetch_league_data(lid)["name"]
                except Exception:
                    name = f"League {lid}"
                st.write(f"**{name}** (ID: `{lid}`)")
            with c_rm:
                if st.button("Remove", key=f"setup_rm_{lid}"):
                    st.session_state["league_ids"].remove(lid)
                    # Clear chart config for removed league
                    st.session_state.pop(f"chart_config_{lid}", None)
                    st.rerun()
        st.divider()
        if st.button("← Add another league", use_container_width=False):
            go("welcome")

    st.divider()

    # ── Per-league configuration ─────────────────────────────────────────────
    if len(active_ids) == 1:
        _render_league_config(active_ids[0], url_state["members_by_league"].get(active_ids[0], []))
    else:
        tab_labels = []
        for lid in active_ids:
            try:
                tab_labels.append(fetch_league_data(lid)["name"])
            except Exception:
                tab_labels.append(f"League {lid}")
        tabs = st.tabs(tab_labels)
        for tab, lid in zip(tabs, active_ids):
            with tab:
                _render_league_config(lid, url_state["members_by_league"].get(lid, []))

    # ── Bottom navigation ────────────────────────────────────────────────────
    st.divider()
    any_chart_ready = any(
        st.session_state.get(f"chart_config_{lid}") for lid in active_ids
    )

    col_back, col_fwd = st.columns([1, 1])
    with col_back:
        if st.button("← Change league", use_container_width=True):
            go("welcome")
    with col_fwd:
        if any_chart_ready:
            if st.button(
                "View visualisation →",
                type="primary",
                use_container_width=True,
            ):
                go("chart")
        else:
            st.caption("Generate a chart above to continue.")


# ── Private helpers ───────────────────────────────────────────────────────────

def _render_league_config(league_id: int, url_member_ids: list[int]) -> None:
    """Member selection and chart generation for one league."""
    with st.spinner("Loading league…"):
        try:
            league = fetch_league_data(league_id)
        except (ValueError, ConnectionError) as exc:
            st.error(str(exc))
            return

    members: list[dict] = league["members"]
    league_name: str    = league["name"]

    if not members:
        st.warning("This league has no members.")
        return

    st.success(f"**{league_name}** — {len(members)} managers")

    member_map    = {m["entry_name"]: m for m in members}
    all_names     = list(member_map.keys())
    default_names = (
        [m["entry_name"] for m in members if m["entry"] in url_member_ids]
        or all_names
    )

    selected_names: list[str] = st.multiselect(
        "Select managers to include",
        options=all_names,
        default=default_names,
        key=f"multiselect_{league_id}",
        help="Uncheck managers to exclude from the chart and rank calculation.",
    )

    if not selected_names:
        st.warning("Select at least one manager.")
        return

    selected_members = [member_map[n] for n in selected_names]
    selected_ids     = [m["entry"] for m in selected_members]
    session_key      = f"chart_config_{league_id}"

    # Show ready indicator if config already exists for this selection
    existing = st.session_state.get(session_key, {})
    if existing and existing.get("selected_ids") == selected_ids:
        st.success("✓ Chart data ready — click 'View visualisation' below.")

    if st.button("Generate chart", type="primary", key=f"btn_{league_id}"):
        df = build_ranked_df(selected_members)
        if df.empty:
            st.error("No gameweek data found. The season may not have started yet.")
            return
        st.session_state[session_key] = {
            "league_name":      league_name,
            "selected_ids":     selected_ids,
            "selected_members": selected_members,
            "df":               df,
        }
        st.rerun()
