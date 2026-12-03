import plotly.express as px
import streamlit as st

from utils import sql
from utils.data import load, with_tickers
from utils.ui import ACCENT, pick_ticker, require, setup_page, show, table

setup_page("Market Intelligence", "Peer comparison and industry coverage")

companies = load(sql.COMPANIES)
require(companies, "No companies found.")
ticker = pick_ticker(companies)

st.subheader(f"Peers of {ticker}")
peers = load(sql.PEERS, (ticker,))
if peers.empty:
    st.info("No peers recorded for this company.")
else:
    table(peers)

st.subheader("Compare companies")
known = companies["ticker"].tolist()
default = [ticker] + [p for p in peers["peer_ticker"] if p in known][:4]
selected = st.multiselect("Companies", known, default=default, max_selections=8,
                          key=f"compare_{ticker}")
if selected:
    quotes = load(sql.LATEST_QUOTES)
    table(quotes[quotes["ticker"].isin(selected)][
        ["ticker", "company_name", "current_price", "change_percent"]])

    metrics = load(with_tickers(sql.LATEST_METRICS, selected), tuple(selected))
    metrics = metrics.dropna(subset=["metric_value_numeric"])
    if metrics.empty:
        st.info("No numeric metrics for the selected companies.")
    else:
        metric = st.selectbox("Metric", sorted(metrics["metric_name"].unique()))
        data = metrics[metrics["metric_name"] == metric].sort_values(
            "metric_value_numeric", ascending=False)
        show(px.bar(data, x="ticker", y="metric_value_numeric",
                    color_discrete_sequence=[ACCENT],
                    labels={"metric_value_numeric": metric, "ticker": ""}))

st.subheader("Companies by industry")
counts = companies["industry"].fillna("Unknown").value_counts().reset_index()
show(px.bar(counts, x="count", y="industry", orientation="h",
            color_discrete_sequence=[ACCENT], labels={"count": "Companies", "industry": ""}),
     max(300, 26 * len(counts)))
