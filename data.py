"""
Data processing: builds the ranked DataFrame and computes headline stats.
"""

import time

import pandas as pd
import streamlit as st

from config import REQUEST_DELAY
from fpl_api import fetch_manager_history


def build_ranked_df(selected_members: list[dict]) -> pd.DataFrame:
    """
    For each selected manager:
      - Fetch their GW history (cached).
      - Store both cumulative total_points and weekly points per GW.
      - 0-fill any missing GWs (handles mid-season joiners).
    Then compute per-GW league rank from total_points (highest = rank 1).

    Returns a DataFrame with columns:
      event, entry_name, player_name, manager_id, total_points, points, rank
    """
    histories: dict[str, dict] = {}
    bar = st.progress(0, text="Fetching manager histories…")

    for i, m in enumerate(selected_members):
        history = fetch_manager_history(m["entry"])
        histories[m["entry_name"]] = {
            "member":    m,
            "gw_total":  {h["event"]: h["total_points"] for h in history},
            "gw_weekly": {h["event"]: h["points"]       for h in history},
        }
        bar.progress(
            (i + 1) / len(selected_members),
            text=f"Loaded {m['entry_name']} ({i + 1}/{len(selected_members)})",
        )
        time.sleep(REQUEST_DELAY)

    bar.empty()

    # Union of all GWs seen — mid-season joiners get 0 for missing weeks
    all_gws = sorted({gw for d in histories.values() for gw in d["gw_total"]})
    if not all_gws:
        return pd.DataFrame()

    rows = []
    for name, d in histories.items():
        for gw in all_gws:
            rows.append({
                "event":        gw,
                "entry_name":   name,
                "player_name":  d["member"]["player_name"],
                "manager_id":   d["member"]["entry"],
                "total_points": d["gw_total"].get(gw, 0),
                "points":       d["gw_weekly"].get(gw, 0),
            })

    df = pd.DataFrame(rows)
    df["rank"] = (
        df.groupby("event")["total_points"]
        .rank(ascending=False, method="min")
        .astype(int)
    )
    return df


def compute_stats(df: pd.DataFrame, up_to_gw: int | None = None) -> dict:
    """
    Compute headline stats at a given GW (defaults to latest in df).

    Returns:
      leader, leader_pts, gw_winner, gw_winner_pts, climber, climb_val,
      latest_gw, prev_gw
    """
    all_gws   = sorted(df["event"].unique())
    latest_gw = int(up_to_gw) if up_to_gw is not None else int(df["event"].max())
    latest_gw = max(all_gws[0], min(latest_gw, all_gws[-1]))

    snapshot      = df[df["event"] == latest_gw].copy()
    leader_row    = snapshot.loc[snapshot["rank"].idxmin()]
    gw_winner_row = snapshot.loc[snapshot["points"].idxmax()]

    gws_so_far = [g for g in all_gws if g <= latest_gw]
    if len(gws_so_far) >= 2:
        prev_gw = gws_so_far[-2]
        prev    = (
            df[df["event"] == prev_gw][["entry_name", "rank"]]
            .rename(columns={"rank": "prev_rank"})
        )
        merged = snapshot[["entry_name", "rank"]].merge(prev, on="entry_name", how="left")
        merged["climb"] = (merged["prev_rank"] - merged["rank"]).fillna(0).astype(int)
        climber_row  = merged.loc[merged["climb"].idxmax()]
        climber_name = str(climber_row["entry_name"])
        climb_val    = max(0, int(climber_row["climb"]))
        prev_gw_lbl  = prev_gw
    else:
        climber_name = str(leader_row["entry_name"])
        climb_val    = 0
        prev_gw_lbl  = latest_gw

    return {
        "leader":        str(leader_row["entry_name"]),
        "leader_pts":    int(leader_row["total_points"]),
        "gw_winner":     str(gw_winner_row["entry_name"]),
        "gw_winner_pts": int(gw_winner_row["points"]),
        "climber":       climber_name,
        "climb_val":     climb_val,
        "latest_gw":     latest_gw,
        "prev_gw":       prev_gw_lbl,
    }
