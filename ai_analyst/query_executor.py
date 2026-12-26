import time
import threading

import duckdb
import pandas as pd

from ai_analyst.config import (
    DB_PATH,
    MAX_RESULT_ROWS
)

from ai_analyst.sql_validator import validate_sql


QUERY_TIMEOUT_SECONDS = 15


class QueryExecutionError(RuntimeError):
    pass


def get_connection():

    return duckdb.connect(
        str(DB_PATH),
        read_only=True,
        config={
            "enable_external_access": "false",
            "allow_unsigned_extensions": "false",
            "autoinstall_known_extensions": "false",
            "autoload_known_extensions": "false",
            "memory_limit": "512MB",
            "threads": "2"
        }
    )


def execute_query(sql: str):

    # Step 1: Validate SQL before execution
    validated_sql = validate_sql(sql)

    # Step 2: Restrict returned rows
    bounded_sql = f"""
        SELECT *
        FROM (
            {validated_sql.rstrip(';')}
        ) AS query_result
        LIMIT {MAX_RESULT_ROWS + 1}
    """

    start_time = time.perf_counter()

    con = None
    timer = None

    try:

        # Step 3: Open restricted connection
        con = get_connection()

        # Step 4: Interrupt long-running queries
        timer = threading.Timer(
            QUERY_TIMEOUT_SECONDS,
            con.interrupt
        )

        timer.daemon = True
        timer.start()

        # Step 5: Execute SQL
        result = con.execute(bounded_sql).df()

        # Step 6: Check result size
        truncated = len(result) > MAX_RESULT_ROWS

        if truncated:
            result = result.head(MAX_RESULT_ROWS)

        execution_time = (
            time.perf_counter() - start_time
        )

        return {
            "sql": bounded_sql.strip(),
            "data": result,
            "columns": result.columns.tolist(),
            "row_count": len(result),
            "truncated": truncated,
            "execution_time_seconds": round(
                execution_time, 4
            )
        }

    except Exception as error:

        raise QueryExecutionError(
            f"Query execution failed: {error}"
        ) from error

    finally:

        if timer is not None:
            timer.cancel()
            timer.join()

        if con is not None:
            con.close()


def extract_headline_value(
    result: pd.DataFrame,
    value_column: str
):

    # A headline value must represent a single result.
    # Do not arbitrarily select the first row
    # of a trend or grouped analysis.

    if len(result) != 1:
        return None

    if not value_column:
        return None

    if value_column not in result.columns:
        return None

    value = result.iloc[0][value_column]

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, (int, float, str, bool)):
        return value

    return str(value)