from pathlib import Path
import duckdb

ROOT_DIR = Path(__file__).resolve().parents[1]

DB_PATH = (
    ROOT_DIR / "data" / "processed" / "tomato.duckdb"
)

con = duckdb.connect(str(DB_PATH))

con.execute("CREATE SCHEMA IF NOT EXISTS analytics")

print("Connected to database")

con.execute("""
    CREATE OR REPLACE TABLE
        analytics.dim_restaurants AS

    SELECT
        r.*,
        c.campaign_id IS NOT NULL AS ever_boosted,
        c.start_date AS first_campaign_date

    FROM staging.stg_restaurants r

    LEFT JOIN (
        SELECT
            restaurant_id,
            MIN(campaign_id) AS campaign_id,
            MIN(start_date) AS start_date
        FROM staging.stg_campaigns
        GROUP BY restaurant_id
    ) c
        ON r.restaurant_id = c.restaurant_id
""")

print("dim_restaurants created")

con.execute("""
    CREATE OR REPLACE TABLE
        analytics.dim_campaigns AS

    SELECT
        c.*,
        r.city,
        r.cuisine,

        DATE_DIFF(
            'day', c.start_date, c.end_date
        ) + 1 AS campaign_duration_days

    FROM staging.stg_campaigns c

    JOIN staging.stg_restaurants r
        ON c.restaurant_id = r.restaurant_id
""")

print("dim_campaigns created")

con.execute("""
    CREATE OR REPLACE TABLE
        analytics.dim_city_calendar AS

    SELECT *
    FROM staging.stg_calendar
""")

print("dim_city_calendar created")

con.execute("""
    CREATE OR REPLACE TABLE
        analytics.fct_orders AS

    SELECT
        o.*,

        cal.analysis_week,
        cal.week_start_date,

        o.status = 'delivered' AS is_delivered,
        o.status = 'cancelled' AS is_cancelled,
        o.status = 'payment_failed'
            AS is_payment_failed,

        EXISTS (
            SELECT 1
            FROM staging.stg_campaigns c
            WHERE o.restaurant_id = c.restaurant_id
              AND o.order_date BETWEEN
                  c.start_date AND c.end_date
        ) AS is_boost_active

    FROM staging.stg_orders o

    LEFT JOIN analytics.dim_city_calendar cal
        ON o.city = cal.city
        AND o.order_date = cal.date
""")

print("fct_orders created")

con.execute("""
    CREATE OR REPLACE TABLE
        analytics.fct_ad_clicks AS

    SELECT
        k.*,
        cal.analysis_week,
        cal.week_start_date

    FROM staging.stg_ad_clicks k

    LEFT JOIN analytics.dim_city_calendar cal
        ON k.city = cal.city
        AND k.click_date = cal.date
""")

print("fct_ad_clicks created")

con.execute("""
    CREATE OR REPLACE TABLE
        analytics.fct_ad_impressions AS

    SELECT
        i.*,
        cal.analysis_week,
        cal.week_start_date

    FROM staging.stg_ad_impressions i

    LEFT JOIN analytics.dim_city_calendar cal
        ON i.city = cal.city
        AND i.date = cal.date
""")

print("fct_ad_impressions created")

con.execute("""
    CREATE OR REPLACE TABLE
        analytics.fct_sessions AS

    SELECT
        s.*,
        cal.analysis_week,
        cal.week_start_date

    FROM staging.stg_sessions s

    LEFT JOIN analytics.dim_city_calendar cal
        ON s.city = cal.city
        AND s.date = cal.date
""")

print("fct_sessions created")

tables = {
    "dim_restaurants": 1080,
    "dim_campaigns": 411,
    "dim_city_calendar": 1638,
    "fct_orders": 811935,
    "fct_ad_clicks": 804876,
    "fct_ad_impressions": 30821,
    "fct_sessions": 4920
}

print("\nANALYTICS TABLE SUMMARY")
print("-" * 60)

for table, expected in tables.items():

    actual = con.execute(f"""
        SELECT COUNT(*)
        FROM analytics.{table}
    """).fetchone()[0]

    status = "PASS" if actual == expected else "FAIL"

    print(
        f"{table:25} "
        f"{actual:>10,} "
        f"{status}"
    )

    assert actual == expected, (
        f"Unexpected row count in {table}"
    )

con.close()

print("\nAll analytics models created successfully")

