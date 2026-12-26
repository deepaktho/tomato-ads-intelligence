import pytest

from ai_analyst.query_executor import (
    execute_query,
    extract_headline_value
)

from ai_analyst.sql_validator import (
    SQLValidationError
)


def test_total_gmv():

    result = execute_query("""
        SELECT SUM(gmv_inr) AS total_gmv
        FROM analytics.fct_orders
    """)

    value = extract_headline_value(
        result["data"],
        "total_gmv"
    )

    assert value == pytest.approx(440228493)


def test_delivered_orders():

    result = execute_query("""
        SELECT COUNT(*) AS delivered_orders
        FROM analytics.fct_orders
        WHERE is_delivered = TRUE
    """)

    value = extract_headline_value(
        result["data"],
        "delivered_orders"
    )

    assert value == 766975


def test_ever_boosted_restaurants():

    result = execute_query("""
        SELECT COUNT(*) AS restaurants
        FROM analytics.dim_restaurants
        WHERE ever_boosted = TRUE
    """)

    value = extract_headline_value(
        result["data"],
        "restaurants"
    )

    assert value == 411


def test_total_ad_spend():

    result = execute_query("""
        SELECT SUM(cost_inr) AS total_spend
        FROM analytics.fct_ad_clicks
    """)

    value = extract_headline_value(
        result["data"],
        "total_spend"
    )

    assert value == pytest.approx(
        7774394.02,
        abs=0.01
    )


def test_attributed_roas():

    result = execute_query("""
        WITH attributed AS (
            SELECT SUM(gmv_inr) AS gmv
            FROM analytics.fct_attribution
        ),
        spend AS (
            SELECT SUM(cost_inr) AS cost
            FROM analytics.fct_ad_clicks
            WHERE is_within_campaign_dates = TRUE
        )
        SELECT
            gmv / NULLIF(cost, 0) AS roas
        FROM attributed
        CROSS JOIN spend
    """)

    value = extract_headline_value(
        result["data"],
        "roas"
    )

    assert value == pytest.approx(
        3.1138,
        abs=0.0001
    )


def test_result_row_limit():

    result = execute_query("""
        SELECT restaurant_id, name
        FROM analytics.dim_restaurants
    """)

    assert result["row_count"] == 500
    assert result["truncated"] is True


def test_empty_result():

    result = execute_query("""
        SELECT city, SUM(gmv_inr) AS gmv
        FROM analytics.fct_orders
        WHERE city = 'Nonexistent City'
        GROUP BY city
    """)

    assert result["row_count"] == 0

    assert extract_headline_value(
        result["data"],
        "gmv"
    ) is None


def test_unsafe_query_rejected():

    with pytest.raises(SQLValidationError):

        execute_query("""
            DELETE FROM analytics.fct_orders
        """)


def test_external_file_rejected():

    with pytest.raises(SQLValidationError):

        execute_query("""
            SELECT *
            FROM read_csv_auto('private.csv')
        """)


def test_invalid_value_column():

    result = execute_query("""
        SELECT COUNT(*) AS restaurants
        FROM analytics.dim_restaurants
    """)

    assert extract_headline_value(
        result["data"],
        "nonexistent_column"
    ) is None

def test_multirow_result_no_headline():

    result = execute_query("""
        SELECT
            analysis_week,
            SUM(gmv_inr) AS total_gmv
        FROM analytics.fct_orders
        GROUP BY analysis_week
        ORDER BY analysis_week
    """)

    assert result["row_count"] == 26

    assert extract_headline_value(
        result["data"],
        "total_gmv"
    ) is None

    assert result["data"]["total_gmv"].sum() == (
        pytest.approx(440228493)
    )