"""Extract daily BRL->USD exchange rates from the Frankfurter API (ECB rates).

The API answers a date range in one call, so one request covers what we need.
Saves the raw JSON untouched under data/raw/fx/ and records one manifest entry.
No key needed.

A second step (load_into_duckdb, decision D18) flattens the saved JSON's
rates map (one object keyed by date) into raw_operational.fx_rates, one row
per date, so dbt can source() from it the same way it does the Olist tables.

Run with: python -m src.extract.fx_api
"""
import json
from pathlib import Path

import duckdb
import pandas as pd
import requests

from src.extract.manifest import append_entry

BASE_URL = "https://api.frankfurter.dev/v1"
USER_AGENT = "dsc620-late-deliveries-project (LAU student project; contact: adamjdandan@gmail.com)"
RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "fx"
DB_PATH = Path(__file__).resolve().parents[2] / "data" / "warehouse.duckdb"


def fetch_range(start_date: str, end_date: str, base: str = "BRL", target: str = "USD") -> dict:
    url = f"{BASE_URL}/{start_date}..{end_date}"
    response = requests.get(
        url,
        params={"from": base, "to": target},
        timeout=10,
        headers={"User-Agent": USER_AGENT},
    )
    response.raise_for_status()
    return response.json()


def extract(start_date: str, end_date: str, base: str = "BRL", target: str = "USD") -> dict:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    payload = fetch_range(start_date, end_date, base, target)
    rates = payload.get("rates", {})
    out_path = RAW_DIR / f"{start_date}_{end_date}.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    append_entry(
        source="frankfurter_fx",
        url=f"{BASE_URL}/{start_date}..{end_date}?from={base}&to={target}",
        record_count=len(rates),
        notes=f"{start_date}..{end_date}",
    )
    return payload


def load_into_duckdb() -> int:
    """Flatten every saved JSON payload's rates map into raw_operational.fx_rates (D18)."""
    json_files = sorted(RAW_DIR.glob("*.json"))
    if not json_files:
        raise RuntimeError(f"No JSON files found under {RAW_DIR}. Did the extract step run?")

    rows = []
    for path in json_files:
        payload = json.loads(path.read_text(encoding="utf-8"))
        base = payload.get("base", "BRL")
        for rate_date, values in payload.get("rates", {}).items():
            rows.append(
                {"rate_date": rate_date, "base_currency": base, "usd_rate": values.get("USD")}
            )

    frame = pd.DataFrame.from_records(rows)
    frame["rate_date"] = pd.to_datetime(frame["rate_date"]).dt.date
    frame = frame.drop_duplicates(subset="rate_date")

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    con.execute("CREATE SCHEMA IF NOT EXISTS raw_operational")
    con.register("fx_frame", frame)
    con.execute("CREATE OR REPLACE TABLE raw_operational.fx_rates AS SELECT * FROM fx_frame")
    con.unregister("fx_frame")
    count = con.execute("SELECT COUNT(*) FROM raw_operational.fx_rates").fetchone()[0]
    con.close()

    append_entry(
        source="frankfurter_fx",
        url=f"{BASE_URL}/<range>?from=BRL&to=USD",
        record_count=count,
        notes="loaded into raw_operational.fx_rates",
    )
    return count


if __name__ == "__main__":
    # The Olist orders run 2016-09-04 to 2018-11-12 (estimated delivery dates
    # run a little past the last purchase). Pull daily rates across that span,
    # not just the 50-record window used to prove the source for the proposal.
    payload = extract("2016-09-01", "2018-11-12")
    rates = payload["rates"]
    print(f"Pulled {len(rates)} daily BRL->USD rates from {payload['start_date']} to {payload['end_date']}.\n")
    for date, values in list(rates.items())[:50]:
        print(f"{date}  1 BRL = {values['USD']} USD")

    count = load_into_duckdb()
    print(f"\nLoaded {count} rows into raw_operational.fx_rates.")
