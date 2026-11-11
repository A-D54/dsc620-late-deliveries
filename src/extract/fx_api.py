"""Extract daily BRL->USD exchange rates from the Frankfurter API (ECB rates).

The API answers a date range in one call, so one request covers what we need.
Saves the raw JSON untouched under data/raw/fx/ and records one manifest entry.
No key needed.

Run with: python -m src.extract.fx_api
"""
import json
from pathlib import Path

import requests

from src.extract.manifest import append_entry

BASE_URL = "https://api.frankfurter.dev/v1"
USER_AGENT = "dsc620-late-deliveries-project (LAU student project; contact: adamjdandan@gmail.com)"
RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "fx"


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


if __name__ == "__main__":
    payload = extract("2023-01-01", "2023-05-01")  # ~4 months of weekdays, comfortably >=50
    rates = payload["rates"]
    print(f"Pulled {len(rates)} daily BRL->USD rates from {payload['start_date']} to {payload['end_date']}.\n")
    for date, values in list(rates.items())[:50]:
        print(f"{date}  1 BRL = {values['USD']} USD")
