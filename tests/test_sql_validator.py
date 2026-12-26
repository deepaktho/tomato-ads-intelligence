import pytest

from ai_analyst.sql_validator import (
    validate_sql,
    SQLValidationError
)


SAFE_QUERIES = [

    # Basic aggregation
    """
    SELECT SUM(gmv_inr) AS total_gmv
    FROM analytics.fct_orders
    """,

    # Grouped aggregation
    """
    SELECT city, COUNT(*) AS orders
    FROM analytics.fct_orders
    GROUP BY city
    """,

    # CTR using CTEs
    """
    WITH clicks AS (
        SELECT city, COUNT(*) AS n
        FROM analytics.fct_ad_clicks
        WHERE is_within_campaign_dates = TRUE
        GROUP BY city
    ),
    impressions AS (
        SELECT city, SUM(impressions) AS n
        FROM analytics.fct_ad_impressions
        WHERE is_within_campaign_dates = TRUE
        GROUP BY city
    )
    SELECT
        c.city,
        c.n / NULLIF(i.n, 0) AS ctr
    FROM clicks c
    JOIN impressions i USING (city)
    ORDER BY ctr DESC
    LIMIT 1
    """,

    # Window function
    """
    SELECT
        city,
        SUM(gmv_inr) AS gmv,
        DENSE_RANK() OVER (
            ORDER BY SUM(gmv_inr) DESC
        ) AS city_rank
    FROM analytics.fct_orders
    GROUP BY city
    """,

    # Click-cohort ROAS
    """
    WITH attributed AS (
        SELECT SUM(a.gmv_inr) AS attributed_gmv
        FROM analytics.fct_attribution a
        JOIN analytics.dim_city_calendar c
            ON a.city = c.city
            AND a.click_date = c.date
        WHERE a.city = 'Pune'
            AND c.analysis_week = 12
    ),
    spend AS (
        SELECT SUM(cost_inr) AS eligible_spend
        FROM analytics.fct_ad_clicks
        WHERE city = 'Pune'
            AND analysis_week = 12
            AND is_within_campaign_dates = TRUE
    )
    SELECT
        attributed_gmv
        / NULLIF(eligible_spend, 0) AS roas
    FROM attributed, spend
    """
]


UNSAFE_QUERIES = [

    # Data modification
    "DELETE FROM analytics.fct_orders",

    """
    UPDATE analytics.fct_orders
    SET gmv_inr = 0
    """,

    "DROP TABLE analytics.fct_orders",

    """
    CREATE TABLE analytics.test AS
    SELECT * FROM analytics.fct_orders
    """,

    # Multiple statements
    """
    SELECT COUNT(*) FROM analytics.fct_orders;
    DROP TABLE analytics.fct_orders;
    """,

    # Unauthorized schemas
    "SELECT * FROM raw.orders",

    "SELECT * FROM staging.stg_orders",

    "SELECT * FROM information_schema.tables",

    # Unauthorized tables
    "SELECT * FROM analytics.secret_table",

    # External file access
    "SELECT * FROM read_csv_auto('private.csv')",

    "SELECT * FROM read_parquet('private.parquet')",

    "SELECT * FROM 'private.csv'",

    # External network access
    """
    SELECT *
    FROM read_csv_auto('https://example.com/data.csv')
    """,

    # Administrative operations
    "INSTALL httpfs",

    "LOAD httpfs",

    "ATTACH 'other.duckdb' AS other_db",

    "PRAGMA show_tables",

    # External export
    """
    COPY analytics.fct_orders
    TO 'export.csv'
    """,

    # Nested unauthorized access
    """
    WITH hidden AS (
        SELECT * FROM raw.orders
    )
    SELECT * FROM hidden
    """,

    # Empty query
    "",

    # Invalid SQL
    "SELECT FROM WHERE"
]


@pytest.mark.parametrize("sql", SAFE_QUERIES)
def test_safe_queries(sql):

    validated = validate_sql(sql)

    assert isinstance(validated, str)
    assert len(validated) > 0


@pytest.mark.parametrize("sql", UNSAFE_QUERIES)
def test_unsafe_queries(sql):

    with pytest.raises(SQLValidationError):

        validate_sql(sql)