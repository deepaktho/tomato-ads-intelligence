import streamlit as st
import pandas as pd
import plotly.express as px

from metrics import (
    get_incident_summary,
    get_incident_sensitivity,
    get_payment_baseline,
    get_concurrent_baseline,
    get_version_history
)

st.set_page_config(
    page_title="Incident Analysis",
    page_icon="🔍",
    layout="wide"
)

# --------------------------------------------------
# Load analytical results
# --------------------------------------------------

summary = get_incident_summary().iloc[0]
sensitivity = get_incident_sensitivity()
baseline = get_payment_baseline()
concurrent = get_concurrent_baseline().iloc[0]
version_history = get_version_history()

st.title("🔍 Kolkata GMV Incident Analysis")

st.caption(
    "Root Cause Investigation | GMV Decomposition | "
    "Estimated Business Impact"
)

st.write(
    "Investigating the unexpected GMV decline "
    "observed in Kolkata during Week 21."
)

st.divider()

# --------------------------------------------------
# 1. Executive incident overview
# --------------------------------------------------

st.header("Incident Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Affected City", summary["city"])

c2.metric(
    "Analysis Week",
    int(summary["analysis_week"])
)

c3.metric(
    "Observed GMV Decline",
    f'{summary["gmv_decline_pct"]:.2f}%'
)

c4.metric(
    "Observed GMV Loss",
    f'₹{summary["observed_gmv_decline"]/1e5:.2f} L'
)

c1, c2, c3 = st.columns(3)

c1.metric(
    "Affected Platform",
    str(summary["platform"]).title()
)

c2.metric(
    "Affected App Version",
    summary["affected_version"]
)

c3.metric(
    "Affected Payment Method",
    summary["payment_method"]
)

st.caption(
    f'Observed incident window: '
    f'{summary["incident_start"]} to '
    f'{summary["incident_end"]}'
)

st.error(
    f'Suspected root cause: '
    f'{summary["suspected_root_cause"]}'
)

st.divider()

# --------------------------------------------------
# 2. GMV decline decomposition
# --------------------------------------------------

st.header("GMV Decline Decomposition")

st.markdown(
    "**GMV = Sessions × Delivered Orders per Session × AOV**"
)

col1, col2 = st.columns(2)

with col1:

    gmv_comparison = pd.DataFrame({
        "Week": ["Week 20", "Week 21"],
        "GMV": [
            summary["week_20_gmv"],
            summary["week_21_gmv"]
        ]
    })

    fig = px.bar(
        gmv_comparison,
        x="Week",
        y="GMV",
        text_auto=".3s",
        title="Kolkata GMV: Before vs Incident Week",
        color="Week",
        color_discrete_sequence=[
            "#87CEFA", "#EF553B"
        ]
    )

    fig.update_layout(
        showlegend=False,
        yaxis_title="GMV (INR)"
    )

    st.plotly_chart(fig, use_container_width=True)

with col2:

    decomposition = pd.DataFrame({
        "Driver": [
            "Traffic",
            "Conversion",
            "Average Order Value"
        ],
        "Contribution": [
            summary["traffic_contribution_pct"],
            summary["conversion_contribution_pct"],
            summary["aov_contribution_pct"]
        ]
    })

    fig = px.bar(
        decomposition,
        x="Contribution",
        y="Driver",
        orientation="h",
        text_auto=".2f",
        title="Contribution to Observed GMV Decline",
        color="Driver",
        color_discrete_sequence=[
            "#87CEFA", "#EF553B", "#87CEFA"
        ]
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title="Share of GMV decline (%)",
        yaxis_title=None
    )

    st.plotly_chart(fig, use_container_width=True)

st.info(
    f'Conversion deterioration accounts for '
    f'{summary["conversion_contribution_pct"]:.2f}% '
    'of the observed GMV decline, making it the '
    'largest identified driver.'
)

st.divider()

# --------------------------------------------------
# 3. Payment failure investigation
# --------------------------------------------------

st.header("Payment Failure Investigation")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Affected Order Attempts",
    f'{int(summary["affected_attempts"]):,}'
)

c2.metric(
    "Actual Payment Failures",
    f'{int(summary["actual_payment_failures"]):,}'
)

c3.metric(
    "Historical Failure Rate",
    f'{summary["baseline_failure_pct"]:.2f}%'
)

c4.metric(
    "Incident Failure Rate",
    f'{summary["incident_failure_pct"]:.2f}%'
)

concurrent_failure_pct = (
    100 * concurrent["payment_failed_orders"]
    / concurrent["order_attempts"]
)

failure_comparison = pd.DataFrame({
    "Cohort": [
        "Historical baseline",
        "Affected version",
        "Unaffected versions"
    ],
    "Failure Rate": [
        summary["baseline_failure_pct"],
        summary["incident_failure_pct"],
        concurrent_failure_pct
    ]
})

col1, col2 = st.columns(2)

with col1:

    fig = px.bar(
        failure_comparison,
        x="Cohort",
        y="Failure Rate",
        text_auto=".2f",
        color="Cohort",
        title="Payment Failure Rate Comparison",
        color_discrete_sequence=[
            "#87CEFA", "#EF553B", "#2CA02C"
        ]
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title=None,
        yaxis_title="Payment failure rate (%)"
    )

    st.plotly_chart(fig, use_container_width=True)

with col2:

    fig = px.line(
        baseline,
        x="analysis_week",
        y="payment_failure_pct",
        markers=True,
        title="Historical Payment Failure Rate"
    )

    fig.update_layout(
        xaxis_title="Analysis Week",
        yaxis_title="Payment failure rate (%)"
    )

    fig.update_xaxes(dtick=1)

    st.plotly_chart(fig, use_container_width=True)

failure_multiple = (
    summary["incident_failure_pct"]
    / summary["baseline_failure_pct"]
)

st.warning(
    f'The affected cohort experienced a payment '
    f'failure rate approximately '
    f'{failure_multiple:.1f} times its historical '
    'baseline, while unaffected versions remained '
    'close to normal.'
)

st.divider()

# --------------------------------------------------
# 4. App version history
# --------------------------------------------------

st.header("App Version Investigation")

fig = px.bar(
    version_history,
    x="analysis_week",
    y="order_attempts",
    color="app_version",
    barmode="stack",
    title="Historical Android UPI App Version Distribution"
)

fig.update_layout(
    xaxis_title="Analysis Week",
    yaxis_title="Order Attempts",
    legend_title="App Version"
)

fig.update_xaxes(dtick=1)

st.plotly_chart(fig, use_container_width=True)

st.write(
    "The historical baseline uses version 7.3.5 "
    "during Weeks 18–20, providing a recent "
    "pre-incident comparison."
)

st.caption(
    f'Incident version: {summary["affected_version"]} | '
    f'Observed recovery version: '
    f'{summary["recovery_version"]}'
)

st.divider()

# --------------------------------------------------
# 5. Estimated business impact
# --------------------------------------------------

st.header("Estimated Business Impact")

c1, c2, c3 = st.columns(3)

c1.metric(
    "Estimated Lost Orders",
    f'{summary["estimated_lost_orders"]:,.0f}'
)

c2.metric(
    "Estimated Lost GMV",
    f'₹{summary["estimated_lost_gmv"]/1e5:.2f} L'
)

c3.metric(
    "Estimated Share of Decline",
    f'{summary["estimated_share_of_decline_pct"]:.2f}%'
)

observed_loss = summary["observed_gmv_decline"]
estimated_loss = summary["estimated_lost_gmv"]

impact = pd.DataFrame({
    "Component": [
        "Estimated payment incident impact",
        "Remaining GMV decline"
    ],
    "GMV": [
        estimated_loss,
        observed_loss - estimated_loss
    ]
})

fig = px.pie(
    impact,
    names="Component",
    values="GMV",
    hole=0.55,
    title="Estimated Incident Share of Observed GMV Decline",
    color_discrete_sequence=[
        "#EF553B", "#87CEFA"
    ]
)

fig.update_traces(
    textposition="inside",
    textinfo="percent"
)

st.plotly_chart(fig, use_container_width=True)

st.caption(
    "The remaining decline is not explained by "
    "this payment-incident estimate."
)

st.divider()

# --------------------------------------------------
# 6. Sensitivity analysis
# --------------------------------------------------

st.header("Impact Sensitivity Analysis")

c1, c2, c3 = st.columns(3)

c1.metric(
    "Lower Scenario Estimate",
    f'₹{summary["sensitivity_lower_gmv"]/1e5:.2f} L'
)

c2.metric(
    "Primary Estimate",
    f'₹{estimated_loss/1e5:.2f} L'
)

c3.metric(
    "Upper Scenario Estimate",
    f'₹{summary["sensitivity_upper_gmv"]/1e5:.2f} L'
)

sensitivity_plot = sensitivity.copy()

sensitivity_plot["Baseline Type"] = (
    sensitivity_plot["scenario"].apply(
        lambda x: "Primary estimate"
        if x == "Pooled historical baseline"
        else "Alternative baseline"
    )
)

fig = px.bar(
    sensitivity_plot,
    x="estimated_lost_gmv",
    y="scenario",
    orientation="h",
    color="Baseline Type",
    text_auto=".3s",
    title="Estimated Lost GMV Across Alternative Baselines",
    color_discrete_map={
        "Primary estimate": "#2CA02C",
        "Alternative baseline": "#508DBB"
    }
)

fig.add_vline(
    x=estimated_loss,
    line_dash="dash",
    line_color="green",
    annotation_text="Primary estimate"
)

fig.add_vline(
    x=observed_loss,
    line_dash="dash",
    line_color="red",
    annotation_text="Observed decline"
)

fig.update_layout(
    xaxis_title="Estimated Lost GMV (INR)",
    yaxis_title=None,
    showlegend=False
)

st.plotly_chart(fig, use_container_width=True)

st.dataframe(
    sensitivity.round(2),
    use_container_width=True,
    hide_index=True
)

st.caption(
    "The sensitivity range represents alternative "
    "baseline assumptions, not a statistical "
    "confidence interval."
)

st.divider()

# --------------------------------------------------
# 7. Methodology and limitations
# --------------------------------------------------

st.header("Methodology and Limitations")

with st.expander("How was the incident impact estimated?"):

    st.markdown("""
    1. Calculate the historical payment failure rate
       using Weeks 18–20.

    2. Apply the baseline failure rate to affected
       order attempts during the incident.

    3. Subtract expected failures from actual failures
       to estimate excess payment failures.

    4. Adjust excess failures using the historical
       delivery probability conditional on not failing
       at payment.

    5. Multiply estimated lost delivered orders by
       historical average order value.

    6. Repeat using alternative historical and
       concurrent baselines.
    """)

with st.expander("Can we establish causality?"):

    st.markdown("""
    The concentration of payment failures in one app
    version, platform, payment method and city provides
    strong observational evidence of a payment regression.

    However, the dataset does not contain engineering
    logs, payment gateway error codes or randomized
    assignment to app versions.

    Therefore, the technical root cause remains a
    hypothesis requiring engineering confirmation.

    The estimated lost GMV also assumes comparable
    delivery probabilities and order values across
    baseline and affected cohorts.
    """)

st.divider()

# --------------------------------------------------
# 8. Business recommendations
# --------------------------------------------------

st.header("Recommended Actions")

st.markdown("""
**Immediate containment**

- Investigate UPI payment logs for Android version 7.4.0.
- Confirm recovery following the 7.4.1 release.
- Roll back or disable the affected payment flow if
  the issue remains active.

**Customer recovery**

- Identify customers with failed payment attempts.
- Evaluate retries and subsequent successful orders
  before initiating recovery campaigns.

**Prevention**

- Monitor payment failure rates by city, platform,
  app version and payment method.
- Introduce automated anomaly alerts.
- Use staged application releases with payment
  health guardrails.
""")

st.divider()

st.download_button(
    "Download Incident Summary",
    data=pd.DataFrame([summary]).to_csv(index=False),
    file_name="incident_summary.csv",
    mime="text/csv"
)

st.caption(
    "Source: Tomato Ads dataset | DuckDB analytics "
    "layer | Root cause analysis outputs"
)