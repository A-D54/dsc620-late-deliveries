"""Extract the Olist Brazilian e-commerce dataset and load it as the "operational
database" the rest of the pipeline reads from.

Two steps:
1. Download the dataset CSVs from Kaggle (if not already present under
   data/raw/olist/), untouched, via the Kaggle API (KAGGLE_API_TOKEN from .env).
2. Load each CSV into DuckDB (data/warehouse.duckdb), schema `raw_operational`,
   one table per CSV, replacing the table each run (full extraction - re-running
   never duplicates rows, it just reloads the same raw files).

Run with: python -m src.extract.olist_db
"""

import os
from pathlib import Path

import duckdb
from dotenv import load_dotenv

from src.extract.manifest import append_entry

DATASET = "olistbr/brazilian-ecommerce"
RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "olist"
DB_PATH = Path(__file__).resolve().parents[2] / "data" / "warehouse.duckdb"


def download_if_needed() -> None:
    if RAW_DIR.exists() and any(RAW_DIR.glob("*.csv")):
        print(f"Raw Olist CSVs already present at {RAW_DIR}, skipping download.")
        return

    load_dotenv()
    if not os.getenv("KAGGLE_API_TOKEN"):
        raise RuntimeError(
            "KAGGLE_API_TOKEN not set. Copy .env.example to .env and fill it in "
            "from your Kaggle API token (kaggle.com/settings -> API -> Generate "
            "New Token)."
        )

    # Imported here, not at module level: the kaggle package reads credentials
    # from the environment at import time, so .env must be loaded first.
    from kaggle.api.kaggle_api_extended import KaggleApi

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    api = KaggleApi()
    api.authenticate()
    print(f"Downloading {DATASET} from Kaggle...")
    api.dataset_download_files(DATASET, path=str(RAW_DIR), unzip=True)


def load_into_duckdb() -> dict[str, int]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    con.execute("CREATE SCHEMA IF NOT EXISTS raw_operational")

    row_counts: dict[str, int] = {}
    csv_files = sorted(RAW_DIR.glob("*.csv"))
    if not csv_files:
        raise RuntimeError(
            f"No CSVs found under {RAW_DIR} - did the download step run?"
        )

    for csv_path in csv_files:
        table_name = csv_path.stem.replace("olist_", "").replace("_dataset", "")
        con.execute(
            f"CREATE OR REPLACE TABLE raw_operational.{table_name} AS "
            f"SELECT * FROM read_csv_auto(?, header=true)",
            [str(csv_path)],
        )
        count = con.execute(
            f"SELECT COUNT(*) FROM raw_operational.{table_name}"
        ).fetchone()[0]
        row_counts[table_name] = count
        append_entry(
            source="olist_kaggle",
            url=f"kaggle.com/datasets/{DATASET} ({csv_path.name})",
            record_count=count,
            notes=f"loaded into raw_operational.{table_name}",
        )

    con.close()
    return row_counts


if __name__ == "__main__":
    download_if_needed()
    counts = load_into_duckdb()

    print("\nRow counts per table (raw_operational schema):")
    for table, count in counts.items():
        print(f"  {table:<25} {count:>8,} rows")

    print(
        "\nProof: 50 oldest rows from raw_operational.orders, by order_purchase_timestamp\n"
    )
    con = duckdb.connect(str(DB_PATH), read_only=True)
    result = con.execute(
        "SELECT * FROM raw_operational.orders "
        "ORDER BY order_purchase_timestamp LIMIT 50"
    ).fetchdf()
    print(result.to_string())
    con.close()
