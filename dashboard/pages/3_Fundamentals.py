import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import sql
from utils.data import load, with_tickers
from utils.ui import ACCENT, DOWN, MUTED, UP, pick_ticker, require, setup_page, show, table

setup_page("Fundamentals", "Earnings, analyst recommendations and financial metrics")

companies = load(sql.COMPANIES)
require(companies, "No companies found.")
ticker = pick_ticker(companies)

earn_tab, rec_tab, series_tab, metric_tab = st.tabs(
    ["Earnings", "Recommendations", "Trends", "All metrics"])

# st.stop() would also blank the later tabs, so each tab uses if/else.
with earn_tab:
    earnings = load(sql.EARNINGS, (ticker,))
    if earnings.empty:
        st.info("No earnings data.")
    else:
        fig = go.Figure()
        fig.add_bar(x=earnings["period"], y=earnings["estimate"], name="Estimate",
                    marker_color=MUTED)
        fig.add_bar(x=earnings["period"], y=earnings["actual"], name="Actual",
                    marker_color=ACCENT)
        show(fig)
        table(earnings.sort_values("period", ascending=False))

with rec_tab:
    recs = load(sql.RECOMMENDATIONS, (ticker,))
    if recs.empty:
        st.info("No recommendation data.")
    else:
        last = recs.iloc[-1]
        c1, c2 = st.columns(2)
        c1.metric("Analyst ratings (latest)", f"{last['total_recommendations']:,.0f}")
        c2.metric("Bullish share (as stored)", f"{last['bullish_percentage']:,.2f}")
        cols = ["strong_buy", "buy", "hold", "sell", "strong_sell"]
        show(px.bar(recs, x="period", y=cols,
                    color_discrete_sequence=["#1B7F73", UP, MUTED, DOWN, "#B23B39"],
                    labels={"value": "Analysts", "period": ""}))

with series_tab:
    names = load(sql.SERIES_NAMES, (ticker,))
    if names.empty:
        st.info("No historical metric series.")
    else:
        c1, c2 = st.columns(2)
        period_type = c1.selectbox("Period type", names["period_type"].unique())
        metric = c2.selectbox(
            "Metric", names.loc[names["period_type"] == period_type, "metric_name"])
        series = load(sql.SERIES, (ticker, period_type, metric))
        show(px.line(series, x="period", y="metric_value", markers=True,
                     color_discrete_sequence=[ACCENT],
                     labels={"metric_value": metric, "period": ""}))

with metric_tab:
    metrics = load(with_tickers(sql.LATEST_METRICS, [ticker]), (ticker,))
    if metrics.empty:
        st.info("No metrics.")
    else:
        search = st.text_input("Search metric name")
        if search:
            metrics = metrics[metrics["metric_name"].str.contains(
                search, case=False, regex=False, na=False)]
        table(metrics[["metric_name", "metric_value"]], height=500)
