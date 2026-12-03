import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import sql
from utils.data import load, with_tickers
from utils.ui import ACCENT, DOWN, UP, fmt, pick_ticker, require, setup_page, show

setup_page("Stock Analysis", "Price history and streamed trading activity")

companies = load(sql.COMPANIES)
require(companies, "No companies found.")
ticker = pick_ticker(companies)
days = st.sidebar.select_slider("History (days)", [7, 30, 90, 180, 365], value=30)

info = companies[companies["ticker"] == ticker].iloc[0]
st.subheader(f"{info['company_name']} ({ticker})")
st.caption(f"{info['industry']} · {info['exchange']} · {info['country']} · {info['currency']}")

quotes = load(sql.LATEST_QUOTES)
latest = quotes[quotes["ticker"] == ticker]
if not latest.empty:
    q = latest.iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Price", fmt(q["current_price"]), fmt(q["change_percent"], "{:+.2f}%"))
    c2.metric("Day high", fmt(q["high_price"]))
    c3.metric("Day low", fmt(q["low_price"]))
    c4.metric("Previous close", fmt(q["previous_close"]))

prices = load(with_tickers(sql.DAILY_PRICES, [ticker]), (ticker, days))
if prices.empty:
    st.info("No quote history in this window.")
else:
    fig = go.Figure(go.Candlestick(
        x=prices["day"], open=prices["open_price"], high=prices["high_price"],
        low=prices["low_price"], close=prices["current_price"],
        increasing_line_color=UP, decreasing_line_color=DOWN))
    fig.update_layout(xaxis_rangeslider_visible=False)
    show(fig, 440)
    st.caption("Each candle uses the day's last captured quote, so 'close' may not be "
               "the official market close.")

st.subheader("Trading activity")
trades = load(sql.TRADES_HOURLY, (ticker, days))
require(trades, "No streamed trades for this company in this window.")

volume = trades["volume"].sum()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Trade records", f"{trades['trades'].sum():,.0f}")
c2.metric("Volume", f"{volume:,.0f}")
c3.metric("VWAP", fmt(trades["trade_value"].sum() / volume if volume else None))
c4.metric("Potential duplicates", f"{trades['potential_duplicates'].sum():,.0f}")
st.caption("Totals include records flagged as potential duplicates. Hours are UTC.")
show(px.bar(trades, x="hour", y="volume", color_discrete_sequence=[ACCENT],
            labels={"hour": "", "volume": "Volume"}), 300)
