
from pathlib import Path
import duckdb

# Define project paths
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "processed" / "tomato.duckdb"

DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# Connect to DuckDB
con = duckdb.connect(str(DB_PATH))

# Create a schema for raw data
con.execute("CREATE SCHEMA IF NOT EXISTS raw")

# Load all CSV files
for file in sorted(RAW_DIR.glob("*.csv")):

    table_name = file.stem

    con.execute(f"""
        CREATE OR REPLACE TABLE raw.{table_name} AS
        SELECT *
        FROM read_csv_auto(?)
    """, [str(file)])

    row_count = con.execute(f"""
        SELECT COUNT(*)
        FROM raw.{table_name}
    """).fetchone()[0]

    print(f"{table_name:<20} {row_count:>12,} rows")

# Close database connection
con.close()

print("\nAll datasets loaded successfully.")
print(f"Database location: {DB_PATH}")
