
import streamlit as st
import pandas as pd
import plotly.express as px

from metrics import (
    get_restaurant_directory,
    get_restaurant_business_performance,
    get_restaurant_ad_performance,
    get_restaurant_campaign_performance
)

st.set_page_config(
    page_title="Restaurant Performance",
    page_icon="🍽️",
    layout="wide"
)

# --------------------------------------------------
# Helper functions
# --------------------------------------------------

def safe_divide(numerator, denominator):
    return numerator / denominator if denominator > 0 else None


def format_currency(value):
    if value is None or pd.isna(value):
        return "N/A"
    if abs(value) >= 1e7:
        return f"₹{value / 1e7:,.2f} Cr"
    if abs(value) >= 1e5:
        return f"₹{value / 1e5:,.2f} L"
    return f"₹{value:,.2f}"


def format_ratio(value):
    return "N/A" if value is None else f"{value:.2f}x"


def format_pct(value):
    return "N/A" if value is None else f"{value * 100:.2f}%"


def calculate_ad_metrics(df):

    spend = df["ad_spend"].sum()
    clicks = df["clicks"].sum()
    impressions = df["impressions"].sum()
    attributed_orders = df["attributed_orders"].sum()
    converted_clicks = df["converted_clicks"].sum()
    attributed_gmv = df["attributed_gmv"].sum()

    return {
        "ad_spend": spend,
        "clicks": clicks,
        "impressions": impressions,
        "attributed_orders": attributed_orders,
        "attributed_gmv": attributed_gmv,
        "roas": safe_divide(attributed_gmv, spend),
        "ctr": safe_divide(clicks, impressions),
        "conversion": safe_divide(converted_clicks, clicks),
        "cpc": safe_divide(spend, clicks),
        "cpa": safe_divide(spend, attributed_orders)
    }


# --------------------------------------------------
# Load data
# --------------------------------------------------

directory = get_restaurant_directory()
business = get_restaurant_business_performance()
ads = get_restaurant_ad_performance()
campaigns = get_restaurant_campaign_performance()

st.title("🍽️ Restaurant Performance Dashboard")

st.caption(
    "Restaurant Intelligence | Business Performance, "
    "Advertising Efficiency and Peer Benchmarking"
)

# --------------------------------------------------
# Filters
# --------------------------------------------------

st.header("Select Restaurant")

f1, f2, f3 = st.columns(3)

with f1:
    city = st.selectbox(
        "City",
        sorted(directory["city"].unique())
    )

city_directory = directory[directory["city"] == city]

with f2:
    cuisine = st.selectbox(
        "Cuisine",
        ["All"] + sorted(city_directory["cuisine"].unique())
    )

filtered_directory = city_directory.copy()

if cuisine != "All":
    filtered_directory = filtered_directory[
        filtered_directory["cuisine"] == cuisine
    ]

with f3:
    advertiser_only = st.checkbox(
        "Show Boost advertisers only",
        value=True
    )

if advertiser_only:
    filtered_directory = filtered_directory[
        filtered_directory["ever_boosted"]
    ]

if filtered_directory.empty:
    st.warning("No restaurants match the selected filters.")
    st.stop()

restaurant_names = filtered_directory.set_index(
    "restaurant_id"
)["restaurant_name"].to_dict()

restaurant_id = st.selectbox(
    "Restaurant",
    filtered_directory["restaurant_id"].tolist(),
    format_func=lambda x: restaurant_names[x]
)

week_range = st.slider(
    "Analysis Week",
    min_value=1,
    max_value=26,
    value=(1, 26)
)

start_week, end_week = week_range

restaurant = directory[
    directory["restaurant_id"] == restaurant_id
].iloc[0]

# --------------------------------------------------
# Filter datasets
# --------------------------------------------------

business_period = business[
    business["analysis_week"].between(
        start_week, end_week
    )
]

ads_period = ads[
    ads["analysis_week"].between(
        start_week, end_week
    )
]

restaurant_business = business_period[
    business_period["restaurant_id"] == restaurant_id
].copy()

restaurant_ads = ads_period[
    ads_period["restaurant_id"] == restaurant_id
].copy()

restaurant_campaigns = campaigns[
    campaigns["restaurant_id"] == restaurant_id
].copy()

ad_metrics = calculate_ad_metrics(restaurant_ads)

# --------------------------------------------------
# Restaurant profile
# --------------------------------------------------

st.divider()

st.header(restaurant["restaurant_name"])

p1, p2, p3, p4 = st.columns(4)

p1.metric("City", restaurant["city"])
p2.metric("Cuisine", restaurant["cuisine"])
p3.metric("Rating", f'{restaurant["rating"]:.1f}/5')
p4.metric(
    "Average Item Price",
    format_currency(restaurant["avg_item_price"])
)

if restaurant["ever_boosted"]:
    first_campaign = pd.to_datetime(
        restaurant["first_campaign_date"]
    ).strftime("%d %b %Y")

    st.caption(f"Boost advertiser since {first_campaign}")
else:
    st.caption("This restaurant has never used Boost.")

# --------------------------------------------------
# Business overview
# --------------------------------------------------

st.divider()
st.header("Business Overview")

gmv = restaurant_business["gmv"].sum()
delivered_orders = restaurant_business["delivered_orders"].sum()
order_attempts = restaurant_business["order_attempts"].sum()
cancelled_orders = restaurant_business["cancelled_orders"].sum()
payment_failures = restaurant_business["payment_failed_orders"].sum()

aov = safe_divide(gmv, delivered_orders)

b1, b2, b3, b4 = st.columns(4)

b1.metric("Total GMV", format_currency(gmv))
b2.metric("Delivered Orders", f"{delivered_orders:,.0f}")
b3.metric("Average Order Value", format_currency(aov))
b4.metric("Order Attempts", f"{order_attempts:,.0f}")

b5, b6, b7 = st.columns(3)

b5.metric(
    "Delivery Success Rate",
    format_pct(safe_divide(delivered_orders, order_attempts))
)

b6.metric(
    "Cancellation Rate",
    format_pct(safe_divide(cancelled_orders, order_attempts))
)

b7.metric(
    "Payment Failure Rate",
    format_pct(safe_divide(payment_failures, order_attempts))
)

# --------------------------------------------------
# Advertising performance
# --------------------------------------------------

st.divider()
st.header("Boost Advertising Performance")

a1, a2, a3 = st.columns(3)

a1.metric(
    "Eligible Ad Spend",
    format_currency(ad_metrics["ad_spend"])
)

a2.metric(
    "Attributed GMV",
    format_currency(ad_metrics["attributed_gmv"])
)

a3.metric(
    "Attributed ROAS",
    format_ratio(ad_metrics["roas"])
)

a4, a5, a6 = st.columns(3)

a4.metric("CTR", format_pct(ad_metrics["ctr"]))

a5.metric(
    "Click Conversion",
    format_pct(ad_metrics["conversion"])
)

a6.metric(
    "Attributed Orders",
    f'{ad_metrics["attributed_orders"]:,.0f}'
)

a7, a8, a9 = st.columns(3)

a7.metric(
    "Cost per Click",
    format_currency(ad_metrics["cpc"])
)

a8.metric(
    "Cost per Attributed Order",
    format_currency(ad_metrics["cpa"])
)

a9.metric(
    "Eligible Clicks",
    f'{ad_metrics["clicks"]:,.0f}'
)

if ad_metrics["ad_spend"] == 0:
    st.info(
        "No eligible advertising spend was recorded "
        "during the selected period."
    )

st.caption(
    "Advertising metrics use a 24-hour last eligible "
    "click attribution window and click-cohort weeks."
)

# --------------------------------------------------
# Weekly trends
# --------------------------------------------------

st.divider()
st.header("Weekly Performance Trends")

weeks = pd.DataFrame({
    "analysis_week": range(start_week, end_week + 1)
})

weekly_business = weeks.merge(
    restaurant_business,
    on="analysis_week",
    how="left"
).fillna(0)

weekly_ads = weeks.merge(
    restaurant_ads,
    on="analysis_week",
    how="left"
).fillna(0)

c1, c2 = st.columns(2)

with c1:
    fig = px.line(
        weekly_business,
        x="analysis_week",
        y="gmv",
        markers=True,
        title="Weekly GMV",
        labels={
            "analysis_week": "Analysis Week",
            "gmv": "GMV (INR)"
        }
    )

    st.plotly_chart(fig, use_container_width=True)

with c2:
    fig = px.line(
        weekly_business,
        x="analysis_week",
        y="delivered_orders",
        markers=True,
        title="Weekly Delivered Orders",
        labels={
            "analysis_week": "Analysis Week",
            "delivered_orders": "Delivered Orders"
        }
    )

    st.plotly_chart(fig, use_container_width=True)

c3, c4 = st.columns(2)

with c3:
    fig = px.line(
        weekly_ads,
        x="analysis_week",
        y=["ad_spend", "attributed_gmv"],
        markers=True,
        title="Ad Spend vs Attributed GMV",
        labels={
            "analysis_week": "Analysis Week",
            "value": "Amount (INR)",
            "variable": "Metric"
        }
    )

    st.plotly_chart(fig, use_container_width=True)

with c4:
    weekly_ads["roas"] = (
        weekly_ads["attributed_gmv"]
        / weekly_ads["ad_spend"].where(
            weekly_ads["ad_spend"] > 0
        )
    )

    fig = px.line(
        weekly_ads,
        x="analysis_week",
        y="roas",
        markers=True,
        title="Weekly Attributed ROAS",
        labels={
            "analysis_week": "Analysis Week",
            "roas": "ROAS (x)"
        }
    )

    fig.add_hline(
        y=3,
        line_dash="dash",
        annotation_text="Sales benchmark: 3x"
    )

    st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# Peer benchmarking
# --------------------------------------------------

st.divider()
st.header("Peer Benchmarking")

peer_directory = directory[
    (directory["city"] == restaurant["city"])
    & (directory["cuisine"] == restaurant["cuisine"])
    & (directory["restaurant_id"] != restaurant_id)
]

peer_ids = peer_directory["restaurant_id"].tolist()

peer_ads = ads_period[
    ads_period["restaurant_id"].isin(peer_ids)
]

active_peer_ids = (
    peer_ads.groupby("restaurant_id")["ad_spend"]
    .sum()
)

active_peer_count = int((active_peer_ids > 0).sum())

st.caption(
    f"Benchmark: {active_peer_count} other spending "
    f"advertisers in {restaurant['city']} offering "
    f"{restaurant['cuisine']} cuisine during the selected period."
)

if active_peer_count == 0:

    st.warning(
        "No spending peers are available for this period."
    )

else:

    peer_metrics = calculate_ad_metrics(peer_ads)

    benchmark = pd.DataFrame({
        "Metric": [
            "Attributed ROAS",
            "CTR",
            "Click Conversion",
            "Cost per Click",
            "Cost per Attributed Order"
        ],
        "Your Restaurant": [
            format_ratio(ad_metrics["roas"]),
            format_pct(ad_metrics["ctr"]),
            format_pct(ad_metrics["conversion"]),
            format_currency(ad_metrics["cpc"]),
            format_currency(ad_metrics["cpa"])
        ],
        "Peer Benchmark": [
            format_ratio(peer_metrics["roas"]),
            format_pct(peer_metrics["ctr"]),
            format_pct(peer_metrics["conversion"]),
            format_currency(peer_metrics["cpc"]),
            format_currency(peer_metrics["cpa"])
        ]
    })

    st.dataframe(
        benchmark,
        hide_index=True,
        use_container_width=True
    )

    st.caption(
        "Peer metrics are calculated from pooled counts "
        "and amounts, not simple averages of restaurant ratios. "
        "The selected restaurant is excluded."
    )

    comparison_metrics = [
        ("Attributed ROAS", "roas", 1),
        ("CTR (%)", "ctr", 100),
        ("Click Conversion (%)", "conversion", 100)
    ]

    comparison_columns = st.columns(3)

    for column, (label, key, multiplier) in zip(
        comparison_columns, comparison_metrics
    ):

        own = ad_metrics[key]
        peer = peer_metrics[key]

        comparison = pd.DataFrame({
            "Group": ["Your Restaurant", "Peers"],
            "Value": [
                own * multiplier if own is not None else None,
                peer * multiplier if peer is not None else None
            ]
        })

        fig = px.bar(
            comparison,
            x="Group",
            y="Value",
            color="Group",
            title=label,
            text_auto=".2f"
        )

        fig.update_layout(
            showlegend=False,
            xaxis_title=None,
            yaxis_title=None,
            height=320
        )

        column.plotly_chart(
            fig,
            use_container_width=True
        )

# --------------------------------------------------
# Campaign performance
# --------------------------------------------------

st.divider()
st.header("Campaign Performance")

st.caption(
    "Lifetime campaign performance. This section is "
    "independent of the analysis-week filter."
)

if restaurant_campaigns.empty:

    st.info("No Boost campaigns found for this restaurant.")

else:

    restaurant_campaigns["roas"] = (
        restaurant_campaigns["attributed_gmv"]
        / restaurant_campaigns["ad_spend"].where(
            restaurant_campaigns["ad_spend"] > 0
        )
    )

    restaurant_campaigns["budget_utilization_pct"] = (
        100 * restaurant_campaigns["ad_spend"]
        / restaurant_campaigns["planned_budget"].where(
            restaurant_campaigns["planned_budget"] > 0
        )
    )

    d1, d2, d3 = st.columns(3)

    d1.metric(
        "Total Campaigns",
        len(restaurant_campaigns)
    )

    d2.metric(
        "Lifetime Planned Budget",
        format_currency(
            restaurant_campaigns["planned_budget"].sum()
        )
    )

    d3.metric(
        "Lifetime Eligible Spend",
        format_currency(
            restaurant_campaigns["ad_spend"].sum()
        )
    )

    campaign_columns = [
        "campaign_id",
        "start_date",
        "end_date",
        "objective",
        "daily_budget_inr",
        "planned_budget",
        "ad_spend",
        "attributed_orders",
        "attributed_gmv",
        "roas",
        "budget_utilization_pct"
    ]

    st.dataframe(
        restaurant_campaigns[campaign_columns].round(2),
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Download Campaign Performance",
        restaurant_campaigns.to_csv(index=False),
        file_name=f"{restaurant_id}_campaigns.csv",
        mime="text/csv"
    )

    st.caption(
        "Planned budget is daily budget multiplied by "
        "campaign duration. It is not guaranteed spend."
    )

# --------------------------------------------------
# Business interpretation
# --------------------------------------------------

st.divider()
st.header("What Does This Mean for Your Restaurant?")

roas = ad_metrics["roas"]

if roas is None:

    st.info(
        "There is insufficient advertising activity "
        "to evaluate attributed returns in this period."
    )

else:

    st.write(
        f"For every ₹1 spent on eligible Boost clicks, "
        f"₹{roas:.2f} of delivered GMV was attributed "
        f"to advertising."
    )

    if active_peer_count > 0:

        peer_roas = peer_metrics["roas"]

        if peer_roas is not None:

            if roas > peer_roas:
                st.success(
                    "Your attributed ROAS is above the "
                    "pooled city-cuisine peer benchmark."
                )
            else:
                st.warning(
                    "Your attributed ROAS is at or below "
                    "the pooled city-cuisine peer benchmark. "
                    "Review campaign targeting, click costs "
                    "and conversion efficiency."
                )

    st.warning(
        "Attributed GMV is not necessarily incremental GMV. "
        "Some customers may have ordered without seeing an ad. "
        "Attributed ROAS also does not measure profitability."
    )

st.info(
    "Before increasing advertising budgets, consider "
    "controlled experiments, contribution margins and "
    "incremental customer acquisition. Restaurant-level "
    "incremental ROAS has not been established."
)

st.divider()

st.caption(
    "Source: Tomato Ads dataset | DuckDB analytics layer | "
    "GMV represents delivered gross item value."
)
