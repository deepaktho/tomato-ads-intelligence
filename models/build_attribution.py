
from pathlib import Path
import duckdb
import time

ROOT_DIR = Path(__file__).resolve().parents[1]

DB_PATH = (
    ROOT_DIR / "data" / "processed" / "tomato.duckdb"
)

con = duckdb.connect(str(DB_PATH))

start_time = time.time()

print("Connected to database")
print("Building attribution model...")

con.execute("""
    CREATE OR REPLACE TABLE
        analytics.fct_attribution AS

    WITH eligible_matches AS (
        SELECT
            o.order_id,
            k.click_id,
            o.customer_id,
            o.restaurant_id,
            k.campaign_id,
            o.city,
            k.click_ts,
            o.order_ts,
            k.click_date,
            o.order_date,
            o.analysis_week,
            o.gmv_inr,
            o.net_item_value_inr,
            k.cost_inr AS click_cost_inr,

            DATE_DIFF(
                'second', k.click_ts, o.order_ts
            ) / 60.0 AS minutes_to_order,

            ROW_NUMBER() OVER (
                PARTITION BY o.order_id
                ORDER BY
                    k.click_ts DESC,
                    k.click_id DESC
            ) AS attribution_rank

        FROM analytics.fct_orders o

        JOIN analytics.fct_ad_clicks k
            ON o.customer_id = k.customer_id
            AND o.restaurant_id = k.restaurant_id

            AND k.click_ts <= o.order_ts

            AND k.click_ts >=
                o.order_ts - INTERVAL '24 hours'

        WHERE o.is_delivered = TRUE
          AND o.has_customer_id = TRUE
          AND k.is_within_campaign_dates = TRUE
    )

    SELECT * EXCLUDE (attribution_rank)

    FROM eligible_matches

    WHERE attribution_rank = 1
""")

print("fct_attribution created")

print("\nATTRIBUTION SUMMARY")
print("-" * 60)

summary = con.execute("""
    SELECT
        COUNT(*) AS attributed_orders,
        COUNT(DISTINCT order_id) AS unique_orders,
        COUNT(DISTINCT click_id) AS converted_clicks,
        COUNT(DISTINCT customer_id) AS converted_customers,
        ROUND(SUM(gmv_inr), 2) AS attributed_gmv,
        ROUND(AVG(minutes_to_order), 2)
            AS avg_minutes_to_order,
        ROUND(MEDIAN(minutes_to_order), 2)
            AS median_minutes_to_order

    FROM analytics.fct_attribution
""").df()

print(summary.T)

con.close()

print(
    f"\nExecution time: "
    f"{time.time() - start_time:.2f} seconds"
)

print("Attribution model created successfully")


