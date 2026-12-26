from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

import duckdb


ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "processed" / "tomato.duckdb"

DATASET_URL = (
    "https://d2ufls9ug2ki79.cloudfront.net/"
    "uploaded/1797832535136-tomato_ads_v1.zip"
)

EXPECTED_FILES = {
    "ad_clicks.csv",
    "ad_impressions.csv",
    "calendar.csv",
    "campaigns.csv",
    "orders.csv",
    "restaurants.csv",
    "sessions.csv",
}


def download_dataset():

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    missing = {
        name
        for name in EXPECTED_FILES
        if not (RAW_DIR / name).is_file()
    }

    if not missing:
        print("All raw CSV files already exist.")
        return

    print("Downloading competition dataset...")

    with tempfile.TemporaryDirectory() as temp:

        zip_path = Path(temp) / "tomato_ads.zip"

        urllib.request.urlretrieve(
            DATASET_URL,
            zip_path
        )

        print("Download completed.")

        with zipfile.ZipFile(zip_path) as archive:

            members = {}

            for member in archive.infolist():

                filename = Path(member.filename).name

                if filename in EXPECTED_FILES:

                    if filename in members:
                        raise ValueError(
                            f"Duplicate dataset file: {filename}"
                        )

                    members[filename] = member

            unavailable = missing - set(members)

            if unavailable:
                raise FileNotFoundError(
                    f"Missing dataset files: {unavailable}"
                )

            for filename in sorted(missing):

                destination = RAW_DIR / filename
                temporary_file = destination.with_suffix(".tmp")

                with archive.open(members[filename]) as source:
                    with temporary_file.open("wb") as target:
                        shutil.copyfileobj(source, target)

                temporary_file.replace(destination)

                print(f"Extracted: {filename}")


def build_database():

    print("\nBuilding DuckDB database...")

    scripts = [
        "models/load_data.py",
        "models/build_staging.py",
        "models/build_analytics.py",
        "models/build_attribution.py",
    ]

    for script in scripts:

        print(f"\nRunning {script}", flush=True)

        subprocess.run(
            [sys.executable, str(ROOT / script)],
            cwd=str(ROOT),
            check=True
        )


def validate_database():

    expected_counts = {
        "dim_restaurants": 1080,
        "dim_campaigns": 411,
        "dim_city_calendar": 1638,
        "fct_orders": 811935,
        "fct_ad_clicks": 804876,
        "fct_ad_impressions": 30821,
        "fct_sessions": 4920,
        "fct_attribution": 42014,
    }

    print("\nDATABASE VALIDATION")
    print("-" * 55)

    with duckdb.connect(
        str(DB_PATH),
        read_only=True
    ) as con:

        for table, expected in expected_counts.items():

            actual = con.execute(
                f"SELECT COUNT(*) FROM analytics.{table}"
            ).fetchone()[0]

            if actual != expected:

                raise ValueError(
                    f"{table}: expected {expected}, found {actual}"
                )

            print(f"{table:<30} {actual:>12,} PASS")

    print("\nDatabase validation successful.")


def main():

    if DB_PATH.exists():

        print("Existing database found.")

    else:

        download_dataset()
        build_database()

    validate_database()

    print(f"\nDatabase ready: {DB_PATH}")


if __name__ == "__main__":
    main()