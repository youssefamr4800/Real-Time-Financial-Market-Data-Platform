import streamlit as st

from utils import sql
from utils.data import load
from utils.ui import require, setup_page

setup_page("Market Terminal", "Financial market analytics on the Redshift Gold layer")

companies = load(sql.COMPANIES)
quotes = load(sql.LATEST_QUOTES)
require(companies, "gold.dim_companies has no current records.")

c1, c2, c3 = st.columns(3)
c1.metric("Companies", f"{len(companies):,}")
c2.metric("Industries", f"{companies['industry'].nunique():,}")
c3.metric("Latest quote (UTC)",
          "N/A" if quotes.empty else f"{quotes['quote_timestamp'].max():%d %b %H:%M}")

st.subheader("Sections")
st.page_link("pages/1_Market_Overview.py", label="Market Overview")
st.page_link("pages/2_Stock_Analysis.py", label="Stock Analysis")
st.page_link("pages/3_Fundamentals.py", label="Fundamentals")
st.page_link("pages/4_Market_Intelligence.py", label="Market Intelligence")
st.page_link("pages/5_News.py", label="News")
