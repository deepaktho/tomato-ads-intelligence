# Tomato Ads — Data Dictionary

## Data architecture

Raw CSVs → Raw tables → Staging → Analytics

The analytics schema is the primary consumption layer for dashboards and the AI analyst.

## analytics.dim_restaurants

- **Description:** Restaurant attributes and advertising history.
- **Grain:** One row per restaurant
- **Primary key:** restaurant_id
- **Row count:** 1,080

| Column | Data type |
|---|---|
| restaurant_id | VARCHAR |
| name | VARCHAR |
| city | VARCHAR |
| cuisine | VARCHAR |
| rating | DOUBLE |
| avg_item_price | BIGINT |
| onboarded_at | DATE |
| ever_boosted | BOOLEAN |
| first_campaign_date | DATE |

## analytics.dim_campaigns

- **Description:** Campaign configuration, dates and bidding details.
- **Grain:** One row per campaign
- **Primary key:** campaign_id
- **Row count:** 411

| Column | Data type |
|---|---|
| campaign_id | VARCHAR |
| restaurant_id | VARCHAR |
| start_date | DATE |
| end_date | DATE |
| cpc_bid_inr | DOUBLE |
| daily_budget_inr | BIGINT |
| objective | VARCHAR |
| city | VARCHAR |
| cuisine | VARCHAR |
| campaign_duration_days | BIGINT |

## analytics.dim_city_calendar

- **Description:** Calendar, weather and festival information.
- **Grain:** One row per city per date
- **Primary key:** city, date
- **Row count:** 1,638

| Column | Data type |
|---|---|
| date | DATE |
| city | VARCHAR |
| rain_mm | DOUBLE |
| is_festival | BOOLEAN |
| festival_name | VARCHAR |
| year | BIGINT |
| month | BIGINT |
| iso_week | BIGINT |
| analysis_week | INTEGER |
| week_start_date | DATE |
| is_weekend | BOOLEAN |

## analytics.fct_orders

- **Description:** Order transactions, outcomes and realized GMV.
- **Grain:** One row per unique order attempt
- **Primary key:** order_id
- **Row count:** 811,935

| Column | Data type |
|---|---|
| order_id | VARCHAR |
| restaurant_id | VARCHAR |
| customer_id | VARCHAR |
| city | VARCHAR |
| order_ts | TIMESTAMP |
| platform | VARCHAR |
| app_version | VARCHAR |
| payment_method | VARCHAR |
| items_value_inr | DOUBLE |
| delivery_fee_inr | BIGINT |
| discount_inr | DOUBLE |
| status | VARCHAR |
| order_date | DATE |
| net_item_value_inr | DOUBLE |
| gmv_inr | DOUBLE |
| has_customer_id | BOOLEAN |
| analysis_week | INTEGER |
| week_start_date | DATE |
| is_delivered | BOOLEAN |
| is_cancelled | BOOLEAN |
| is_payment_failed | BOOLEAN |
| is_boost_active | BOOLEAN |

## analytics.fct_ad_clicks

- **Description:** Advertising clicks, costs and campaign eligibility.
- **Grain:** One row per advertising click
- **Primary key:** click_id
- **Row count:** 804,876

| Column | Data type |
|---|---|
| click_id | VARCHAR |
| restaurant_id | VARCHAR |
| customer_id | VARCHAR |
| click_ts | TIMESTAMP |
| campaign_id | VARCHAR |
| cost_inr | DOUBLE |
| platform | VARCHAR |
| city | VARCHAR |
| click_date | DATE |
| is_within_campaign_dates | BOOLEAN |
| analysis_week | INTEGER |
| week_start_date | DATE |

## analytics.fct_ad_impressions

- **Description:** Served and viewable advertising impressions.
- **Grain:** One row per campaign per date
- **Primary key:** campaign_id, date
- **Row count:** 30,821

| Column | Data type |
|---|---|
| campaign_id | VARCHAR |
| date | DATE |
| impressions | BIGINT |
| viewable_impressions | BIGINT |
| restaurant_id | VARCHAR |
| city | VARCHAR |
| is_within_campaign_dates | BOOLEAN |
| analysis_week | INTEGER |
| week_start_date | DATE |

## analytics.fct_sessions

- **Description:** Platform traffic and application usage.
- **Grain:** One row per city, date, platform and app version
- **Primary key:** city, date, platform, app_version
- **Row count:** 4,920

| Column | Data type |
|---|---|
| city | VARCHAR |
| date | DATE |
| platform | VARCHAR |
| app_version | VARCHAR |
| sessions | BIGINT |
| analysis_week | INTEGER |
| week_start_date | DATE |

## analytics.fct_attribution

- **Description:** 24-hour last-click advertising attribution.
- **Grain:** One row per attributed delivered order
- **Primary key:** order_id
- **Row count:** 42,014

| Column | Data type |
|---|---|
| order_id | VARCHAR |
| click_id | VARCHAR |
| customer_id | VARCHAR |
| restaurant_id | VARCHAR |
| campaign_id | VARCHAR |
| city | VARCHAR |
| click_ts | TIMESTAMP |
| order_ts | TIMESTAMP |
| click_date | DATE |
| order_date | DATE |
| analysis_week | INTEGER |
| gmv_inr | DOUBLE |
| net_item_value_inr | DOUBLE |
| click_cost_inr | DOUBLE |
| minutes_to_order | DOUBLE |
