from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Database location
DB_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "tomato.duckdb"
)


@st.cache_data(ttl=3600, show_spinner=False)
def query(sql: str, params=None) -> pd.DataFrame:

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    with duckdb.connect(
        str(DB_PATH),
        read_only=True
    ) as con:

        return con.execute(
            sql,
            params if params is not None else []
        ).df()