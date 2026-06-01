"""
Page 3 — Visualisation.

Responsibilities:
  - Read chart configs (including pre-built DataFrames) from session state.
  - Render stat cards, highlight selector, and Plotly bump chart per league.
  - Navigate back to Setup.
"""

import streamlit as st

from chart import build_bump_chart
from data import compute_stats
from nav import go, render_breadcrumb
from theme import is_dark


def render_visualisation() -> None:
    render_breadcrumb()

    active_ids: list[int] = st.session_state.get("league_ids", [])
    ready_ids  = [lid for lid in active_ids if st.session_state.get(f"chart_config_{lid}")]

    if not ready_ids:
        st.warning("No chart data found. Please generate charts on the setup page first.")
        if st.button("← Back to setup"):
            go("setup")
        return

    if st.button("← Back to setup"):
        go("setup")

    st.divider()

    if len(ready_ids) == 1:
        _chart_page(ready_ids[0])
    else:
        tab_labels = [
            st.session_state[f"chart_config_{lid}"]["league_name"]
            for lid in ready_ids
        ]
        tabs = st.tabs(tab_labels)
        for tab, lid in zip(tabs, ready_ids):
            with tab:
                _chart_page(lid)


# ── Private helpers ───────────────────────────────────────────────────────────

def _chart_page(league_id: int) -> None:
    """Render the full chart experience for one league."""
    cfg = st.session_state.get(f"chart_config_{league_id}", {})
    df  = cfg.get("df")
    if df is None or df.empty:
        st.error("Chart data missing. Please regenerate on the setup page.")
        return
    _chart_fragment(df, cfg, league_id)


@st.fragment
def _chart_fragment(df, cfg: dict, league_id: int) -> None:
    """
    Isolated chart section.

    @st.fragment ensures that interactions here (stat slider drag, highlight
    change) only rerun this block — not the full page. This avoids re-rendering
    the navigation, headers, and other leagues' charts on every interaction.
    """
    managers = df["entry_name"].unique().tolist()
    min_gw   = int(df["event"].min())
    max_gw   = int(df["event"].max())

    # ── Stats slider ─────────────────────────────────────────────────────────
    stat_gw = st.slider(
        "View stats at gameweek",
        min_value=min_gw,
        max_value=max_gw,
        value=max_gw,
        key=f"stat_gw_{league_id}",
        help="Drag to see headline stats at any gameweek. Chart slider is independent.",
    )
    _render_stat_cards(compute_stats(df, up_to_gw=stat_gw))
    st.divider()

    # ── Highlight multiselect ─────────────────────────────────────────────────
    highlighted: list[str] = st.multiselect(
        "Highlight managers",
        options=managers,
        default=[],
        placeholder="None selected — all managers shown equally",
        key=f"highlight_{league_id}",
        help=(
            "Select one or more managers to bring to the foreground. "
            "All others will be dimmed. Leave empty for no highlighting."
        ),
    )

    # ── Chart ─────────────────────────────────────────────────────────────────
    fig = build_bump_chart(
        df,
        cfg["league_name"],
        highlighted=highlighted,
        dark_mode=is_dark(),
    )
    st.info(
        "Click **▶ Play** to animate, or drag the chart's GW slider. "
        "Hover a line to see that manager's position and GW score."
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    # ── Share link ────────────────────────────────────────────────────────────
    ids_str = ",".join(str(i) for i in cfg["selected_ids"])
    with st.expander("🔗 Share this view"):
        st.code(f"?leagues={league_id}&members_{league_id}={ids_str}", language=None)
        st.caption("Append to your app URL to share this league and manager selection.")


def _render_stat_cards(stats: dict) -> None:
    gw, prev = stats["latest_gw"], stats["prev_gw"]
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric(
            "League leader",
            stats["leader"],
            delta=f"{stats['leader_pts']:,} pts total",
        )
    with c2:
        st.metric(
            f"GW{gw} top scorer",
            stats["gw_winner"],
            delta=f"{stats['gw_winner_pts']} pts this week",
            help=f"Manager who scored the most points in GW{gw}.",
        )
    with c3:
        climb = stats["climb_val"]
        st.metric(
            f"Biggest rise — GW{gw}",
            stats["climber"],
            delta=(
                f"+{climb} place{'s' if climb != 1 else ''}"
                if climb > 0 else "No change"
            ),
            help=f"Most positions gained in GW{gw} compared to GW{prev}.",
        )
