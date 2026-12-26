import streamlit as st
import pandas as pd
from pathlib import Path

from database import query


def get_platform_metrics():

    return query("""
        SELECT
            COUNT(*) AS order_attempts,
            COUNT(*) FILTER (
                WHERE is_delivered
            ) AS delivered_orders,
            SUM(gmv_inr) AS total_gmv,
            COUNT(DISTINCT city) AS total_cities,
            COUNT(DISTINCT restaurant_id) AS restaurants,
            SUM(gmv_inr) / NULLIF(
                COUNT(*) FILTER (WHERE is_delivered), 0
            ) AS aov
        FROM analytics.fct_orders
    """).iloc[0]


def get_ad_metrics():

    return query("""
        WITH clicks AS (
            SELECT
                COUNT(*) AS eligible_clicks,
                SUM(cost_inr) AS ad_spend
            FROM analytics.fct_ad_clicks
            WHERE is_within_campaign_dates
        ),

        impressions AS (
            SELECT
                SUM(impressions) AS total_impressions
            FROM analytics.fct_ad_impressions
            WHERE is_within_campaign_dates
        ),

        attribution AS (
            SELECT
                COUNT(*) AS attributed_orders,
                COUNT(DISTINCT click_id) AS converted_clicks,
                SUM(gmv_inr) AS attributed_gmv
            FROM analytics.fct_attribution
        )

        SELECT
            c.*,
            i.*,
            a.*,

            100.0 * c.eligible_clicks /
                NULLIF(i.total_impressions, 0) AS ctr_pct,

            100.0 * a.converted_clicks /
                NULLIF(c.eligible_clicks, 0) AS conversion_pct,

            a.attributed_gmv /
                NULLIF(c.ad_spend, 0) AS roas

        FROM clicks c
        CROSS JOIN impressions i
        CROSS JOIN attribution a

    """).iloc[0]


def get_weekly_platform_metrics():

    return query("""
        SELECT
            analysis_week,
            week_start_date,
            SUM(gmv_inr) AS gmv,
            COUNT(*) AS order_attempts,
            COUNT(*) FILTER (
                WHERE is_delivered
            ) AS delivered_orders
        FROM analytics.fct_orders
        GROUP BY analysis_week, week_start_date
        ORDER BY analysis_week
    """)


def get_advertiser_metrics():

    return query("""
        SELECT
            COUNT(*) AS total_restaurants,
            COUNT(*) FILTER (
                WHERE ever_boosted
            ) AS advertisers,

            100.0 * COUNT(*) FILTER (
                WHERE ever_boosted
            ) / COUNT(*) AS adoption_pct

        FROM analytics.dim_restaurants
    """).iloc[0]


def get_ads_performance():

    return query("""
        WITH clicks AS (
            SELECT
                c.city,
                r.cuisine,
                c.analysis_week,
                COUNT(*) AS clicks,
                SUM(c.cost_inr) AS ad_spend,
                COUNT(DISTINCT c.restaurant_id)
                    AS advertisers
            FROM analytics.fct_ad_clicks c
            JOIN analytics.dim_restaurants r
                ON c.restaurant_id = r.restaurant_id
            WHERE c.is_within_campaign_dates
            GROUP BY 1, 2, 3
        ),

        impressions AS (
            SELECT
                i.city,
                r.cuisine,
                i.analysis_week,
                SUM(i.impressions) AS impressions
            FROM analytics.fct_ad_impressions i
            JOIN analytics.dim_restaurants r
                ON i.restaurant_id = r.restaurant_id
            WHERE i.is_within_campaign_dates
            GROUP BY 1, 2, 3
        ),

        attribution AS (
            SELECT
                c.city,
                r.cuisine,
                c.analysis_week,
                COUNT(*) AS attributed_orders,
                COUNT(DISTINCT a.click_id)
                    AS converted_clicks,
                SUM(a.gmv_inr) AS attributed_gmv
            FROM analytics.fct_attribution a
            JOIN analytics.fct_ad_clicks c
                ON a.click_id = c.click_id
            JOIN analytics.dim_restaurants r
                ON a.restaurant_id = r.restaurant_id
            GROUP BY 1, 2, 3
        ),

        segment_keys AS (
            SELECT city, cuisine, analysis_week
            FROM clicks

            UNION

            SELECT city, cuisine, analysis_week
            FROM impressions

            UNION

            SELECT city, cuisine, analysis_week
            FROM attribution
        )

        SELECT
            k.city,
            k.cuisine,
            k.analysis_week,
            COALESCE(c.clicks, 0) AS clicks,
            COALESCE(c.ad_spend, 0) AS ad_spend,
            COALESCE(c.advertisers, 0) AS advertisers,
            COALESCE(i.impressions, 0) AS impressions,
            COALESCE(a.attributed_orders, 0)
                AS attributed_orders,
            COALESCE(a.converted_clicks, 0)
                AS converted_clicks,
            COALESCE(a.attributed_gmv, 0)
                AS attributed_gmv

        FROM segment_keys k

        LEFT JOIN clicks c
            USING (city, cuisine, analysis_week)

        LEFT JOIN impressions i
            USING (city, cuisine, analysis_week)

        LEFT JOIN attribution a
            USING (city, cuisine, analysis_week)

        ORDER BY analysis_week, city, cuisine
    """)

def aggregate_ads_metrics(df, group_by=None):

    additive_columns = [
        "clicks",
        "impressions",
        "ad_spend",
        "attributed_orders",
        "converted_clicks",
        "attributed_gmv"
    ]

    if group_by:

        result = (
            df.groupby(group_by, as_index=False)
            [additive_columns]
            .sum()
        )

    else:

        result = df[additive_columns].sum().to_frame().T

    result["ctr_pct"] = (
        100 * result["clicks"]
        / result["impressions"].replace(0, float("nan"))
    )

    result["conversion_pct"] = (
        100 * result["converted_clicks"]
        / result["clicks"].replace(0, float("nan"))
    )

    result["roas"] = (
        result["attributed_gmv"]
        / result["ad_spend"].replace(0, float("nan"))
    )

    result["cpc"] = (
        result["ad_spend"]
        / result["clicks"].replace(0, float("nan"))
    )

    result["cpa"] = (
        result["ad_spend"]
        / result["attributed_orders"].replace(
            0, float("nan")
        )
    )

    return result


def get_advertiser_spend():

    return query("""
        SELECT
            c.restaurant_id,
            r.name AS restaurant_name,
            c.city,
            r.cuisine,
            c.analysis_week,
            SUM(c.cost_inr) AS ad_spend
        FROM analytics.fct_ad_clicks c
        JOIN analytics.dim_restaurants r
            ON c.restaurant_id = r.restaurant_id
        GROUP BY 1, 2, 3, 4, 5
    """)


def get_restaurant_directory():

    return query("""
        SELECT
            restaurant_id,
            name AS restaurant_name,
            city,
            cuisine,
            rating,
            avg_item_price,
            ever_boosted,
            first_campaign_date
        FROM analytics.dim_restaurants
        ORDER BY city, cuisine, restaurant_name
    """)

def get_restaurant_business_performance():

    return query("""
        SELECT
            restaurant_id,
            analysis_week,
            COUNT(*) AS order_attempts,

            COUNT(*) FILTER (
                WHERE is_delivered
            ) AS delivered_orders,

            COUNT(*) FILTER (
                WHERE is_cancelled
            ) AS cancelled_orders,

            COUNT(*) FILTER (
                WHERE is_payment_failed
            ) AS payment_failed_orders,

            SUM(gmv_inr) AS gmv

        FROM analytics.fct_orders

        GROUP BY
            restaurant_id,
            analysis_week

        ORDER BY
            restaurant_id,
            analysis_week
    """)

def get_restaurant_ad_performance():

    return query("""
        WITH clicks AS (

            SELECT
                restaurant_id,
                analysis_week,
                COUNT(*) AS clicks,
                SUM(cost_inr) AS ad_spend

            FROM analytics.fct_ad_clicks

            WHERE is_within_campaign_dates

            GROUP BY 1, 2
        ),

        impressions AS (

            SELECT
                restaurant_id,
                analysis_week,
                SUM(impressions) AS impressions

            FROM analytics.fct_ad_impressions

            WHERE is_within_campaign_dates

            GROUP BY 1, 2
        ),

        attribution AS (

            SELECT
                a.restaurant_id,
                c.analysis_week,
                COUNT(*) AS attributed_orders,
                COUNT(DISTINCT a.click_id)
                    AS converted_clicks,
                SUM(a.gmv_inr) AS attributed_gmv

            FROM analytics.fct_attribution a

            JOIN analytics.fct_ad_clicks c
                ON a.click_id = c.click_id

            GROUP BY 1, 2
        ),

        restaurant_weeks AS (

            SELECT restaurant_id, analysis_week
            FROM clicks

            UNION

            SELECT restaurant_id, analysis_week
            FROM impressions

            UNION

            SELECT restaurant_id, analysis_week
            FROM attribution
        )

        SELECT
            w.restaurant_id,
            w.analysis_week,

            COALESCE(c.clicks, 0) AS clicks,
            COALESCE(c.ad_spend, 0) AS ad_spend,
            COALESCE(i.impressions, 0) AS impressions,

            COALESCE(a.attributed_orders, 0)
                AS attributed_orders,

            COALESCE(a.converted_clicks, 0)
                AS converted_clicks,

            COALESCE(a.attributed_gmv, 0)
                AS attributed_gmv

        FROM restaurant_weeks w

        LEFT JOIN clicks c
            USING (restaurant_id, analysis_week)

        LEFT JOIN impressions i
            USING (restaurant_id, analysis_week)

        LEFT JOIN attribution a
            USING (restaurant_id, analysis_week)

        ORDER BY
            w.restaurant_id,
            w.analysis_week
    """)

def get_restaurant_campaign_performance():

    return query("""
        WITH clicks AS (

            SELECT
                campaign_id,
                COUNT(*) AS clicks,
                SUM(cost_inr) AS ad_spend

            FROM analytics.fct_ad_clicks

            WHERE is_within_campaign_dates

            GROUP BY campaign_id
        ),

        attribution AS (

            SELECT
                campaign_id,
                COUNT(*) AS attributed_orders,
                SUM(gmv_inr) AS attributed_gmv

            FROM analytics.fct_attribution

            GROUP BY campaign_id
        )

        SELECT
            d.campaign_id,
            d.restaurant_id,
            d.start_date,
            d.end_date,
            d.campaign_duration_days,
            d.cpc_bid_inr,
            d.daily_budget_inr,
            d.objective,

            d.daily_budget_inr *
                d.campaign_duration_days
                AS planned_budget,

            COALESCE(c.clicks, 0) AS clicks,
            COALESCE(c.ad_spend, 0) AS ad_spend,

            COALESCE(a.attributed_orders, 0)
                AS attributed_orders,

            COALESCE(a.attributed_gmv, 0)
                AS attributed_gmv

        FROM analytics.dim_campaigns d

        LEFT JOIN clicks c
            USING (campaign_id)

        LEFT JOIN attribution a
            USING (campaign_id)

        ORDER BY d.start_date
    """)

# ============================================================
# INCIDENT ANALYSIS
# ============================================================

from pathlib import Path

INCIDENT_REPORT_DIR = (
    Path(__file__).resolve().parent.parent
    / "reports"
    / "root_cause_analysis"
)


@st.cache_data
def get_incident_summary():
    return pd.read_csv(
        INCIDENT_REPORT_DIR / "incident_summary.csv",
        dtype={
            "affected_version": str,
            "recovery_version": str
        }
    )


@st.cache_data
def get_incident_sensitivity():
    return pd.read_csv(
        INCIDENT_REPORT_DIR / "incident_sensitivity.csv"
    )


@st.cache_data
def get_payment_baseline():
    return pd.read_csv(
        INCIDENT_REPORT_DIR / "payment_baseline.csv"
    )


@st.cache_data
def get_concurrent_baseline():
    return pd.read_csv(
        INCIDENT_REPORT_DIR / "concurrent_baseline.csv"
    )


@st.cache_data
def get_version_history():
    return pd.read_csv(
        INCIDENT_REPORT_DIR / "version_history.csv",
        dtype={"app_version": str}
    )

