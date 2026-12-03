from datetime import timedelta
from html import escape

import pandas as pd
import plotly.express as px
import streamlit as st

from utils import sql
from utils.data import load
from utils.ui import ACCENT, require, setup_page, show

PAGE_SIZE = 20

setup_page("News", "Company and general market news · timestamps in UTC")

bounds = load(sql.NEWS_BOUNDS).iloc[0]
if pd.isna(bounds["last_at"]):
    st.info("No news articles found.")
    st.stop()
first_day = pd.Timestamp(bounds["first_at"]).date()
last_day = pd.Timestamp(bounds["last_at"]).date()
options = load(sql.NEWS_OPTIONS).dropna()

# ---------- Filters ----------
with st.sidebar:
    st.header("Filters")
    news_type = st.radio("News type", ["All", "Company News", "General Market News"])
    tickers = st.multiselect(
        "Company ticker", options.loc[options["kind"] == "ticker", "value"].tolist(),
        disabled=news_type == "General Market News",
        help="Selecting a ticker limits results to company news.")
    publishers = st.multiselect(
        "Source", options.loc[options["kind"] == "publisher", "value"].tolist())
    dates = st.date_input(
        "Date range", value=(max(first_day, last_day - timedelta(days=7)), last_day),
        min_value=first_day, max_value=last_day)
    search = st.text_input("Search headline or summary", max_chars=100).strip()

if len(dates) != 2:
    st.info("Select both a start and an end date.")
    st.stop()


def build_where() -> tuple[str, list]:
    clauses = ["published_at >= %s", "published_at < %s"]
    params: list = [dates[0], dates[1] + timedelta(days=1)]
    if news_type != "All":
        clauses.append("news_type = %s")
        params.append("Company" if news_type == "Company News" else "General")
    for column, values in (("ticker", tickers if news_type != "General Market News" else []),
                           ("publisher", publishers)):
        if values:
            clauses.append(f"{column} IN ({', '.join(['%s'] * len(values))})")
            params.extend(values)
    if search:
        # STRPOS treats % and _ in the search text literally.
        clauses.append("(STRPOS(LOWER(headline), %s) > 0 OR STRPOS(LOWER(summary), %s) > 0)")
        params.extend([search.lower()] * 2)
    return " AND ".join(clauses), params


where, params = build_where()


def query_news(template: str, extra: tuple = ()) -> pd.DataFrame:
    return load(template.format(where=where), (*params, *extra))


def card(row) -> str:
    def clean(value, limit=None) -> str:
        if pd.isna(value):
            return ""
        text = " ".join(str(value).split())
        if limit and len(text) > limit:
            text = text[:limit].rsplit(" ", 1)[0] + "…"
        return escape(text).replace("$", "&#36;")  # stop Markdown reading $ as LaTeX

    url = "" if pd.isna(row.article_url) else str(row.article_url)
    headline = clean(row.headline) or "Untitled"
    if url.startswith(("http://", "https://")):
        title = (f'<a class="title" href="{escape(url)}" target="_blank" '
                 f'rel="noopener noreferrer">{headline}</a>')
    else:
        title = f'<span class="title">{headline}</span>'
    kind = row.news_type.lower()
    meta = [f"{pd.Timestamp(row.published_at):%d %b %Y %H:%M}",
            clean(row.publisher), clean(row.tickers)]
    return (f'<div class="news"><div class="meta"><span class="tag {kind}">{kind.upper()}</span>'
            f'{" · ".join(m for m in meta if m)}</div>{title}'
            f'<div class="summary">{clean(row.summary, 300)}</div></div>')


# ---------- KPIs ----------
totals = query_news(sql.NEWS_TOTALS)
require(totals, "No articles match these filters.")
by_type = dict(zip(totals["news_type"], totals["articles"]))
total = int(sum(by_type.values()))
c1, c2, c3 = st.columns(3)
c1.metric("Articles", f"{total:,}")
c2.metric("Company news", f"{int(by_type.get('Company', 0)):,}")
c3.metric("General market news", f"{int(by_type.get('General', 0)):,}")

feed_tab, analytics_tab = st.tabs(["News feed", "Analytics"])

with feed_tab:
    pages = max(1, -(-total // PAGE_SIZE))
    # Keyed on the filters so the page number resets when they change.
    page = st.number_input(f"Page (of {pages})", 1, pages, 1,
                           key=f"page_{where}_{params}")
    feed = query_news(sql.NEWS_FEED, (PAGE_SIZE, (page - 1) * PAGE_SIZE))
    st.markdown("".join(card(r) for r in feed.itertuples()), unsafe_allow_html=True)

with analytics_tab:
    st.subheader("News volume")
    show(px.bar(query_news(sql.NEWS_VOLUME), x="day", y="articles", color="news_type",
                color_discrete_map={"Company": ACCENT, "General": "#5DADE2"},
                labels={"day": "", "articles": "Articles"}))
    st.subheader("Most covered companies")
    top = query_news(sql.NEWS_TOP_TICKERS)
    if top.empty:
        st.info("No company-linked articles in this selection.")
    else:
        show(px.bar(top, x="articles", y="ticker", orientation="h",
                    color_discrete_sequence=[ACCENT],
                    labels={"articles": "Articles", "ticker": ""})
             .update_yaxes(autorange="reversed"))
