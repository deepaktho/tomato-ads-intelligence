
from pathlib import Path
import json
import re
import ast
import duckdb
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]

NOTEBOOK_PATH = (
    ROOT_DIR / "notebooks" / "03_business_questions.ipynb"
)

DB_PATH = (
    ROOT_DIR / "data" / "processed" / "tomato.duckdb"
)

REPORTS_DIR = ROOT_DIR / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

QUESTIONS = {
    1: "What was total GMV over the six months?",
    2: "How many restaurants ran Boost at least once?",
    3: "What is the overall CTR of Boost?",
    4: "What share of Boost clicks led to an order?",
    5: "What was total ad spend?",
    6: "What is the ROAS of Boost the way sales measures it?",
    7: "Which city has the highest CTR?",
    8: "Which cuisine converts clicks to orders best?",
    9: "After launch, is the average order value different at restaurants that ran Boost?",
    10: "Which week had the lowest GMV in Kolkata, and by how much did it fall?",
    11: "What share of orders were cancelled, and what share failed at payment?",
    12: "Which restaurant spent the most on Boost, and how much?",
    13: "What share of all ad spend comes from the top 10% of advertisers?",
    14: "How did all-India GMV change in week 21 compared with week 20?",
    15: "How many distinct customers clicked an ad and then ordered from that restaurant?"
}

ASSUMPTIONS = {
    1: "Delivered item value before discounts, excluding delivery fees.",
    2: "Restaurants with at least one recorded campaign.",
    3: "Eligible clicks divided by eligible served impressions.",
    4: "Distinct converted clicks divided by eligible clicks; 24-hour last-click attribution.",
    5: "Includes all recorded click costs, including pre-campaign activity.",
    6: "Attributed GMV divided by eligible campaign spend; not incremental ROAS.",
    7: "City-level eligible clicks divided by eligible served impressions.",
    8: "Attributed delivered orders divided by eligible clicks, grouped by cuisine.",
    9: "Delivered orders after official city launch; ever-boosted versus never-boosted restaurants. Descriptive comparison.",
    10: "Lowest Kolkata GMV week; decline relative to immediately preceding week.",
    11: "Denominator includes all deduplicated order attempts.",
    12: "All recorded advertising click costs grouped by restaurant.",
    13: "Top 10 percent of spending advertisers, rounded up using CEIL.",
    14: "Week 21 versus week 20, using Monday-based analysis weeks.",
    15: "Distinct customers with a delivered order attributed to an eligible same-restaurant click within 24 hours."
}


# 1. Read the notebook

with open(NOTEBOOK_PATH, "r", encoding="utf-8") as file:
    notebook = json.load(file)

print("Notebook loaded successfully")


# 2. Extract labelled SQL queries

queries = {}

for cell in notebook["cells"]:

    if cell["cell_type"] != "code":
        continue

    source = "".join(cell["source"])

    label = re.match(
        r"^\s*#\s*Q(\d+)\s*$",
        source.splitlines()[0] if source.splitlines() else ""
    )

    if not label:
        continue

    question_id = int(label.group(1))

    assert question_id not in queries, (
        f"Duplicate label: Q{question_id}"
    )

    tree = ast.parse(source)

    sql_calls = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "query"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str)
    ]

    assert len(sql_calls) == 1, (
        f"Q{question_id}: Expected exactly one SQL query"
    )

    queries[question_id] = (
        sql_calls[0].args[0].value.strip()
    )

    print(f"Q{question_id}: SQL extracted")


# 3. Validate completeness

expected_ids = set(range(1, 16))
actual_ids = set(queries)

assert actual_ids == expected_ids, (
    f"Missing questions: {expected_ids - actual_ids}; "
    f"Unexpected questions: {actual_ids - expected_ids}"
)

print("\nAll 15 SQL queries extracted successfully")


# 4. Format headline answers

def format_answer(qid, result):

    row = result.iloc[0]

    if qid == 1:
        return f"INR {row['total_gmv_inr']:,.2f}"

    if qid == 2:
        return f"{int(row['boosted_restaurants']):,} restaurants"

    if qid == 3:
        return f"{row['ctr_pct']:.4f}%"

    if qid == 4:
        return f"{row['click_conversion_pct']:.4f}%"

    if qid == 5:
        return f"INR {row['total_ad_spend']:,.2f}"

    if qid == 6:
        return f"{row['attributed_roas']:.4f}x"

    if qid == 7:
        return f"{row['city']} - {row['ctr_pct']:.4f}%"

    if qid == 8:
        return (
            f"{row['cuisine']} - "
            f"{row['order_conversion_pct']:.4f}%"
        )

    if qid == 9:

        aov = result.set_index("restaurant_group")["aov"]

        return (
            f"Boosted: INR {aov['Boosted']:,.2f}; "
            f"Non-Boosted: INR {aov['Non-Boosted']:,.2f}"
        )

    if qid == 10:
        return (
            f"Week {int(row['analysis_week'])}; "
            f"GMV change: INR {row['gmv_change_inr']:,.2f} "
            f"({row['gmv_change_pct']:.2f}%)"
        )

    if qid == 11:
        return (
            f"Cancelled: {row['cancellation_pct']:.4f}%; "
            f"Payment failed: {row['payment_failure_pct']:.4f}%"
        )

    if qid == 12:
        return (
            f"{row['restaurant_name']} "
            f"({row['restaurant_id']}) - "
            f"INR {row['total_ad_spend']:,.2f}"
        )

    if qid == 13:
        return f"{row['spend_concentration_pct']:.4f}%"

    if qid == 14:
        return (
            f"INR {row['gmv_change_inr']:+,.2f} "
            f"({row['gmv_change_pct']:+.4f}%)"
        )

    if qid == 15:
        return f"{int(row['converted_customers']):,} customers"

    raise ValueError(f"Unknown question: {qid}")


# 5. Execute all SQL queries

records = []

print("\nEXECUTING BUSINESS QUESTIONS")
print("-" * 60)

with duckdb.connect(str(DB_PATH), read_only=True) as con:

    for qid in sorted(queries):

        sql = queries[qid]

        result = con.execute(sql).df()

        assert not result.empty, (
            f"Q{qid}: Empty query result"
        )

        answer = format_answer(qid, result)

        records.append({
            "question_id": f"Q{qid}",
            "question": QUESTIONS[qid],
            "answer": answer,
            "assumptions": ASSUMPTIONS[qid],
            "sql": sql,
            "query_result": result.to_json(
                orient="records",
                date_format="iso"
            )
        })

        print(f"Q{qid}: {answer}")


# 6. Export CSV answer table

answers = pd.DataFrame(records)

csv_path = REPORTS_DIR / "business_answers.csv"

answers.to_csv(
    csv_path,
    index=False,
    encoding="utf-8-sig"
)

print(f"\nCSV generated: {csv_path}")


# 7. Export Markdown report

lines = [
    "# Tomato Ads - Business Questions",
    "",
    "## Summary of Answers",
    "",
    "| ID | Question | Answer |",
    "|---|---|---|"
]

for record in records:

    lines.append(
        f"| {record['question_id']} "
        f"| {record['question']} "
        f"| {record['answer']} |"
    )

lines.extend([
    "",
    "## Detailed Answers and SQL",
    ""
])

for record in records:

    lines.extend([
        f"### {record['question_id']}. {record['question']}",
        "",
        f"**Answer:** {record['answer']}",
        "",
        f"**Assumptions:** {record['assumptions']}",
        "",
        "**Executed SQL:**",
        "",
        "```sql",
        record["sql"],
        "```",
        "",
        "**Complete query result:**",
        "",
        "```json",
        json.dumps(
            json.loads(record["query_result"]),
            indent=2,
            ensure_ascii=False
        ),
        "```",
        "",
        "---",
        ""
    ])

md_path = REPORTS_DIR / "business_answers.md"

md_path.write_text(
    "\n".join(lines),
    encoding="utf-8"
)

print(f"Markdown generated: {md_path}")

print("\nFINAL SUMMARY")
print("-" * 60)
print(f"Questions extracted: {len(queries)}")
print(f"Questions answered: {len(records)}")
print("Business answer generation completed successfully")
