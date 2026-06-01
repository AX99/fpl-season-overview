"""
Theme management, logo fetching, and the persistent page header.
"""

import base64

import requests
import streamlit as st

from config import PL_LOGO_DARK, PL_LOGO_LIGHT


def is_dark() -> bool:
    return st.session_state.get("dark_mode", True)


def inject_theme() -> None:
    """
    Dark mode is handled by .streamlit/config.toml.
    Light mode injects CSS overrides on top of those defaults.
    """
    if is_dark():
        return
    st.markdown(
        """
        <style>
        [data-testid="stAppViewContainer"],
        [data-testid="stHeader"],
        .stApp { background-color: #faf5ff !important; }
        [data-testid="stSidebar"] { background-color: #f0e6f6 !important; }
        .stMarkdown p, .stMarkdown span, .stMarkdown li,
        [data-testid="stMetricValue"],
        [data-testid="stMetricLabel"] { color: #1a0026 !important; }
        h1, h2, h3, h4, [data-testid="stText"] { color: #1a0026 !important; }
        .stButton > button { color: #1a0026 !important; }
        hr { border-color: rgba(55,0,60,0.12) !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_pl_logo_b64(url: str) -> str | None:
    """
    Fetch the PL lion SVG server-side to bypass CDN hotlink protection.
    Cached for 24 hours — one network request per logo variant per restart.
    Returns a base64 data-URI string, or None on failure.
    """
    try:
        r = requests.get(url, timeout=5, headers={"User-Agent": "Mozilla/5.0"})
        if r.ok:
            ct  = r.headers.get("content-type", "")
            ext = "svg+xml" if "svg" in ct else "png"
            return f"data:image/{ext};base64,{base64.b64encode(r.content).decode()}"
    except Exception:
        pass
    return None


def render_header() -> None:
    """
    Persistent app header: PL lion badge, app title, day/night toggle.
    Rendered on every page.
    """
    dark     = is_dark()
    logo_src = fetch_pl_logo_b64(PL_LOGO_DARK if dark else PL_LOGO_LIGHT) or ""
    img_tag  = (
        f'<img src="{logo_src}" style="height:44px;width:auto;" alt="Premier League" />'
        if logo_src else ""
    )
    txt_col = "#ffffff" if dark else "#1a0026"
    divider = "rgba(255,255,255,0.1)" if dark else "rgba(55,0,60,0.12)"

    st.markdown(
        f"""
        <div style="display:flex;align-items:center;justify-content:space-between;
                    padding:4px 0 20px;border-bottom:0.5px solid {divider};
                    margin-bottom:24px;">
            <div style="display:flex;align-items:center;gap:14px;">
                {img_tag}
                <div>
                    <div style="font-size:22px;font-weight:500;line-height:1.2;
                                color:{txt_col};">FPL Bump Chart</div>
                    <div style="font-size:12px;opacity:0.45;margin-top:2px;
                                color:{txt_col};">Mini-league rankings visualiser</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _, col_btn = st.columns([8, 1])
    with col_btn:
        lbl = "☀ Day" if dark else "☽ Night"
        if st.button(lbl, use_container_width=True):
            st.session_state["dark_mode"] = not dark
            st.rerun()
