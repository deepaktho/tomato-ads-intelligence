
from pathlib import Path
import duckdb

ROOT_DIR = Path(__file__).resolve().parents[1]

DB_PATH = ROOT_DIR / "data" / "processed" / "tomato.duckdb"

DOCS_DIR = ROOT_DIR / "docs"
DOCS_DIR.mkdir(exist_ok=True)

con = duckdb.connect(str(DB_PATH), read_only=True)

TABLE_METADATA = {
    "dim_restaurants": (
        "One row per restaurant",
        "restaurant_id",
        "Restaurant attributes and advertising history."
    ),
    "dim_campaigns": (
        "One row per campaign",
        "campaign_id",
        "Campaign configuration, dates and bidding details."
    ),
    "dim_city_calendar": (
        "One row per city per date",
        "city, date",
        "Calendar, weather and festival information."
    ),
    "fct_orders": (
        "One row per unique order attempt",
        "order_id",
        "Order transactions, outcomes and realized GMV."
    ),
    "fct_ad_clicks": (
        "One row per advertising click",
        "click_id",
        "Advertising clicks, costs and campaign eligibility."
    ),
    "fct_ad_impressions": (
        "One row per campaign per date",
        "campaign_id, date",
        "Served and viewable advertising impressions."
    ),
    "fct_sessions": (
        "One row per city, date, platform and app version",
        "city, date, platform, app_version",
        "Platform traffic and application usage."
    ),
    "fct_attribution": (
        "One row per attributed delivered order",
        "order_id",
        "24-hour last-click advertising attribution."
    )
}

lines = [
    "# Tomato Ads — Data Dictionary",
    "",
    "## Data architecture",
    "",
    "Raw CSVs → Raw tables → Staging → Analytics",
    "",
    "The analytics schema is the primary consumption "
    "layer for dashboards and the AI analyst.",
    ""
]

for table, metadata in TABLE_METADATA.items():

    grain, primary_key, description = metadata

    row_count = con.execute(f"""
        SELECT COUNT(*)
        FROM analytics.{table}
    """).fetchone()[0]

    columns = con.execute("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'analytics'
          AND table_name = ?
        ORDER BY ordinal_position
    """, [table]).fetchall()

    lines.extend([
        f"## analytics.{table}",
        "",
        f"- **Description:** {description}",
        f"- **Grain:** {grain}",
        f"- **Primary key:** {primary_key}",
        f"- **Row count:** {row_count:,}",
        "",
        "| Column | Data type |",
        "|---|---|"
    ])

    for column_name, data_type in columns:
        lines.append(
            f"| {column_name} | {data_type} |"
        )

    lines.append("")

output_path = DOCS_DIR / "data_dictionary.md"

output_path.write_text(
    "\n".join(lines),
    encoding="utf-8"
)

con.close()

print(f"Data dictionary generated: {output_path}")
print(f"Tables documented: {len(TABLE_METADATA)}")
