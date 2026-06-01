"""
FPL API calls.
All functions are cached with @st.cache_data so repeated calls within the
same session (e.g. navigating back to Setup) hit the cache, not the network.
"""

import time

import requests
import streamlit as st

from config import FPL_BASE, REQUEST_DELAY


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_manager_leagues(manager_id: int) -> list[dict]:
    """
    Fetch private mini-leagues for a manager via their public entry endpoint.
    Returns a list of {"id": int, "name": str} dicts for classic leagues only.
    """
    try:
        r = requests.get(f"{FPL_BASE}/entry/{manager_id}/", timeout=10)
    except requests.RequestException as exc:
        raise ConnectionError("Cannot reach the FPL API.") from exc
    if r.status_code == 404:
        raise ValueError(f"No FPL manager found with ID {manager_id}.")
    if not r.ok:
        raise ValueError(f"FPL API error (HTTP {r.status_code}).")
    leagues = r.json().get("leagues", {}).get("classic", [])
    # league_type "x" = private/custom mini-league
    return [
        {"id": lg["id"], "name": lg["name"]}
        for lg in leagues
        if lg.get("league_type") == "x"
    ]


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_league_data(league_id: int) -> dict:
    """
    Fetch league name and all members across all standings pages.
    Returns {"name": str, "members": list[dict]}.
    """
    members: list[dict] = []
    league_name = f"League {league_id}"
    page = 1

    while True:
        url = f"{FPL_BASE}/leagues-classic/{league_id}/standings/?page_standings={page}"
        try:
            r = requests.get(url, timeout=10)
        except requests.RequestException as exc:
            raise ConnectionError("Cannot reach the FPL API.") from exc
        if r.status_code == 404:
            raise ValueError(f"No league found for ID {league_id}.")
        if not r.ok:
            raise ValueError(f"FPL API error (HTTP {r.status_code}).")
        data = r.json()
        if page == 1:
            league_name = data.get("league", {}).get("name", league_name)
        standings = data.get("standings", {})
        members.extend(standings.get("results", []))
        if not standings.get("has_next", False):
            break
        page += 1
        time.sleep(REQUEST_DELAY)

    return {"name": league_name, "members": members}


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_manager_history(manager_id: int) -> list[dict]:
    """
    Fetch GW-by-GW history for one manager.
    Returns the 'current' list from the entry history endpoint.
    Returns [] on any failure so one bad entry doesn't break the whole chart.
    """
    try:
        r = requests.get(f"{FPL_BASE}/entry/{manager_id}/history/", timeout=10)
        r.raise_for_status()
        return r.json().get("current", [])
    except requests.RequestException:
        return []
