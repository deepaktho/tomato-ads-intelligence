
from pathlib import Path
import yaml
import duckdb

ROOT_DIR = Path(__file__).resolve().parents[1]

YAML_PATH = ROOT_DIR / "semantic" / "metrics.yaml"

DB_PATH = (
    ROOT_DIR / "data" / "processed" / "tomato.duckdb"
)

with open(YAML_PATH, "r", encoding="utf-8") as file:
    config = yaml.safe_load(file)

print("YAML syntax validation: PASS")

con = duckdb.connect(str(DB_PATH), read_only=True)

print("\nTABLE AND COLUMN VALIDATION")
print("-" * 50)

for table, definition in config["tables"].items():

    actual_columns = {
        row[0]
        for row in con.execute("""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'analytics'
              AND table_name = ?
        """, [table]).fetchall()
    }

    assert actual_columns, f"Missing table: {table}"

    expected_columns = set(
        definition.get("primary_key", [])
        + definition.get("dimensions", [])
    )

    missing_columns = expected_columns - actual_columns

    assert not missing_columns, (
        f"{table}: Missing columns {missing_columns}"
    )

    print(f"{table:25} PASS")

print("\nMETRIC VALIDATION")
print("-" * 50)

metrics = config["metrics"]

for name, definition in metrics.items():

    if "expression" in definition:

        table = definition["table"]
        expression = definition["expression"]

        sql = f"SELECT {expression} FROM {table}"

        if "filter" in definition:
            sql += f" WHERE {definition['filter']}"

        con.execute(sql).fetchone()

    for component in ["numerator", "denominator"]:

        if component in definition:

            assert definition[component] in metrics, (
                f"{name}: Invalid {component}"
            )

    status = (
        "DEFERRED"
        if definition.get("available") is False
        else "PASS"
    )

    print(f"{name:30} {status}")

con.close()

print("\nSEMANTIC LAYER SUMMARY")
print("-" * 50)

print(f"Tables defined: {len(config['tables'])}")
print(f"Metrics defined: {len(metrics)}")
print(f"Relationships defined: {len(config['relationships'])}")
print("Semantic layer validation completed successfully")
