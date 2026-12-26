import duckdb
import yaml

from ai_analyst.config import (
    DB_PATH,
    SEMANTIC_PATH
)


def load_semantic_layer():
    """
    Load business definitions and rules
    from the semantic YAML file.
    """

    with open(
        SEMANTIC_PATH,
        "r",
        encoding="utf-8"
    ) as file:
        return yaml.safe_load(file)


def get_database_schema():
    """
    Retrieve actual tables and columns
    from the DuckDB analytics schema.
    """

    with duckdb.connect(
        str(DB_PATH),
        read_only=True
    ) as con:

        schema = con.execute("""
            SELECT
                table_schema,
                table_name,
                column_name,
                data_type
            FROM information_schema.columns
            WHERE table_schema = 'analytics'
            ORDER BY
                table_name,
                ordinal_position
        """).df()

    return schema


def format_database_schema():
    """
    Convert database metadata into a
    compact, LLM-readable representation.
    """

    schema = get_database_schema()

    sections = []

    for (schema_name, table_name), group in (
        schema.groupby(
            ["table_schema", "table_name"],
            sort=False
        )
    ):

        columns = [
            f"  {row.column_name}: {row.data_type}"
            for row in group.itertuples()
        ]

        table_definition = (
            f"TABLE {schema_name}.{table_name}\n"
            + "\n".join(columns)
        )

        sections.append(table_definition)

    return "\n\n".join(sections)


def build_semantic_context():
    """
    Combine business definitions with
    the actual database schema.
    """

    semantic_layer = load_semantic_layer()

    semantic_text = yaml.safe_dump(
        semantic_layer,
        sort_keys=False,
        allow_unicode=True
    )

    database_schema = format_database_schema()

    context = f"""
BUSINESS SEMANTIC LAYER
=======================
{semantic_text}

ACTUAL DATABASE SCHEMA
=======================
{database_schema}
"""

    return context.strip()


if __name__ == "__main__":

    semantic_layer = load_semantic_layer()

    schema = get_database_schema()

    context = build_semantic_context()

    print("Semantic layer loaded successfully")

    print(
        "Analytics tables:",
        schema["table_name"].nunique()
    )

    print(
        "Total columns:",
        len(schema)
    )

    print(
        "Context characters:",
        len(context)
    )

    print(
        "Approximate context tokens:",
        len(context) // 4
    )

    print("\nDatabase schema:\n")

    print(format_database_schema())