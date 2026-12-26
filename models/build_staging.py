from pathlib import Path
import duckdb

ROOT_DIR = Path(__file__).resolve().parents[1]

DB_PATH = (
    ROOT_DIR / "data" / "processed" / "tomato.duckdb"
)

con = duckdb.connect(str(DB_PATH))

con.execute("CREATE SCHEMA IF NOT EXISTS staging")

print("Connected to database")


con.execute("""
    CREATE OR REPLACE TABLE staging.stg_orders AS

    WITH standardized AS (
        SELECT DISTINCT
            o.order_id,
            o.restaurant_id,
            o.customer_id,
            r.city,
            o.order_ts,
            o.platform,
            o.app_version,
            o.payment_method,
            o.items_value_inr,
            o.delivery_fee_inr,
            o.discount_inr,
            o.status
        FROM raw.orders o
        JOIN raw.restaurants r
            ON o.restaurant_id = r.restaurant_id
    ),

    ranked AS (
        SELECT *,
            ROW_NUMBER() OVER (
                PARTITION BY order_id
                ORDER BY
                    CASE
                        WHEN customer_id IS NOT NULL
                        THEN 0
                        ELSE 1
                    END,
                    customer_id
            ) AS rn
        FROM standardized
    )

    SELECT
        * EXCLUDE (rn),
        CAST(order_ts AS DATE) AS order_date,
        items_value_inr - discount_inr
            AS net_item_value_inr,
        CASE
            WHEN status = 'delivered'
            THEN items_value_inr
            ELSE 0
        END AS gmv_inr,
        customer_id IS NOT NULL
            AS has_customer_id
    FROM ranked
    WHERE rn = 1
""")

print("stg_orders created")

for table in [
    "restaurants",
    "campaigns",
    "sessions"
]:
    con.execute(f"""
        CREATE OR REPLACE TABLE
            staging.stg_{table} AS
        SELECT *
        FROM raw.{table}
    """)

    print(f"stg_{table} created")

    con.execute("""
    CREATE OR REPLACE TABLE
        staging.stg_ad_clicks AS

    SELECT
        k.*,
        r.city,
        CAST(k.click_ts AS DATE) AS click_date,
        CAST(k.click_ts AS DATE)
            BETWEEN c.start_date AND c.end_date
            AS is_within_campaign_dates

    FROM raw.ad_clicks k

    JOIN raw.campaigns c
        ON k.campaign_id = c.campaign_id

    JOIN raw.restaurants r
        ON k.restaurant_id = r.restaurant_id
""")

print("stg_ad_clicks created")


con.execute("""
    CREATE OR REPLACE TABLE
        staging.stg_ad_impressions AS

    SELECT
        i.*,
        c.restaurant_id,
        r.city,
        i.date BETWEEN c.start_date
            AND c.end_date
            AS is_within_campaign_dates

    FROM raw.ad_impressions i

    JOIN raw.campaigns c
        ON i.campaign_id = c.campaign_id

    JOIN raw.restaurants r
        ON c.restaurant_id = r.restaurant_id
""")

print("stg_ad_impressions created")


con.execute("""
    CREATE OR REPLACE TABLE
        staging.stg_calendar AS

    SELECT
        *,
        EXTRACT(YEAR FROM date) AS year,
        EXTRACT(MONTH FROM date) AS month,
        EXTRACT(WEEK FROM date) AS iso_week,

        CAST(
            FLOOR(
                DATE_DIFF(
                    'day',
                    DATE '2026-04-06',
                    date
                ) / 7.0
            ) + 1 AS INTEGER
        ) AS analysis_week,

        CAST(
            DATE_TRUNC('week', date)
            AS DATE
        ) AS week_start_date,

        DAYOFWEEK(date) IN (0, 6)
            AS is_weekend

    FROM raw.calendar
""")

print("stg_calendar created")


print("\nSTAGING TABLE SUMMARY")
print("-" * 45)

tables = [
    "orders",
    "restaurants",
    "campaigns",
    "ad_clicks",
    "ad_impressions",
    "sessions",
    "calendar"
]

for table in tables:

    raw_count = con.execute(f"""
        SELECT COUNT(*) FROM raw.{table}
    """).fetchone()[0]

    staging_count = con.execute(f"""
        SELECT COUNT(*)
        FROM staging.stg_{table}
    """).fetchone()[0]

    print(
        f"{table:20} "
        f"Raw: {raw_count:>8,} "
        f"Staging: {staging_count:>8,}"
    )

con.close()

print("\nAll staging models created successfully")

