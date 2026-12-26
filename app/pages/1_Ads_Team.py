import streamlit as st
import plotly.express as px
import math

from metrics import get_advertiser_spend

from metrics import (
    get_ads_performance,
    aggregate_ads_metrics
)


st.set_page_config(
    page_title="Boost Advertising Performance",
    page_icon="📊",
    layout="wide"
)


@st.cache_data
def load_data():
    return get_ads_performance()


df = load_data()


st.title("📊 Boost Advertising Performance")

st.caption(
    "Ads Team Dashboard | Performance, "
    "Efficiency and Incrementality"
)


# --------------------------------
# Filters
# --------------------------------

st.subheader("Filters")

c1, c2, c3 = st.columns(3)

cities = c1.multiselect(
    "City",
    options=sorted(df["city"].unique()),
    default=[]
)

cuisines = c2.multiselect(
    "Cuisine",
    options=sorted(df["cuisine"].unique()),
    default=[]
)

weeks = c3.slider(
    "Analysis Week",
    min_value=1,
    max_value=26,
    value=(1, 26)
)


filtered = df[
    df["analysis_week"].between(
        weeks[0], weeks[1]
    )
].copy()

if cities:
    filtered = filtered[
        filtered["city"].isin(cities)
    ]

if cuisines:
    filtered = filtered[
        filtered["cuisine"].isin(cuisines)
    ]


st.caption(
    "Leave city and cuisine filters empty "
    "to include all available segments."
)

if filtered.empty:
    st.warning(
        "No advertising activity for the selected filters."
    )
    st.stop()


# --------------------------------
# KPI cards
# --------------------------------

summary = aggregate_ads_metrics(filtered).iloc[0]


def format_metric(value, suffix="", decimals=2):

    if value != value:
        return "N/A"

    return f"{value:,.{decimals}f}{suffix}"


st.divider()

st.subheader("Advertising KPIs")

c1, c2, c3 = st.columns(3)

c1.metric(
    "Eligible Ad Spend",
    f"₹{summary['ad_spend'] / 1e5:.2f} L"
)

c2.metric(
    "Attributed GMV",
    f"₹{summary['attributed_gmv'] / 1e5:.2f} L"
)

c3.metric(
    "Attributed ROAS",
    format_metric(summary["roas"], "x")
)

c1, c2, c3 = st.columns(3)

c1.metric(
    "CTR",
    format_metric(summary["ctr_pct"], "%")
)

c2.metric(
    "Click Conversion",
    format_metric(summary["conversion_pct"], "%")
)

c3.metric(
    "Attributed Orders",
    f"{summary['attributed_orders']:,.0f}"
)

c1, c2, c3 = st.columns(3)

c1.metric(
    "Cost per Click",
    format_metric(summary["cpc"], " INR")
)

c2.metric(
    "Cost per Attributed Order",
    format_metric(summary["cpa"], " INR")
)

c3.metric(
    "Eligible Clicks",
    f"{summary['clicks']:,.0f}"
)


# --------------------------------
# Weekly trends
# --------------------------------

st.divider()

st.subheader("Weekly Advertising Trends")

weekly = aggregate_ads_metrics(
    filtered,
    ["analysis_week"]
)

left, right = st.columns(2)

fig = px.line(
    weekly,
    x="analysis_week",
    y=["ad_spend", "attributed_gmv"],
    markers=True,
    title="Ad Spend vs Attributed GMV",
    labels={
        "analysis_week": "Week",
        "value": "Amount (INR)",
        "variable": "Metric"
    }
)

left.plotly_chart(
    fig,
    use_container_width=True
)

fig = px.line(
    weekly,
    x="analysis_week",
    y="roas",
    markers=True,
    title="Weekly Attributed ROAS",
    labels={
        "analysis_week": "Week",
        "roas": "ROAS (x)"
    }
)

fig.add_hline(
    y=3,
    line_dash="dash",
    annotation_text="Sales benchmark: 3x"
)

right.plotly_chart(
    fig,
    use_container_width=True
)


# --------------------------------
# City and cuisine performance
# --------------------------------

st.divider()

st.subheader("Segment Performance")

city = aggregate_ads_metrics(
    filtered,
    ["city"]
)

cuisine = aggregate_ads_metrics(
    filtered,
    ["cuisine"]
)

metric_options = {
    "Attributed ROAS": "roas",
    "Ad Spend": "ad_spend",
    "Attributed GMV": "attributed_gmv",
    "CTR": "ctr_pct",
    "Click Conversion": "conversion_pct",
    "Cost per Attributed Order": "cpa"
}

selected_metric = st.selectbox(
    "Compare segments by",
    list(metric_options.keys())
)

metric_column = metric_options[selected_metric]

left, right = st.columns(2)

fig = px.bar(
    city.sort_values(metric_column),
    x=metric_column,
    y="city",
    orientation="h",
    title=f"{selected_metric} by City",
    labels={
        metric_column: selected_metric,
        "city": "City"
    },
    hover_data=["ad_spend", "clicks"]
)

left.plotly_chart(
    fig,
    use_container_width=True
)

fig = px.bar(
    cuisine.sort_values(metric_column),
    x=metric_column,
    y="cuisine",
    orientation="h",
    title=f"{selected_metric} by Cuisine",
    labels={
        metric_column: selected_metric,
        "cuisine": "Cuisine"
    },
    hover_data=["ad_spend", "clicks"]
)

right.plotly_chart(
    fig,
    use_container_width=True
)


# --------------------------------
# Detailed performance table
# --------------------------------

st.divider()

st.subheader("Detailed Performance")

detail = aggregate_ads_metrics(
    filtered,
    ["city", "cuisine"]
).sort_values(
    "ad_spend",
    ascending=False
)

st.dataframe(
    detail.round(2),
    use_container_width=True,
    hide_index=True
)

st.download_button(
    "Download Performance Data",
    data=detail.to_csv(index=False),
    file_name="boost_performance.csv",
    mime="text/csv"
)


st.caption(
    "Attribution: 24-hour last eligible click. "
    "Advertising metrics use click-cohort weeks. "
    "Attributed ROAS does not measure causal impact."
)

# --------------------------------
# Advertising incrementality
# --------------------------------

st.divider()

st.subheader("Advertising Incrementality")

st.caption(
    "Fixed causal evaluation cohort: "
    "early rollout cities, weeks 9–16. "
    "This section is independent of dashboard filters."
)

attributed_roas = 2.97
incremental_roas = 0.48

incremental_share = (
    incremental_roas / attributed_roas * 100
)

c1, c2, c3 = st.columns(3)

c1.metric(
    "Comparable Attributed ROAS",
    f"{attributed_roas:.2f}x"
)

c2.metric(
    "Estimated Incremental ROAS",
    f"{incremental_roas:.2f}x"
)

c3.metric(
    "Estimated Incremental Share",
    f"{incremental_share:.1f}%"
)

left, right = st.columns(2)

fig = px.bar(
    x=["Attributed ROAS", "Incremental ROAS"],
    y=[attributed_roas, incremental_roas],
    color=["Attributed ROAS", "Incremental ROAS"],
    color_discrete_sequence=["#4682B4", "#2E8B57"],
    labels={"x": "", "y": "ROAS (x)"},
    title="Attributed vs Incremental ROAS"
)

fig.update_layout(showlegend=False)

fig.update_traces(
    texttemplate="%{y:.2f}x",
    textposition="outside"
)

left.plotly_chart(
    fig,
    use_container_width=True
)

with right:

    st.metric(
        "Estimated Incremental Orders",
        "1,891"
    )

    st.metric(
        "Estimated Incremental GMV",
        "₹9.22 L"
    )

    st.write("**95% iROAS Confidence Interval**")

    st.write("-0.32x to 1.29x")

    st.warning(
        "Positive estimated incrementality, "
        "but the effect is not statistically "
        "significant at the 5% level."
    )

st.info(
    "The sales team's attributed ROAS measures "
    "orders associated with advertising clicks. "
    "Incremental ROAS estimates additional GMV "
    "that would not have occurred without Boost."
)

with st.expander("Methodology and limitations"):

    st.markdown("""
    - Difference-in-Differences using staggered rollout.
    - Four early rollout cities and five comparison cities.
    - Eight pre-treatment and eight post-treatment weeks.
    - City and week fixed effects.
    - City-clustered standard errors.
    - Event study and placebo testing.
    - Leave-one-city-out robustness checks.
    - Permutation-based sensitivity analysis.
    - Differential trend sensitivity analysis.

    **Limitations**

    - Only nine city-level clusters.
    - Rollout assignment may not be random.
    - Estimates are sensitive to differential trends.
    - The confidence interval includes zero.
    - Results should not be extrapolated to individual
      restaurants or cuisines.
    """)

    # --------------------------------
# Advertiser spend concentration
# --------------------------------

st.divider()

st.subheader("Advertiser Spend Concentration")

st.caption(
    "Based on all recorded advertising spend, "
    "including clicks outside campaign dates."
)


@st.cache_data
def load_advertiser_spend():
    return get_advertiser_spend()


advertiser_df = load_advertiser_spend()

advertiser_filtered = advertiser_df[
    advertiser_df["analysis_week"].between(
        weeks[0], weeks[1]
    )
].copy()

if cities:
    advertiser_filtered = advertiser_filtered[
        advertiser_filtered["city"].isin(cities)
    ]

if cuisines:
    advertiser_filtered = advertiser_filtered[
        advertiser_filtered["cuisine"].isin(cuisines)
    ]


advertisers = (
    advertiser_filtered.groupby(
        ["restaurant_id", "restaurant_name",
         "city", "cuisine"],
        as_index=False
    )["ad_spend"]
    .sum()
    .sort_values(
        ["ad_spend", "restaurant_id"],
        ascending=[False, True]
    )
    .reset_index(drop=True)
)


if advertisers.empty:

    st.warning(
        "No advertisers in the selected segment."
    )

else:

    total_advertisers = len(advertisers)

    total_spend = advertisers["ad_spend"].sum()

    top_n = math.ceil(total_advertisers * 0.10)

    top_spend = (
        advertisers.head(top_n)["ad_spend"].sum()
    )

    concentration = 100 * top_spend / total_spend

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Spending Advertisers",
        f"{total_advertisers:,}"
    )

    c2.metric(
        "Top 10% Advertisers",
        f"{top_n:,}"
    )

    c3.metric(
        "Top 10% Spend Share",
        f"{concentration:.2f}%"
    )

    advertisers["advertiser_rank"] = (
        advertisers.index + 1
    )

    advertisers["cumulative_advertiser_pct"] = (
        100 * advertisers["advertiser_rank"]
        / total_advertisers
    )

    advertisers["cumulative_spend_pct"] = (
        100 * advertisers["ad_spend"].cumsum()
        / total_spend
    )

    left, right = st.columns(2)

    fig = px.bar(
        advertisers.head(10).sort_values("ad_spend"),
        x="ad_spend",
        y="restaurant_name",
        orientation="h",
        title="Top 10 Advertisers by Spend",
        labels={
            "ad_spend": "Ad Spend (INR)",
            "restaurant_name": "Restaurant"
        },
        hover_data=["city", "cuisine"]
    )

    left.plotly_chart(
        fig,
        use_container_width=True
    )

    fig = px.line(
        advertisers,
        x="cumulative_advertiser_pct",
        y="cumulative_spend_pct",
        title="Cumulative Spend Concentration",
        labels={
            "cumulative_advertiser_pct":
                "Top Advertisers (%)",
            "cumulative_spend_pct":
                "Cumulative Spend (%)"
        }
    )

    fig.add_vline(
        x=100 * top_n / total_advertisers,
        line_dash="dash",
        annotation_text="Top 10% (rounded up)"
    )

    right.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        "Advertisers are ranked by spend in descending "
        "order. Concentration is recalculated whenever "
        "the dashboard filters change."
    )