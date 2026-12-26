import sqlglot

from sqlglot import exp
from sqlglot.optimizer.scope import traverse_scope


ALLOWED_TABLES = {
    "dim_campaigns",
    "dim_city_calendar",
    "dim_restaurants",
    "fct_ad_clicks",
    "fct_ad_impressions",
    "fct_attribution",
    "fct_orders",
    "fct_sessions"
}


ALLOWED_FUNCTIONS = {
    "COUNT",
    "SUM",
    "AVG",
    "MIN",
    "MAX",
    "ROUND",
    "ABS",
    "COALESCE",
    "NULLIF",
    "CAST",
    "TRY_CAST",
    "LOWER",
    "UPPER",
    "TRIM",
    "LENGTH",
    "SUBSTRING",
    "CONCAT",
    "DATE_TRUNC",
    "DATE_DIFF",
    "DATEDIFF",
    "DATE_ADD",
    "DATE_SUB",
    "TIMESTAMPDIFF",
    "EXTRACT",
    "YEAR",
    "MONTH",
    "DAY",
    "WEEK",
    "FLOOR",
    "CEIL",
    "CEILING",
    "ROW_NUMBER",
    "RANK",
    "DENSE_RANK",
    "LAG",
    "LEAD",
    "NTILE",
    "FIRST_VALUE",
    "LAST_VALUE",
    "STDDEV",
    "STDDEV_POP",
    "STDDEV_SAMP",
    "VARIANCE",
    "MEDIAN",
    "QUANTILE",
    "QUANTILE_CONT",
    "PERCENTILE_CONT",
    "COUNT_IF",
    "CASE",
    "IF",
    "AND",
    "OR",
    "NOT",
    "CURRENT_DATE",
    "GREATEST",
    "LEAST"
}


FORBIDDEN_NODE_TYPES = {
    "Insert",
    "Update",
    "Delete",
    "Drop",
    "Create",
    "Alter",
    "Copy",
    "Command",
    "Attach",
    "Detach",
    "Merge",
    "Transaction",
    "Commit",
    "Rollback",
    "Grant",
    "Revoke",
    "Into",
    "Pragma",
    "Set",
    "Execute",
    "Use"
}


class SQLValidationError(ValueError):
    pass


def validate_sql(sql: str) -> str:

    if not isinstance(sql, str) or not sql.strip():

        raise SQLValidationError(
            "SQL query cannot be empty."
        )

    if len(sql) > 20000:

        raise SQLValidationError(
            "SQL query exceeds maximum length."
        )

    # Parse using the DuckDB SQL dialect
    try:

        statements = sqlglot.parse(
            sql,
            read="duckdb"
        )

    except sqlglot.errors.ParseError as error:

        raise SQLValidationError(
            f"Invalid SQL syntax: {error}"
        ) from error

    statements = [
        statement
        for statement in statements
        if statement is not None
    ]

    # Only one statement is permitted
    if len(statements) != 1:

        raise SQLValidationError(
            "Exactly one SQL statement is allowed."
        )

    tree = statements[0]

    # Only SELECT or set operations are allowed
    if not isinstance(
        tree,
        (exp.Select, exp.Union,
         exp.Intersect, exp.Except)
    ):

        raise SQLValidationError(
            "Only read-only SELECT queries are allowed."
        )

    # Inspect every node in the SQL syntax tree
    for node in tree.walk():

        node_type = type(node).__name__

        if node_type in FORBIDDEN_NODE_TYPES:

            raise SQLValidationError(
                f"Forbidden SQL operation: {node_type}"
            )

    # Resolve physical tables and CTE references
    for scope in traverse_scope(tree):

        for alias, (_, source) in (
            scope.selected_sources.items()
        ):

            if not isinstance(source, exp.Table):
                continue

            # Reject table-valued functions
            if not isinstance(
                source.this,
                exp.Identifier
            ):

                raise SQLValidationError(
                    "Table functions are not allowed."
                )

            schema_name = source.db.lower()
            table_name = source.name.lower()

            if source.catalog:

                raise SQLValidationError(
                    "External catalogs are not allowed."
                )

            if schema_name != "analytics":

                raise SQLValidationError(
                    f"Forbidden schema: {schema_name}"
                )

            if table_name not in ALLOWED_TABLES:

                raise SQLValidationError(
                    f"Forbidden table: {table_name}"
                )

    # Inspect SQL functions
    for function in tree.find_all(exp.Func):

        if isinstance(function, exp.Anonymous):

            function_name = function.name.upper()

        else:

            function_name = (
                function.sql_name().upper()
            )

        if function_name not in ALLOWED_FUNCTIONS:

            raise SQLValidationError(
                f"Function not allowed: {function_name}"
            )

    return tree.sql(dialect="duckdb")