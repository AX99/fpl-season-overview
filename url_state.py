"""
URL query-parameter helpers.
Encodes/decodes active league IDs and per-league member selections so
views can be bookmarked and shared.

URL schema:
  ?leagues=111,222          comma-separated league IDs
  &members_111=11,22,33     selected entry IDs per league
"""

import streamlit as st


def read_url() -> dict:
    """Return {"league_ids": list[int], "members_by_league": dict[int, list[int]]}."""
    p = st.query_params
    raw = p.get("leagues", "")
    try:
        league_ids = [int(x) for x in raw.split(",") if x] if raw else []
    except ValueError:
        league_ids = []

    members_by_league: dict[int, list[int]] = {}
    for lid in league_ids:
        raw_m = p.get(f"members_{lid}", "")
        try:
            members_by_league[lid] = [int(x) for x in raw_m.split(",") if x] if raw_m else []
        except ValueError:
            members_by_league[lid] = []

    return {"league_ids": league_ids, "members_by_league": members_by_league}


def write_url(league_ids: list[int], members_by_league: dict[int, list[int]]) -> None:
    """Write current state to URL query params (batched to avoid extra reruns)."""
    updates: dict[str, str] = {}
    if league_ids:
        updates["leagues"] = ",".join(str(i) for i in league_ids)
    for lid, mids in members_by_league.items():
        if mids:
            updates[f"members_{lid}"] = ",".join(str(i) for i in mids)
    if updates:
        st.query_params.update(updates)
