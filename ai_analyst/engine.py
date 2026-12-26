import json
import logging
import time
import math

from ai_analyst.llm_client import generate_sql

from ai_analyst.sql_validator import (
    SQLValidationError
)

from ai_analyst.query_executor import (
    execute_query,
    extract_headline_value,
    QueryExecutionError
)

from ai_analyst.answer_formatter import (
    build_answer
)


logger = logging.getLogger(__name__)


def empty_response(action, answer):

    return {
        "action": action,
        "answer": answer,
        "value": None,
        "sql": "",
        "metric": "",
        "unit": "",
        "chart_type": "none",
        "columns": [],
        "data": [],
        "row_count": 0,
        "truncated": False
    }


def ask_question(question: str):

    start_time = time.perf_counter()

    if not isinstance(question, str) or not question.strip():

        return empty_response(
            "clarify",
            "Please enter a business question."
        )

    question = question.strip()

    if len(question) > 2000:

        return empty_response(
            "clarify",
            "Please shorten your question."
        )

    try:

        # Step 1: Generate structured SQL response
        llm_result = generate_sql(question)

        action = llm_result["action"]

        # Step 2: Handle non-query responses
        if action != "query":

            return empty_response(
                action,
                llm_result["explanation"]
            )

        # Step 3: Validate and execute SQL
        query_result = execute_query(
            llm_result["sql"]
        )

        # Step 4: Extract actual headline value

        value_column = llm_result["value_column"]

        entity_columns = {
            "city": ["city"],
            "cuisine": ["cuisine"],
            "restaurant": ["name", "restaurant_name", "restaurant_id"],
            "week": ["analysis_week", "week", "week_start_date"],
            "campaign": ["campaign_id"],
            "platform": ["platform"]
        }

        question_lower = question.lower().strip()

        if len(query_result["data"]) == 1:

            for entity, candidates in entity_columns.items():

                if question_lower.startswith(
                    f"which {entity}"
                ):

                    for column in candidates:

                        if column in query_result["columns"]:

                            value_column = column
                            break

                    break

        value = extract_headline_value(
            query_result["data"],
            value_column
        )

        # Prevent invalid JSON numerical values
        if isinstance(value, float):

            if not math.isfinite(value):
                value = None

        # Step 5: Generate business-friendly answer
        answer = build_answer(
            question,
            llm_result,
            query_result,
            value
        )

        # Step 6: Convert DataFrame to JSON-safe records
        records = json.loads(
            query_result["data"].to_json(
                orient="records",
                date_format="iso"
            )
        )

        # Step 7: Build final response
        return {
            "action": "query",
            "answer": answer,
            "value": value,
            "sql": query_result["sql"],
            "metric": llm_result["metric"],
            "unit": llm_result["unit"],
            "chart_type": llm_result["chart_type"],
            "columns": query_result["columns"],
            "data": records,
            "row_count": query_result["row_count"],
            "truncated": query_result["truncated"],
            "query_time_seconds": (
                query_result["execution_time_seconds"]
            ),
            "total_time_seconds": round(
                time.perf_counter() - start_time,
                3
            ),
            "token_usage": llm_result.get(
                "token_usage", {}
            )
        }

    except SQLValidationError:

        return empty_response(
            "refuse",
            "The generated SQL did not pass "
            "security validation."
        )

    except QueryExecutionError:

        logger.exception("Query execution failed")

        return empty_response(
            "error",
            "The analytical query could not be "
            "executed. Please rephrase your question."
        )

    except Exception:

        logger.exception("AI Analyst request failed")

        return empty_response(
            "error",
            "The AI Analyst is temporarily unable "
            "to answer. Please try again."
        )