"""
Plotly bump chart builder.
Pure function — no Streamlit calls. Takes a DataFrame and returns a Figure.
"""

import pandas as pd
import plotly.graph_objects as go

from config import FRAME_MS, INTERP_STEPS, PALETTE


def build_bump_chart(
    df: pd.DataFrame,
    title: str,
    highlighted: list[str] | None = None,
    dark_mode:   bool = True,
) -> go.Figure:
    """
    Animated spline bump chart showing week-by-week league positions.

    highlighted:
      Empty / None — all lines at full weight (no highlighting).
      One or more  — named managers at full weight, others at 15% opacity.
                     Supports any number simultaneously.

    Animation uses INTERP_STEPS sub-frames between each GW so dots travel
    smoothly to the next position rather than popping. The Plotly slider
    exposes only one step per GW (the final sub-frame); intermediate frames
    are only visible during Play.
    """
    managers  = df["entry_name"].unique().tolist()
    gameweeks = sorted(df["event"].unique())
    cmap      = {m: PALETTE[i % len(PALETTE)] for i, m in enumerate(managers)}
    n         = len(managers)
    hl        = set(highlighted) if highlighted else set()

    x_range    = [gameweeks[0] - 0.3, gameweeks[-1] + 0.3]
    y_range    = [n + 0.5, 0.5]
    grid_color = "rgba(255,255,255,0.06)" if dark_mode else "rgba(0,0,0,0.07)"

    rank_at    = {(r["entry_name"], r["event"]): float(r["rank"])  for _, r in df.iterrows()}
    weekly_pts = {(r["entry_name"], r["event"]): int(r["points"])  for _, r in df.iterrows()}

    def _op(m: str) -> float:
        return 1.0 if (not hl or m in hl) else 0.15

    def _lw(m: str) -> float:
        return (4.0 if m in hl else 1.5) if hl else 3.0

    def make_trace(
        manager: str,
        x_vals:  list,
        y_vals:  list,
        pts_vals: list | None = None,
    ) -> go.Scatter:
        n_pts = len(x_vals)
        cd    = pts_vals if (pts_vals and len(pts_vals) == n_pts) else [None] * n_pts
        return go.Scatter(
            x=x_vals, y=y_vals,
            mode="lines",
            name=manager,
            opacity=_op(manager),
            customdata=cd,
            line=dict(
                color=cmap[manager],
                width=_lw(manager),
                shape="spline",
                smoothing=1.3,
            ),
            hovertemplate=(
                f"<b>{manager}</b><br>"
                "GW %{x:.0f}<br>Position %{y}<br>GW score: %{customdata}"
                "<extra></extra>"
            ),
        )

    def traces_completed(gws_to_include: list) -> list:
        result = []
        for m in managers:
            sub = (
                df[(df["entry_name"] == m) & (df["event"].isin(gws_to_include))]
                .sort_values("event")
            )
            pts = [weekly_pts.get((m, g), 0) for g in sub["event"]]
            result.append(make_trace(m, sub["event"].tolist(), sub["rank"].tolist(), pts))
        return result

    def traces_with_interp(
        completed_gws: list,
        prev_gw: int,
        curr_gw: int,
        t: float,
    ) -> list:
        """Completed trail + one interpolated moving point for smooth animation."""
        result = []
        x_interp = prev_gw + t * (curr_gw - prev_gw)
        for m in managers:
            sub = (
                df[(df["entry_name"] == m) & (df["event"].isin(completed_gws))]
                .sort_values("event")
            )
            x, y = sub["event"].tolist(), sub["rank"].tolist()
            pts  = [weekly_pts.get((m, g), 0) for g in sub["event"]]
            r_p  = rank_at.get((m, prev_gw), y[-1] if y else 1.0)
            r_c  = rank_at.get((m, curr_gw), r_p)
            result.append(
                make_trace(m, x + [x_interp], y + [r_p + t * (r_c - r_p)], pts + [None])
            )
        return result

    fixed_layout = go.Layout(
        xaxis=dict(range=x_range, autorange=False),
        yaxis=dict(range=y_range, autorange=False),
    )

    frames: list[go.Frame] = [
        go.Frame(
            data=traces_completed([gameweeks[0]]),
            name=f"gw_{gameweeks[0]}",
            layout=fixed_layout,
        )
    ]
    for i in range(1, len(gameweeks)):
        prev_gw = gameweeks[i - 1]
        curr_gw = gameweeks[i]
        for step in range(1, INTERP_STEPS + 1):
            t      = step / INTERP_STEPS
            is_fin = step == INTERP_STEPS
            fname  = f"gw_{curr_gw}" if is_fin else f"gw_{curr_gw}_t{step}"
            fdata  = (
                traces_completed(gameweeks[: i + 1])
                if is_fin
                else traces_with_interp(gameweeks[:i], prev_gw, curr_gw, t)
            )
            frames.append(go.Frame(data=fdata, name=fname, layout=fixed_layout))

    slider_steps = [
        dict(
            label=str(gw),
            method="animate",
            args=[
                [f"gw_{gw}"],
                dict(
                    frame=dict(duration=300, redraw=True),
                    mode="immediate",
                    transition=dict(duration=200),
                ),
            ],
        )
        for gw in gameweeks
    ]

    fig = go.Figure(data=traces_completed([gameweeks[0]]), frames=frames)

    fig.update_layout(
        title=dict(text=title, font=dict(size=17), x=0),
        hovermode="closest",
        xaxis=dict(
            title="Gameweek",
            range=x_range, autorange=False,
            tickmode="linear", dtick=1,
            showgrid=True, gridcolor=grid_color,
            zeroline=False, fixedrange=True,
        ),
        yaxis=dict(
            title="League position",
            range=y_range, autorange=False,
            tickmode="linear", dtick=1,
            showgrid=True, gridcolor=grid_color,
            zeroline=False, fixedrange=True,
        ),
        legend=dict(
            x=1.01, y=1.0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11),
            itemclick="toggleothers",
            itemdoubleclick="toggle",
        ),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        height=max(520, n * 38 + 220),
        margin=dict(l=60, r=200, t=90, b=140),
        updatemenus=[
            dict(
                type="buttons", showactive=True, active=-1,
                y=1.13, x=0, xanchor="left",
                buttons=[
                    dict(
                        label="▶  Play",
                        method="animate",
                        args=[
                            None,
                            dict(
                                frame=dict(duration=FRAME_MS, redraw=True),
                                fromcurrent=True,
                                transition=dict(duration=0),
                            ),
                        ],
                    ),
                    dict(
                        label="⏸  Pause",
                        method="animate",
                        args=[
                            [None],
                            dict(
                                frame=dict(duration=0, redraw=False),
                                mode="immediate",
                                transition=dict(duration=0),
                            ),
                        ],
                    ),
                ],
            )
        ],
        sliders=[
            dict(
                active=0,
                currentvalue=dict(prefix="GW: ", font=dict(size=13)),
                pad=dict(t=60, b=10),
                len=1.0,
                x=0,
                steps=slider_steps,
            )
        ],
    )
    return fig
