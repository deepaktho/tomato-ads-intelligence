# Tomato Ads - Business Questions

## Summary of Answers

| ID | Question | Answer |
|---|---|---|
| Q1 | What was total GMV over the six months? | INR 440,228,493.00 |
| Q2 | How many restaurants ran Boost at least once? | 411 restaurants |
| Q3 | What is the overall CTR of Boost? | 2.2937% |
| Q4 | What share of Boost clicks led to an order? | 5.2191% |
| Q5 | What was total ad spend? | INR 7,774,394.02 |
| Q6 | What is the ROAS of Boost the way sales measures it? | 3.1138x |
| Q7 | Which city has the highest CTR? | Ahmedabad - 3.3280% |
| Q8 | Which cuisine converts clicks to orders best? | Pizza - 5.9425% |
| Q9 | After launch, is the average order value different at restaurants that ran Boost? | Boosted: INR 573.55; Non-Boosted: INR 573.92 |
| Q10 | Which week had the lowest GMV in Kolkata, and by how much did it fall? | Week 21; GMV change: INR -396,176.00 (-20.91%) |
| Q11 | What share of orders were cancelled, and what share failed at payment? | Cancelled: 3.9486%; Payment failed: 1.5888% |
| Q12 | Which restaurant spent the most on Boost, and how much? | Che Street Food Kitchen 93 (RCHE093) - INR 40,783.67 |
| Q13 | What share of all ad spend comes from the top 10% of advertisers? | 19.2562% |
| Q14 | How did all-India GMV change in week 21 compared with week 20? | INR +114,736.00 (+0.6652%) |
| Q15 | How many distinct customers clicked an ad and then ordered from that restaurant? | 34,360 customers |

## Detailed Answers and SQL

### Q1. What was total GMV over the six months?

**Answer:** INR 440,228,493.00

**Assumptions:** Delivered item value before discounts, excluding delivery fees.

**Executed SQL:**

```sql
SELECT
        ROUND(SUM(gmv_inr), 2) AS total_gmv_inr,
        ROUND(SUM(gmv_inr) / 10000000, 2)
            AS total_gmv_crore
    FROM analytics.fct_orders
```

**Complete query result:**

```json
[
  {
    "total_gmv_inr": 440228493.0,
    "total_gmv_crore": 44.02
  }
]
```

---

### Q2. How many restaurants ran Boost at least once?

**Answer:** 411 restaurants

**Assumptions:** Restaurants with at least one recorded campaign.

**Executed SQL:**

```sql
SELECT
        COUNT(*) AS total_restaurants,

        COUNT(*) FILTER (
            WHERE ever_boosted
        ) AS boosted_restaurants,

        ROUND(
            100.0 * COUNT(*) FILTER (
                WHERE ever_boosted
            ) / COUNT(*), 2
        ) AS adoption_pct

    FROM analytics.dim_restaurants
```

**Complete query result:**

```json
[
  {
    "total_restaurants": 1080,
    "boosted_restaurants": 411,
    "adoption_pct": 38.06
  }
]
```

---

### Q3. What is the overall CTR of Boost?

**Answer:** 2.2937%

**Assumptions:** Eligible clicks divided by eligible served impressions.

**Executed SQL:**

```sql
WITH clicks AS (
        SELECT COUNT(*) AS total_clicks
        FROM analytics.fct_ad_clicks
        WHERE is_within_campaign_dates
    ),

    impressions AS (
        SELECT SUM(impressions) AS total_impressions
        FROM analytics.fct_ad_impressions
        WHERE is_within_campaign_dates
    )

    SELECT
        total_clicks,
        total_impressions,

        ROUND(
            100.0 * total_clicks /
            NULLIF(total_impressions, 0), 4
        ) AS ctr_pct

    FROM clicks
    CROSS JOIN impressions
```

**Complete query result:**

```json
[
  {
    "total_clicks": 804508,
    "total_impressions": 35075238.0,
    "ctr_pct": 2.2937
  }
]
```

---

### Q4. What share of Boost clicks led to an order?

**Answer:** 5.2191%

**Assumptions:** Distinct converted clicks divided by eligible clicks; 24-hour last-click attribution.

**Executed SQL:**

```sql
WITH clicks AS (
        SELECT COUNT(*) AS total_clicks
        FROM analytics.fct_ad_clicks
        WHERE is_within_campaign_dates
    ),

    attribution AS (
        SELECT
            COUNT(DISTINCT click_id) AS converted_clicks,
            COUNT(*) AS attributed_orders
        FROM analytics.fct_attribution
    )

    SELECT
        total_clicks,
        converted_clicks,
        attributed_orders,

        ROUND(
            100.0 * converted_clicks /
            NULLIF(total_clicks, 0), 4
        ) AS click_conversion_pct,

        ROUND(
            100.0 * attributed_orders /
            NULLIF(total_clicks, 0), 4
        ) AS order_conversion_pct

    FROM clicks
    CROSS JOIN attribution
```

**Complete query result:**

```json
[
  {
    "total_clicks": 804508,
    "converted_clicks": 41988,
    "attributed_orders": 42014,
    "click_conversion_pct": 5.2191,
    "order_conversion_pct": 5.2223
  }
]
```

---

### Q5. What was total ad spend?

**Answer:** INR 7,774,394.02

**Assumptions:** Includes all recorded click costs, including pre-campaign activity.

**Executed SQL:**

```sql
SELECT
        ROUND(SUM(cost_inr), 2)
            AS total_ad_spend,

        ROUND(
            SUM(cost_inr) FILTER (
                WHERE is_within_campaign_dates
            ), 2
        ) AS eligible_ad_spend,

        ROUND(
            SUM(cost_inr) FILTER (
                WHERE NOT is_within_campaign_dates
            ), 2
        ) AS outside_campaign_spend,

        ROUND(SUM(cost_inr) / 100000, 2)
            AS total_spend_lakh

    FROM analytics.fct_ad_clicks
```

**Complete query result:**

```json
[
  {
    "total_ad_spend": 7774394.02,
    "eligible_ad_spend": 7770833.48,
    "outside_campaign_spend": 3560.54,
    "total_spend_lakh": 77.74
  }
]
```

---

### Q6. What is the ROAS of Boost the way sales measures it?

**Answer:** 3.1138x

**Assumptions:** Attributed GMV divided by eligible campaign spend; not incremental ROAS.

**Executed SQL:**

```sql
WITH spend AS (
        SELECT
            SUM(cost_inr) AS total_ad_spend,

            SUM(cost_inr) FILTER (
                WHERE is_within_campaign_dates
            ) AS eligible_ad_spend

        FROM analytics.fct_ad_clicks
    ),

    attribution AS (
        SELECT
            SUM(gmv_inr) AS attributed_gmv
        FROM analytics.fct_attribution
    )

    SELECT
        ROUND(attributed_gmv, 2)
            AS attributed_gmv,

        ROUND(eligible_ad_spend, 2)
            AS eligible_ad_spend,

        ROUND(
            attributed_gmv /
            NULLIF(eligible_ad_spend, 0), 4
        ) AS attributed_roas,

        ROUND(
            attributed_gmv /
            NULLIF(total_ad_spend, 0), 4
        ) AS roas_all_spend

    FROM spend
    CROSS JOIN attribution
```

**Complete query result:**

```json
[
  {
    "attributed_gmv": 24197007.0,
    "eligible_ad_spend": 7770833.48,
    "attributed_roas": 3.1138,
    "roas_all_spend": 3.1124
  }
]
```

---

### Q7. Which city has the highest CTR?

**Answer:** Ahmedabad - 3.3280%

**Assumptions:** City-level eligible clicks divided by eligible served impressions.

**Executed SQL:**

```sql
WITH clicks AS (
        SELECT
            city,
            COUNT(*) AS total_clicks
        FROM analytics.fct_ad_clicks
        WHERE is_within_campaign_dates
        GROUP BY city
    ),

    impressions AS (
        SELECT
            city,
            SUM(impressions) AS total_impressions
        FROM analytics.fct_ad_impressions
        WHERE is_within_campaign_dates
        GROUP BY city
    )

    SELECT
        i.city,
        COALESCE(c.total_clicks, 0) AS total_clicks,
        i.total_impressions,

        ROUND(
            100.0 * COALESCE(c.total_clicks, 0) /
            NULLIF(i.total_impressions, 0), 4
        ) AS ctr_pct

    FROM impressions i
    LEFT JOIN clicks c
        ON i.city = c.city

    ORDER BY ctr_pct DESC NULLS LAST
```

**Complete query result:**

```json
[
  {
    "city": "Ahmedabad",
    "total_clicks": 73874,
    "total_impressions": 2219772.0,
    "ctr_pct": 3.328
  },
  {
    "city": "Mumbai",
    "total_clicks": 73773,
    "total_impressions": 2632447.0,
    "ctr_pct": 2.8024
  },
  {
    "city": "Chennai",
    "total_clicks": 118847,
    "total_impressions": 4366092.0,
    "ctr_pct": 2.722
  },
  {
    "city": "Kolkata",
    "total_clicks": 62852,
    "total_impressions": 2383042.0,
    "ctr_pct": 2.6375
  },
  {
    "city": "Hyderabad",
    "total_clicks": 110381,
    "total_impressions": 4856349.0,
    "ctr_pct": 2.2729
  },
  {
    "city": "Jaipur",
    "total_clicks": 81360,
    "total_impressions": 3610625.0,
    "ctr_pct": 2.2533
  },
  {
    "city": "Pune",
    "total_clicks": 103368,
    "total_impressions": 5288011.0,
    "ctr_pct": 1.9548
  },
  {
    "city": "Bengaluru",
    "total_clicks": 112837,
    "total_impressions": 6034239.0,
    "ctr_pct": 1.8699
  },
  {
    "city": "Delhi",
    "total_clicks": 67216,
    "total_impressions": 3684661.0,
    "ctr_pct": 1.8242
  }
]
```

---

### Q8. Which cuisine converts clicks to orders best?

**Answer:** Pizza - 5.9425%

**Assumptions:** Attributed delivered orders divided by eligible clicks, grouped by cuisine.

**Executed SQL:**

```sql
WITH clicks AS (
        SELECT
            r.cuisine,
            COUNT(*) AS total_clicks

        FROM analytics.fct_ad_clicks k

        JOIN analytics.dim_restaurants r
            ON k.restaurant_id = r.restaurant_id

        WHERE k.is_within_campaign_dates
        GROUP BY r.cuisine
    ),

    attribution AS (
        SELECT
            r.cuisine,
            COUNT(*) AS attributed_orders,
            COUNT(DISTINCT a.click_id) AS converted_clicks

        FROM analytics.fct_attribution a

        JOIN analytics.dim_restaurants r
            ON a.restaurant_id = r.restaurant_id

        GROUP BY r.cuisine
    )

    SELECT
        c.cuisine,
        c.total_clicks,
        COALESCE(a.attributed_orders, 0) AS attributed_orders,
        COALESCE(a.converted_clicks, 0) AS converted_clicks,

        ROUND(
            100.0 * COALESCE(a.attributed_orders, 0) /
            NULLIF(c.total_clicks, 0), 4
        ) AS order_conversion_pct,

        ROUND(
            100.0 * COALESCE(a.converted_clicks, 0) /
            NULLIF(c.total_clicks, 0), 4
        ) AS click_conversion_pct

    FROM clicks c

    LEFT JOIN attribution a
        ON c.cuisine = a.cuisine

    ORDER BY order_conversion_pct DESC NULLS LAST
```

**Complete query result:**

```json
[
  {
    "cuisine": "Pizza",
    "total_clicks": 106470,
    "attributed_orders": 6327,
    "converted_clicks": 6319,
    "order_conversion_pct": 5.9425,
    "click_conversion_pct": 5.935
  },
  {
    "cuisine": "Street Food",
    "total_clicks": 106354,
    "attributed_orders": 6089,
    "converted_clicks": 6084,
    "order_conversion_pct": 5.7252,
    "click_conversion_pct": 5.7205
  },
  {
    "cuisine": "Chinese",
    "total_clicks": 89521,
    "attributed_orders": 4744,
    "converted_clicks": 4741,
    "order_conversion_pct": 5.2993,
    "click_conversion_pct": 5.296
  },
  {
    "cuisine": "Healthy",
    "total_clicks": 108343,
    "attributed_orders": 5648,
    "converted_clicks": 5647,
    "order_conversion_pct": 5.2131,
    "click_conversion_pct": 5.2122
  },
  {
    "cuisine": "South Indian",
    "total_clicks": 76566,
    "attributed_orders": 3979,
    "converted_clicks": 3978,
    "order_conversion_pct": 5.1968,
    "click_conversion_pct": 5.1955
  },
  {
    "cuisine": "Desserts",
    "total_clicks": 98307,
    "attributed_orders": 4939,
    "converted_clicks": 4935,
    "order_conversion_pct": 5.0241,
    "click_conversion_pct": 5.02
  },
  {
    "cuisine": "North Indian",
    "total_clicks": 113846,
    "attributed_orders": 5512,
    "converted_clicks": 5508,
    "order_conversion_pct": 4.8416,
    "click_conversion_pct": 4.8381
  },
  {
    "cuisine": "Biryani",
    "total_clicks": 105101,
    "attributed_orders": 4776,
    "converted_clicks": 4776,
    "order_conversion_pct": 4.5442,
    "click_conversion_pct": 4.5442
  }
]
```

---

### Q9. After launch, is the average order value different at restaurants that ran Boost?

**Answer:** Boosted: INR 573.55; Non-Boosted: INR 573.92

**Assumptions:** Delivered orders after official city launch; ever-boosted versus never-boosted restaurants. Descriptive comparison.

**Executed SQL:**

```sql
WITH post_launch_orders AS (
        SELECT
            o.order_id,
            o.gmv_inr,
            r.ever_boosted,

            CASE
                WHEN o.city IN (
                    'Bengaluru',
                    'Hyderabad',
                    'Pune',
                    'Chennai'
                )
                THEN DATE '2026-06-01'

                ELSE DATE '2026-07-27'
            END AS launch_date,

            o.order_date

        FROM analytics.fct_orders o

        JOIN analytics.dim_restaurants r
            ON o.restaurant_id = r.restaurant_id

        WHERE o.is_delivered
    )

    SELECT
        CASE
            WHEN ever_boosted
            THEN 'Boosted'
            ELSE 'Non-Boosted'
        END AS restaurant_group,

        COUNT(*) AS delivered_orders,

        ROUND(SUM(gmv_inr), 2) AS total_gmv,

        ROUND(AVG(gmv_inr), 2) AS aov

    FROM post_launch_orders

    WHERE order_date >= launch_date

    GROUP BY ever_boosted

    ORDER BY ever_boosted DESC
```

**Complete query result:**

```json
[
  {
    "restaurant_group": "Boosted",
    "delivered_orders": 182889,
    "total_gmv": 104896848.0,
    "aov": 573.55
  },
  {
    "restaurant_group": "Non-Boosted",
    "delivered_orders": 224917,
    "total_gmv": 129083518.0,
    "aov": 573.92
  }
]
```

---

### Q10. Which week had the lowest GMV in Kolkata, and by how much did it fall?

**Answer:** Week 21; GMV change: INR -396,176.00 (-20.91%)

**Assumptions:** Lowest Kolkata GMV week; decline relative to immediately preceding week.

**Executed SQL:**

```sql
WITH weekly_gmv AS (
        SELECT
            analysis_week,
            week_start_date,
            SUM(gmv_inr) AS gmv

        FROM analytics.fct_orders

        WHERE city = 'Kolkata'

        GROUP BY
            analysis_week,
            week_start_date
    ),

    previous_week AS (
        SELECT
            *,
            LAG(gmv) OVER (
                ORDER BY analysis_week
            ) AS previous_week_gmv

        FROM weekly_gmv
    )

    SELECT
        analysis_week,
        week_start_date,

        ROUND(gmv, 2) AS gmv,

        ROUND(previous_week_gmv, 2)
            AS previous_week_gmv,

        ROUND(gmv - previous_week_gmv, 2)
            AS gmv_change_inr,

        ROUND(
            100.0 * (gmv - previous_week_gmv) /
            NULLIF(previous_week_gmv, 0), 2
        ) AS gmv_change_pct

    FROM previous_week

    ORDER BY gmv ASC

    LIMIT 1
```

**Complete query result:**

```json
[
  {
    "analysis_week": 21,
    "week_start_date": "2026-08-24T00:00:00.000",
    "gmv": 1498844.0,
    "previous_week_gmv": 1895020.0,
    "gmv_change_inr": -396176.0,
    "gmv_change_pct": -20.91
  }
]
```

---

### Q11. What share of orders were cancelled, and what share failed at payment?

**Answer:** Cancelled: 3.9486%; Payment failed: 1.5888%

**Assumptions:** Denominator includes all deduplicated order attempts.

**Executed SQL:**

```sql
SELECT
        COUNT(*) AS total_order_attempts,

        COUNT(*) FILTER (
            WHERE is_delivered
        ) AS delivered_orders,

        COUNT(*) FILTER (
            WHERE is_cancelled
        ) AS cancelled_orders,

        COUNT(*) FILTER (
            WHERE is_payment_failed
        ) AS payment_failed_orders,

        ROUND(
            100.0 * COUNT(*) FILTER (
                WHERE is_delivered
            ) / COUNT(*), 4
        ) AS delivery_success_pct,

        ROUND(
            100.0 * COUNT(*) FILTER (
                WHERE is_cancelled
            ) / COUNT(*), 4
        ) AS cancellation_pct,

        ROUND(
            100.0 * COUNT(*) FILTER (
                WHERE is_payment_failed
            ) / COUNT(*), 4
        ) AS payment_failure_pct

    FROM analytics.fct_orders
```

**Complete query result:**

```json
[
  {
    "total_order_attempts": 811935,
    "delivered_orders": 766975,
    "cancelled_orders": 32060,
    "payment_failed_orders": 12900,
    "delivery_success_pct": 94.4626,
    "cancellation_pct": 3.9486,
    "payment_failure_pct": 1.5888
  }
]
```

---

### Q12. Which restaurant spent the most on Boost, and how much?

**Answer:** Che Street Food Kitchen 93 (RCHE093) - INR 40,783.67

**Assumptions:** All recorded advertising click costs grouped by restaurant.

**Executed SQL:**

```sql
SELECT
        r.restaurant_id,
        r.name AS restaurant_name,
        r.city,
        r.cuisine,

        COUNT(*) AS total_clicks,

        ROUND(SUM(k.cost_inr), 2) AS total_ad_spend

    FROM analytics.fct_ad_clicks k

    JOIN analytics.dim_restaurants r
        ON k.restaurant_id = r.restaurant_id

    GROUP BY
        r.restaurant_id,
        r.name,
        r.city,
        r.cuisine

    ORDER BY total_ad_spend DESC, r.restaurant_id

    LIMIT 10
```

**Complete query result:**

```json
[
  {
    "restaurant_id": "RCHE093",
    "restaurant_name": "Che Street Food Kitchen 93",
    "city": "Chennai",
    "cuisine": "Street Food",
    "total_clicks": 3345,
    "total_ad_spend": 40783.67
  },
  {
    "restaurant_id": "RBEN091",
    "restaurant_name": "Ben South Indian Kitchen 91",
    "city": "Bengaluru",
    "cuisine": "South Indian",
    "total_clicks": 3405,
    "total_ad_spend": 39767.56
  },
  {
    "restaurant_id": "RCHE101",
    "restaurant_name": "Che North Indian Kitchen 101",
    "city": "Chennai",
    "cuisine": "North Indian",
    "total_clicks": 3095,
    "total_ad_spend": 39553.13
  },
  {
    "restaurant_id": "RBEN092",
    "restaurant_name": "Ben Pizza Kitchen 92",
    "city": "Bengaluru",
    "cuisine": "Pizza",
    "total_clicks": 3059,
    "total_ad_spend": 39118.87
  },
  {
    "restaurant_id": "RHYD079",
    "restaurant_name": "Hyd Pizza Kitchen 79",
    "city": "Hyderabad",
    "cuisine": "Pizza",
    "total_clicks": 3342,
    "total_ad_spend": 39071.56
  },
  {
    "restaurant_id": "RCHE097",
    "restaurant_name": "Che North Indian Kitchen 97",
    "city": "Chennai",
    "cuisine": "North Indian",
    "total_clicks": 3118,
    "total_ad_spend": 38773.25
  },
  {
    "restaurant_id": "RCHE091",
    "restaurant_name": "Che Desserts Kitchen 91",
    "city": "Chennai",
    "cuisine": "Desserts",
    "total_clicks": 3134,
    "total_ad_spend": 38695.03
  },
  {
    "restaurant_id": "RCHE011",
    "restaurant_name": "Che Pizza Kitchen 11",
    "city": "Chennai",
    "cuisine": "Pizza",
    "total_clicks": 3182,
    "total_ad_spend": 38095.59
  },
  {
    "restaurant_id": "RCHE075",
    "restaurant_name": "Che Healthy Kitchen 75",
    "city": "Chennai",
    "cuisine": "Healthy",
    "total_clicks": 3274,
    "total_ad_spend": 37524.58
  },
  {
    "restaurant_id": "RBEN003",
    "restaurant_name": "Ben North Indian Kitchen 3",
    "city": "Bengaluru",
    "cuisine": "North Indian",
    "total_clicks": 2914,
    "total_ad_spend": 37275.08
  }
]
```

---

### Q13. What share of all ad spend comes from the top 10% of advertisers?

**Answer:** 19.2562%

**Assumptions:** Top 10 percent of spending advertisers, rounded up using CEIL.

**Executed SQL:**

```sql
WITH restaurant_spend AS (
        SELECT
            restaurant_id,
            SUM(cost_inr) AS ad_spend

        FROM analytics.fct_ad_clicks

        GROUP BY restaurant_id
    ),

    ranked AS (
        SELECT
            *,

            ROW_NUMBER() OVER (
                ORDER BY ad_spend DESC, restaurant_id
            ) AS spend_rank,

            COUNT(*) OVER () AS total_advertisers

        FROM restaurant_spend
    )

    SELECT
        MAX(total_advertisers) AS total_advertisers,

        COUNT(*) FILTER (
            WHERE spend_rank <= CEIL(total_advertisers * 0.10)
        ) AS top_advertiser_count,

        ROUND(SUM(ad_spend), 2) AS total_ad_spend,

        ROUND(
            SUM(ad_spend) FILTER (
                WHERE spend_rank <= CEIL(total_advertisers * 0.10)
            ), 2
        ) AS top_10_pct_spend,

        ROUND(
            100.0 * SUM(ad_spend) FILTER (
                WHERE spend_rank <= CEIL(total_advertisers * 0.10)
            ) / NULLIF(SUM(ad_spend), 0), 4
        ) AS spend_concentration_pct

    FROM ranked
```

**Complete query result:**

```json
[
  {
    "total_advertisers": 411,
    "top_advertiser_count": 42,
    "total_ad_spend": 7774394.02,
    "top_10_pct_spend": 1497052.76,
    "spend_concentration_pct": 19.2562
  }
]
```

---

### Q14. How did all-India GMV change in week 21 compared with week 20?

**Answer:** INR +114,736.00 (+0.6652%)

**Assumptions:** Week 21 versus week 20, using Monday-based analysis weeks.

**Executed SQL:**

```sql
WITH weekly_gmv AS (
        SELECT
            analysis_week,
            SUM(gmv_inr) AS gmv

        FROM analytics.fct_orders

        WHERE analysis_week IN (20, 21)

        GROUP BY analysis_week
    ),

    comparison AS (
        SELECT
            SUM(gmv) FILTER (
                WHERE analysis_week = 20
            ) AS week_20_gmv,

            SUM(gmv) FILTER (
                WHERE analysis_week = 21
            ) AS week_21_gmv

        FROM weekly_gmv
    )

    SELECT
        ROUND(week_20_gmv, 2) AS week_20_gmv,
        ROUND(week_21_gmv, 2) AS week_21_gmv,

        ROUND(
            week_21_gmv - week_20_gmv, 2
        ) AS gmv_change_inr,

        ROUND(
            100.0 * (week_21_gmv - week_20_gmv) /
            NULLIF(week_20_gmv, 0), 4
        ) AS gmv_change_pct

    FROM comparison
```

**Complete query result:**

```json
[
  {
    "week_20_gmv": 17249386.0,
    "week_21_gmv": 17364122.0,
    "gmv_change_inr": 114736.0,
    "gmv_change_pct": 0.6652
  }
]
```

---

### Q15. How many distinct customers clicked an ad and then ordered from that restaurant?

**Answer:** 34,360 customers

**Assumptions:** Distinct customers with a delivered order attributed to an eligible same-restaurant click within 24 hours.

**Executed SQL:**

```sql
SELECT
        COUNT(DISTINCT customer_id)
            AS converted_customers

    FROM analytics.fct_attribution
```

**Complete query result:**

```json
[
  {
    "converted_customers": 34360
  }
]
```

---
