"""Extract Brazil public holidays from the Nager.Date API.

The API's grain is one year at a time, so we pull year by year, save each year's
response untouched under data/raw/holidays/, and record one manifest entry per
year. No key needed.

A second step (load_into_duckdb, decision D18) loads the saved JSON files into
data/warehouse.duckdb as raw_operational.holidays, one row per holiday, so
dbt can source() from it the same way it does the Olist tables.

Run with: python -m src.extract.holidays_api
"""
import json
import time
from pathlib import Path

import duckdb
import pandas as pd
import requests

from src.extract.manifest import append_entry

BASE_URL = "https://date.nager.at/api/v3/PublicHolidays"
COUNTRY = "BR"
RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "holidays"
DB_PATH = Path(__file__).resolve().parents[2] / "data" / "warehouse.duckdb"
USER_AGENT = "dsc620-late-deliveries-project (LAU student project; contact: adamjdandan@gmail.com)"


def fetch_year(year: int) -> list[dict]:
    url = f"{BASE_URL}/{year}/{COUNTRY}"
    response = requests.get(url, timeout=10, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    return response.json()


def extract(years: list[int]) -> list[dict]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    all_records = []
    for year in years:
        records = fetch_year(year)
        out_path = RAW_DIR / f"{year}.json"
        out_path.write_text(json.dumps(records, indent=2), encoding="utf-8")
        append_entry(
            source="nager_date_holidays",
            url=f"{BASE_URL}/{year}/{COUNTRY}",
            record_count=len(records),
            notes=f"year={year}",
        )
        all_records.extend(records)
        time.sleep(0.2)  # polite pacing between requests
    return all_records


def load_into_duckdb() -> int:
    """Load every saved year's JSON into raw_operational.holidays (D18)."""
    json_files = sorted(RAW_DIR.glob("*.json"))
    if not json_files:
        raise RuntimeError(f"No JSON files found under {RAW_DIR}. Did the extract step run?")

    records = []
    for path in json_files:
        records.extend(json.loads(path.read_text(encoding="utf-8")))

    frame = pd.DataFrame.from_records(records)[
        ["date", "localName", "name", "countryCode", "fixed", "global"]
    ]
    frame.columns = ["holiday_date", "local_name", "name", "country_code", "fixed", "is_global"]
    frame["holiday_date"] = pd.to_datetime(frame["holiday_date"]).dt.date

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    con.execute("CREATE SCHEMA IF NOT EXISTS raw_operational")
    con.register("holidays_frame", frame)
    con.execute("CREATE OR REPLACE TABLE raw_operational.holidays AS SELECT * FROM holidays_frame")
    con.unregister("holidays_frame")
    count = con.execute("SELECT COUNT(*) FROM raw_operational.holidays").fetchone()[0]
    con.close()

    append_entry(
        source="nager_date_holidays",
        url=f"{BASE_URL}/<year>/{COUNTRY}",
        record_count=count,
        notes="loaded into raw_operational.holidays",
    )
    return count


if __name__ == "__main__":
    years = list(range(2015, 2025))  # 10 years: comfortably >=50 records
    records = extract(years)
    print(f"Pulled {len(records)} holiday records across {len(years)} years ({years[0]}-{years[-1]}).\n")
    for row in records[:50]:
        print(f"{row['date']}  {row['localName']:<30} ({row['name']})")

    count = load_into_duckdb()
    print(f"\nLoaded {count} rows into raw_operational.holidays.")
