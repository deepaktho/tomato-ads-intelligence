import sys
import time
import math
import json

from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))

from ai_analyst.engine import ask_question
from evaluation_questions import EVALUATION_QUESTIONS


def numeric_match(actual, expected):

    if isinstance(actual, bool):
        return False

    try:

        return math.isclose(
            float(actual),
            float(expected),
            rel_tol=0.0001,
            abs_tol=0.000001
        )

    except (TypeError, ValueError):

        return False


def evaluate_answer(test, result):

    expected = test["expected"]
    actual = result.get("value")
    test_type = test["type"]

    if test_type == "action":

        return (
            result.get("action") == expected
            and not result.get("sql")
            and actual is None
        )

    if result.get("action") != "query":
        return False

    if not result.get("sql"):
        return False

    if test_type == "number":

        return numeric_match(actual, expected)

    if test_type == "ratio":

        return (
            numeric_match(actual, expected)
            or numeric_match(actual, expected * 100)
        )

    if test_type == "text":

        return (
            str(actual).strip().casefold()
            == str(expected).strip().casefold()
        )

    if test_type == "weekly_trend":

        df = pd.DataFrame(result.get("data", []))

        if len(df) != expected:
            return False

        if result.get("value") is not None:
            return False

        if result.get("chart_type") != "line":
            return False

        week_columns = [
            col for col in df.columns
            if col in {"analysis_week", "week"}
        ]

        if not week_columns:
            return False

        week_column = week_columns[0]

        if set(df[week_column]) != set(range(1, 27)):
            return False

        metric_columns = [
            col for col in df.columns
            if col != week_column
            and "gmv" in col.lower()
        ]

        if not metric_columns:
            return False

        total = df[metric_columns[0]].sum()

        return numeric_match(
            total,
            test["expected_total"]
        )

    return False


results = []

evaluation_start = time.perf_counter()


for i, test in enumerate(EVALUATION_QUESTIONS, start=1):

    print("\n" + "=" * 70)

    print(
        f"{i}/{len(EVALUATION_QUESTIONS)} "
        f"| {test['id']}"
    )

    print(test["question"])

    start = time.perf_counter()

    result = ask_question(test["question"])

    elapsed = time.perf_counter() - start

    passed = evaluate_answer(test, result)

    record = {
        "id": test["id"],
        "category": test["category"],
        "question": test["question"],
        "expected": test["expected"],
        "actual_value": result.get("value"),
        "actual_action": result.get("action"),
        "answer": result.get("answer"),
        "sql": result.get("sql"),
        "passed": passed,
        "response_time_seconds": round(elapsed, 3),
        "tokens": result.get(
            "token_usage", {}
        ).get("total_tokens", 0)
    }

    results.append(record)

    print("Expected:", test["expected"])
    print("Actual:", result.get("value"))
    print("Action:", result.get("action"))
    print("Status:", "PASS" if passed else "FAIL")
    print(f"Time: {elapsed:.2f}s")

    # Save after every question so that partial
    # results are preserved if execution stops.

    output_dir = PROJECT_ROOT / "reports" / "ai_evaluation"

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    pd.DataFrame(results).to_csv(
        output_dir / "evaluation_results.csv",
        index=False
    )

    with open(
        output_dir / "evaluation_results.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            results,
            file,
            indent=2,
            ensure_ascii=False
        )

    # Reduce repeated Groq rate-limit errors.
    if i < len(EVALUATION_QUESTIONS):
        time.sleep(60)


df = pd.DataFrame(results)

total = len(df)
passed = int(df["passed"].sum())
accuracy = passed / total * 100

print("\n" + "=" * 70)
print("FINAL EVALUATION SUMMARY")
print("=" * 70)

print(f"Total questions: {total}")
print(f"Passed: {passed}")
print(f"Failed: {total - passed}")
print(f"Accuracy: {accuracy:.2f}%")

print("\nAccuracy by category:")

print(
    df.groupby("category")["passed"]
    .agg(["sum", "count", "mean"])
)

print("\nFailed questions:")

print(
    df.loc[
        ~df["passed"],
        [
            "id",
            "question",
            "expected",
            "actual_value",
            "actual_action"
        ]
    ].to_string(index=False)
)

print(
    "\nTotal evaluation time:",
    round(
        (time.perf_counter() - evaluation_start) / 60,
        2
    ),
    "minutes"
)

print("\nResults saved to:", output_dir)