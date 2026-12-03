"""Cached, error-safe access on top of the existing run_query()."""
from decimal import Decimal

import pandas as pd
import streamlit as st

from utils.queries import run_query


@st.cache_data(ttl=300, max_entries=200, show_spinner="Querying Redshift...")
def _cached(query: str, params: tuple | None) -> pd.DataFrame:
    df = run_query(query, params) if params else run_query(query)
    # Redshift NUMERIC arrives as Decimal, which Plotly and pandas math dislike.
    for col in df.columns:
        values = df[col].dropna()
        if not values.empty and isinstance(values.iloc[0], Decimal):
            df[col] = pd.to_numeric(df[col])
    return df


def load(query: str, params: tuple | None = None) -> pd.DataFrame:
    try:
        return _cached(query, params)
    except Exception as exc:  # errors are not cached, so a rerun retries
        st.error("Could not load data from Redshift.")
        with st.expander("Error details"):
            st.code(str(exc))
        st.stop()


def with_tickers(query: str, tickers: list[str]) -> str:
    """Expand {tickers} into one %s placeholder per ticker."""
    return query.format(tickers=", ".join(["%s"] * len(tickers)))
