"""Shared layout, styling and chart helpers."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

UP, DOWN, ACCENT, MUTED = "#26A69A", "#EF5350", "#F5A623", "#8B98A9"

CSS = """
<style>
.block-container {padding-top: 3.5rem; max-width: 1400px;}
h1, h2, h3 {letter-spacing: -0.01em;}
[data-testid="stMetric"] {background:#121821; border:1px solid #1F2937;
    border-radius:6px; padding:12px 16px;}
[data-testid="stMetricValue"] {font-family: ui-monospace, Menlo, Consolas, monospace;}
.news {border-bottom:1px solid #1F2937; padding:12px 0;}
.news .meta {font-size:0.78rem; color:#8B98A9; font-family:ui-monospace, Consolas, monospace;}
.news .tag {border:1px solid currentColor; border-radius:3px; padding:0 6px; margin-right:8px;}
.news .company {color:#F5A623;} .news .general {color:#5DADE2;}
.news .title, .news a.title {display:block; font-size:1.05rem; font-weight:600;
    color:#E6EDF3; text-decoration:none; margin:4px 0;}
.news a.title:hover {color:#F5A623;}
.news .summary {color:#AAB4C0; font-size:0.9rem; line-height:1.45;}
</style>
"""


def setup_page(title: str, caption: str) -> None:
    st.set_page_config(page_title=f"{title} | Market Terminal", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.title(title)
    st.caption(caption)
    if st.sidebar.button("Refresh data"):
        st.cache_data.clear()


def require(df: pd.DataFrame, message: str = "No data available.") -> None:
    if df.empty:
        st.info(message)
        st.stop()


def fmt(value, pattern: str = "{:,.2f}") -> str:
    return "N/A" if pd.isna(value) else pattern.format(value)


def show(fig: go.Figure, height: int = 380) -> None:
    fig.update_layout(
        template="plotly_dark", height=height, paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=30, b=10),
        legend=dict(orientation="h", y=1.12, title_text=""),
    )
    st.plotly_chart(fig, width="stretch", theme=None)


def table(df: pd.DataFrame, **kwargs) -> None:
    st.dataframe(df, width="stretch", hide_index=True, **kwargs)


def pick_ticker(companies: pd.DataFrame) -> str:
    names = dict(zip(companies["ticker"], companies["company_name"]))
    return st.sidebar.selectbox(
        "Company", list(names), format_func=lambda t: f"{t} · {names[t]}", key="ticker_select"
    )
