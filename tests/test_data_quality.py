
from pathlib import Path
import duckdb
import pytest

ROOT_DIR = Path(__file__).resolve().parents[1]

DB_PATH = (
    ROOT_DIR / "data" / "processed" / "tomato.duckdb"
)


@pytest.fixture(scope="module")
def con():
    connection = duckdb.connect(
        str(DB_PATH),
        read_only=True
    )

    yield connection

    connection.close()


# 1. Primary key definitions

PRIMARY_KEYS = [
    ("dim_restaurants", ["restaurant_id"]),
    ("dim_campaigns", ["campaign_id"]),
    ("dim_city_calendar", ["city", "date"]),
    ("fct_orders", ["order_id"]),
    ("fct_ad_clicks", ["click_id"]),
    ("fct_ad_impressions", ["campaign_id", "date"]),
    (
        "fct_sessions",
        ["city", "date", "platform", "app_version"]
    ),
    ("fct_attribution", ["order_id"])
]


# 2. Uniqueness tests

@pytest.mark.parametrize("table, columns", PRIMARY_KEYS)
def test_primary_key_uniqueness(con, table, columns):

    keys = ", ".join(columns)

    result = con.execute(f"""
        SELECT COUNT(*)
        FROM (
            SELECT {keys}
            FROM analytics.{table}
            GROUP BY {keys}
            HAVING COUNT(*) > 1
        )
    """).fetchone()[0]

    assert result == 0, (
        f"{table}: {result} duplicate key groups"
    )


# 3. Not-null tests

@pytest.mark.parametrize("table, columns", PRIMARY_KEYS)
def test_primary_key_not_null(con, table, columns):

    condition = " OR ".join(
        f"{column} IS NULL"
        for column in columns
    )

    result = con.execute(f"""
        SELECT COUNT(*)
        FROM analytics.{table}
        WHERE {condition}
    """).fetchone()[0]

    assert result == 0, (
        f"{table}: {result} null primary keys"
    )


# 4. Foreign key definitions

RELATIONSHIPS = [
    ("fct_orders", "restaurant_id",
     "dim_restaurants", "restaurant_id"),

    ("dim_campaigns", "restaurant_id",
     "dim_restaurants", "restaurant_id"),

    ("fct_ad_clicks", "restaurant_id",
     "dim_restaurants", "restaurant_id"),

    ("fct_ad_clicks", "campaign_id",
     "dim_campaigns", "campaign_id"),

    ("fct_ad_impressions", "campaign_id",
     "dim_campaigns", "campaign_id"),

    ("fct_attribution", "order_id",
     "fct_orders", "order_id"),

    ("fct_attribution", "click_id",
     "fct_ad_clicks", "click_id"),

    ("fct_attribution", "campaign_id",
     "dim_campaigns", "campaign_id")
]


@pytest.mark.parametrize(
    "child, child_key, parent, parent_key",
    RELATIONSHIPS
)
def test_foreign_key_relationship(
    con, child, child_key, parent, parent_key
):

    result = con.execute(f"""
        SELECT COUNT(*)
        FROM analytics.{child} c
        LEFT JOIN analytics.{parent} p
            ON c.{child_key} = p.{parent_key}
        WHERE p.{parent_key} IS NULL
    """).fetchone()[0]

    assert result == 0, (
        f"{child}: {result} orphan records"
    )


# 5. Business logic tests

BUSINESS_RULES = [
    (
        "fct_orders",
        "gmv_inr < 0"
    ),
    (
        "fct_orders",
        "NOT is_delivered AND gmv_inr <> 0"
    ),
    (
        "fct_orders",
        "status NOT IN "
        "('delivered', 'cancelled', 'payment_failed')"
    ),
    (
        "fct_ad_clicks",
        "cost_inr <= 0"
    ),
    (
        "fct_ad_impressions",
        "impressions < 0 OR viewable_impressions < 0"
    ),
    (
        "fct_ad_impressions",
        "viewable_impressions > impressions"
    ),
    (
        "fct_sessions",
        "sessions < 0"
    ),
    (
        "dim_campaigns",
        "end_date < start_date"
    ),
    (
        "fct_attribution",
        "minutes_to_order < 0 OR minutes_to_order > 1440"
    ),
    (
        "fct_attribution",
        "customer_id IS NULL"
    ),
    (
        "fct_orders",
        "analysis_week IS NULL "
        "OR analysis_week NOT BETWEEN 1 AND 26"
    )
]


@pytest.mark.parametrize("table, condition", BUSINESS_RULES)
def test_business_rules(con, table, condition):

    result = con.execute(f"""
        SELECT COUNT(*)
        FROM analytics.{table}
        WHERE {condition}
    """).fetchone()[0]

    assert result == 0, (
        f"{table}: {result} violations of {condition}"
    )


# 6. Attribution consistency

def test_attribution_consistency(con):

    result = con.execute("""
        SELECT COUNT(*)

        FROM analytics.fct_attribution a

        JOIN analytics.fct_orders o
            ON a.order_id = o.order_id

        JOIN analytics.fct_ad_clicks k
            ON a.click_id = k.click_id

        WHERE
            o.customer_id IS DISTINCT FROM k.customer_id
            OR o.restaurant_id IS DISTINCT FROM k.restaurant_id
            OR NOT o.is_delivered
            OR NOT k.is_within_campaign_dates
            OR k.click_ts > o.order_ts
            OR k.click_ts <
                o.order_ts - INTERVAL '24 hours'
            OR a.gmv_inr IS DISTINCT FROM o.gmv_inr
            OR a.campaign_id IS DISTINCT FROM k.campaign_id
    """).fetchone()[0]

    assert result == 0, (
        f"{result} invalid attribution records"
    )
