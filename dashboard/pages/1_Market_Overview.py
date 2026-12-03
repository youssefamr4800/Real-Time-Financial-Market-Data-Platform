import plotly.express as px
import streamlit as st

from utils import sql
from utils.data import load, with_tickers
from utils.ui import DOWN, UP, fmt, require, setup_page, show, table

setup_page("Market Overview", "Latest available quote per company")

quotes = load(sql.LATEST_QUOTES)
require(quotes, "No stock quotes found.")

valid = quotes.dropna(subset=["change_percent"])
c1, c2, c3, c4 = st.columns(4)
c1.metric("Tracked stocks", len(quotes))
c2.metric("Advancers / Decliners",
          f"{(valid['change_percent'] > 0).sum()} / {(valid['change_percent'] < 0).sum()}")
c3.metric("Average change", fmt(valid["change_percent"].mean(), "{:+.2f}%"))
if not valid.empty:
    best = valid.loc[valid["change_percent"].idxmax()]
    c4.metric("Top mover", best["ticker"], f"{best['change_percent']:+.2f}%")
st.caption(f"Quotes range from {quotes['quote_timestamp'].min():%d %b %Y %H:%M} "
           f"to {quotes['quote_timestamp'].max():%d %b %Y %H:%M} UTC")

st.subheader("Daily change")
ordered = valid.sort_values("change_percent", ascending=False)
if len(ordered) > 30:
    ordered = ordered.iloc[list(range(15)) + list(range(len(ordered) - 15, len(ordered)))]
    st.caption("Showing the 15 highest and 15 lowest.")
fig = px.bar(ordered, x="ticker", y="change_percent", hover_data=["company_name"],
             labels={"change_percent": "Change %", "ticker": ""})
fig.update_traces(marker_color=[UP if v >= 0 else DOWN for v in ordered["change_percent"]])
show(fig)

st.subheader("Relative performance")
tickers = st.multiselect("Compare", quotes["ticker"].tolist(),
                         default=quotes["ticker"].head(5).tolist(), max_selections=10)
days = st.select_slider("Window (days)", [7, 30, 90, 180, 365], value=30)
if tickers:
    prices = load(with_tickers(sql.DAILY_PRICES, tickers), (*tickers, days))
    if prices.empty:
        st.info("No price history in this window.")
    else:
        base = prices.groupby("ticker")["current_price"].transform("first")
        prices = prices.assign(indexed=(prices["current_price"] / base - 1) * 100)
        show(px.line(prices, x="day", y="indexed", color="ticker", markers=True,
                     labels={"indexed": "Return since window start %", "day": ""}))

st.subheader("Quote board")
table(quotes[["ticker", "company_name", "industry", "current_price", "change",
              "change_percent", "open_price", "high_price", "low_price", "previous_close"]])
