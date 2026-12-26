
# Tomato Ads — Metric Definitions

## 1. General conventions

- Currency: Indian Rupees (INR).
- Analysis period: 6 April to 4 October 2026.
- Weeks run from Monday to Sunday.
- Analysis week 1 begins on 6 April 2026.
- Analysis week 21 begins on 24 August 2026.
- Ratios are stored as fractions and displayed as
  percentages where appropriate.
- Division by zero returns NULL.

## 2. Order metrics

### Gross Merchandise Value (GMV)

Definition:
Total item value of successfully delivered orders,
before discounts and excluding delivery fees.

Source: analytics.fct_orders

Formula: SUM(gmv_inr)

Rationale:
Measures realized restaurant merchandise sales
without mixing delivery charges or failed transactions.

### Net GMV

Delivered item value after discounts.

Formula:
SUM(net_item_value_inr) FILTER (WHERE is_delivered)

### Delivered orders

COUNT(*) FILTER (WHERE is_delivered)

### Average Order Value (AOV)

GMV / delivered orders

### Cancellation rate

Cancelled orders / total order attempts

### Payment failure rate

Payment-failed orders / total order attempts

## 3. Advertising metrics

### Total ad spend

Source: analytics.fct_ad_clicks

Formula: SUM(cost_inr)

Includes all recorded click costs.

### Eligible ad spend

SUM(cost_inr) FILTER (WHERE is_within_campaign_dates)

Excludes activity outside recorded campaign dates.

### Click-through rate (CTR)

Eligible clicks / eligible served impressions

Use total served impressions rather than viewable
impressions because the metric specification does
not explicitly require viewability.

### Click conversion rate

Distinct attributed click IDs / eligible clicks

Measures the proportion of clicks that resulted
in at least one delivered order.

### Order conversion rate

Attributed delivered orders / eligible clicks

Follows the original Boost metric specification.

A click can receive credit for multiple orders.

### Attributed GMV

Source: analytics.fct_attribution

Formula: SUM(gmv_inr)

### Attributed ROAS

Attributed GMV / eligible ad spend

This measures attributed revenue, not causal lift.

### Incremental ROAS

Estimated incremental GMV / corresponding ad spend

Incremental GMV must be estimated using a causal
method and not conventional click attribution.

## 4. Attribution methodology

Use 24-hour last-click attribution.

Eligibility rules:

- Same customer ID.
- Same restaurant ID.
- Click timestamp at or before order timestamp.
- Maximum click-to-order interval of 24 hours.
- Successfully delivered order.
- Click within valid campaign dates.
- Most recent eligible click receives credit.
- Click ID resolves identical timestamp ties.

Each order is attributed at most once.
One click may receive credit for multiple orders.

Orders with missing customer IDs remain in platform
metrics but are excluded from customer attribution.

The 24-hour window is an analytical assumption.
Report sensitivity to shorter attribution windows.

## 5. Campaign definitions

Ever boosted:
Restaurant has at least one recorded campaign.

Active campaign:
Campaign start date <= analysis date <= end date.

Active advertiser:
Restaurant with at least one active campaign
during the relevant analysis period.

Ever-boosted status must not be confused with
active advertising or city rollout exposure.

## 6. Platform traffic metrics

Sessions:
SUM(sessions) from analytics.fct_sessions.

Platform conversion rate:
Delivered orders / sessions.

GMV decomposition:
GMV = sessions x platform conversion rate x AOV.

This conversion rate is an aggregate ratio,
not an individually tracked session conversion.

## 7. Data quality decisions

- Removed 1,200 duplicate order records.
- Standardized order cities using restaurant master.
- Preferred non-null customer IDs when resolving
  otherwise identical duplicate orders.
- Preserved orders with missing customer IDs.
- Retained and flagged 368 pre-campaign clicks.
- Retained and flagged 271 pre-campaign impression rows.
- Excluded out-of-campaign activity from eligible
  advertising performance metrics.
- Included all recorded click costs in total ad spend.
- Preserved cancelled and payment-failed order attempts.

## 8. Safe aggregation rules

- Never directly join multiple fact tables and
  aggregate without checking their grains.
- Aggregate fact tables independently to a common
  grain before joining.
- Calculate ratios from summed numerators and
  denominators, not averages of individual ratios.
- Never sum click_cost_inr from fct_attribution
  to calculate total ad spend.
- Use city and date together when joining the
  city-calendar dimension.

## 9. Attribution validation findings

24-hour attributed orders: 42,014
24-hour attributed GMV: INR 24,197,007
24-hour attributed ROAS: 3.1138x

1-hour attributed ROAS: approximately 0.13x
6-hour attributed ROAS: approximately 0.78x

Chi-square goodness-of-fit test:
- Statistic: 21.9172
- Degrees of freedom: 23
- P-value: 0.525257

The test fails to reject a uniform click-to-order
time distribution at the 5% significance level.

Attribution timing and window sensitivity raise
concerns about advertising effectiveness but do
not independently establish cannibalization.

Causal incrementality analysis is required.
