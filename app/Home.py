import streamlit as st
import pandas as pd
import plotly.express as px

from database import PROJECT_ROOT

from metrics import (
    get_platform_metrics,
    get_ad_metrics,
    get_weekly_platform_metrics,
    get_advertiser_metrics
)


st.set_page_config(
    page_title="Tomato Ads Intelligence",
    page_icon="🍅",
    layout="wide"
)


# Load metrics

platform = get_platform_metrics()
ads = get_ad_metrics()
advertisers = get_advertiser_metrics()
weekly = get_weekly_platform_metrics()


# Page heading

st.title("🍅 Tomato Ads Intelligence")

st.caption(
    "Executive Overview | April – October 2026"
)

st.markdown(
    "Understanding advertising performance, "
    "true incrementality and operational health."
)

st.divider()


# Platform overview

st.subheader("Platform Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total GMV",
    f"₹{platform['total_gmv'] / 1e7:.2f} Cr"
)

c2.metric(
    "Delivered Orders",
    f"{platform['delivered_orders']:,.0f}"
)

c3.metric(
    "Average Order Value",
    f"₹{platform['aov']:,.2f}"
)

c4.metric(
    "Cities",
    f"{platform['total_cities']:.0f}"
)


# Advertising overview

st.subheader("Boost Advertising Performance")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Eligible Ad Spend",
    f"₹{ads['ad_spend'] / 1e5:.2f} L"
)

c2.metric(
    "Attributed ROAS",
    f"{ads['roas']:.2f}x"
)

c3.metric(
    "Click-through Rate",
    f"{ads['ctr_pct']:.2f}%"
)

c4.metric(
    "Click Conversion",
    f"{ads['conversion_pct']:.2f}%"
)


# Restaurant adoption

c1, c2, c3 = st.columns(3)

c1.metric(
    "Total Restaurants",
    f"{advertisers['total_restaurants']:,.0f}"
)

c2.metric(
    "Boost Advertisers",
    f"{advertisers['advertisers']:,.0f}"
)

c3.metric(
    "Boost Adoption",
    f"{advertisers['adoption_pct']:.2f}%"
)

st.divider()


# Weekly trends

st.subheader("Weekly Business Performance")

left, right = st.columns(2)

fig_gmv = px.line(
    weekly,
    x="analysis_week",
    y="gmv",
    markers=True,
    title="Weekly GMV",
    labels={
        "analysis_week": "Analysis Week",
        "gmv": "GMV (INR)"
    }
)

fig_orders = px.line(
    weekly,
    x="analysis_week",
    y="delivered_orders",
    markers=True,
    title="Weekly Delivered Orders",
    labels={
        "analysis_week": "Analysis Week",
        "delivered_orders": "Delivered Orders"
    }
)

left.plotly_chart(
    fig_gmv,
    use_container_width=True
)

right.plotly_chart(
    fig_orders,
    use_container_width=True
)

st.divider()


# Key analytical findings

st.subheader("Key Business Findings")

left, right = st.columns(2)

with left:

    st.markdown("#### Advertising Incrementality")

    st.metric(
        "Estimated Incremental ROAS",
        "0.48x"
    )

    st.caption(
        "Early rollout cities | Weeks 9–16"
    )

    st.markdown(
        """
        - Comparable attributed ROAS: **2.97x**
        - Estimated incremental GMV: **₹9.22 lakh**
        - Estimated incremental orders: **1,891**
        - 95% iROAS CI: **-0.32x to 1.29x**
        """
    )

    st.warning(
        "Positive estimated incrementality, but the "
        "effect is not statistically significant at 5%."
    )


with right:

    st.markdown("#### Kolkata Payment Incident")

    incident = pd.read_csv(
        PROJECT_ROOT
        / "reports"
        / "root_cause_analysis"
        / "incident_summary.csv"
    ).iloc[0]

    st.metric(
        "Estimated Incident GMV Loss",
        f"₹{incident['estimated_lost_gmv'] / 1e5:.2f} L"
    )

    st.caption("Kolkata | Week 21")

    st.markdown(
        f"""
        - Observed GMV decline:
          **{incident['gmv_decline_pct']:.2f}%**
        - Affected version: **{incident['affected_version']}**
        - Affected payment method: **UPI**
        - Payment failure rate:
          **{incident['incident_failure_pct']:.2f}%**
        """
    )

    st.error(
        "Likely UPI payment regression associated "
        "with Android version 7.4.0."
    )


st.divider()

st.caption(
    "Source: Tomato Ads dataset | DuckDB analytics layer | "
    "GMV represents delivered gross item value."
)