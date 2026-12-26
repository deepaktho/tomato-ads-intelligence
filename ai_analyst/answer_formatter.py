import math


def format_value(value, unit=""):

    if value is None:
        return "Not available"

    if isinstance(value, str):
        return value

    if isinstance(value, bool):
        return str(value)

    if not isinstance(value, (int, float)):
        return str(value)

    if not math.isfinite(value):
        return "Not available"

    unit = unit.strip().lower()

    if unit in {"inr", "rupees", "currency"}:

        if abs(value) >= 10000000:
            return f"₹{value / 10000000:,.2f} Cr"

        if abs(value) >= 100000:
            return f"₹{value / 100000:,.2f} L"

        return f"₹{value:,.2f}"

    if unit in {"fraction", "ratio_fraction"}:
        return f"{value * 100:.2f}%"

    if unit in {"percentage", "percent", "%"}:
        return f"{value:.2f}%"

    if unit in {"multiple", "x"}:
        return f"{value:.2f}x"

    if unit in {"count", "integer", "orders", "customers"}:
        return f"{value:,.0f}"

    if float(value).is_integer():
        return f"{value:,.0f}"

    return f"{value:,.4f}"


def build_answer(
    question,
    llm_result,
    query_result,
    value
):

    data = query_result["data"]

    if data.empty:
        return "No matching records were found."

    metric = llm_result.get("metric", "")
    unit = llm_result.get("unit", "")
    explanation = llm_result.get("explanation", "")

    formatted_value = format_value(value, unit)

    # Ranked questions: show the entity and its metric
    if len(data) == 1 and len(data.columns) > 1:

        row = data.iloc[0]

        details = []

        for column in data.columns:

            column_value = row[column]

            if hasattr(column_value, "item"):
                column_value = column_value.item()

            label = column.replace("_", " ").title()

            column_unit = ""

            if column == llm_result.get("value_column"):
                column_unit = unit

            details.append(
                f"{label}: "
                f"{format_value(column_value, column_unit)}"
            )

        answer = "; ".join(details) + "."

    elif value is not None:

        metric_label = (
            metric.replace("_", " ").title()
            if metric else "Result"
        )

        answer = f"{metric_label}: {formatted_value}."

    else:

        
        metric_label = (
            metric.replace("_", " ").upper()
            if metric else "analysis"
        )

        answer = (
            f"The {metric_label} analysis returned "
            f"{query_result['row_count']:,} results. "
            "Refer to the result data for the breakdown."
        )

    if explanation:
        answer += f"\n\nCalculation: {explanation}"

    if metric == "roas":
        answer += (
            "\n\nNote: Attributed ROAS does not "
            "measure causal incrementality."
        )

    if query_result["truncated"]:
        answer += (
            "\n\nResults were limited to "
            f"{query_result['row_count']} rows."
        )

    return answer