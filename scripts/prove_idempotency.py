"""Shows that a second pipeline run changes nothing.

Runs `run_pipeline.py --full` (loads everything up to the last order), takes a
snapshot of every table, then runs `run_pipeline.py --no-advance` (same cutoff,
the overlap window is pulled again), takes a second snapshot and compares them.
A snapshot is the row count plus a hash of the table's content, ignoring the
_loaded_at column, which is expected to change.

Run with: python scripts/prove_idempotency.py
"""

import subprocess
import sys
from pathlib import Path

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = REPO_ROOT / "data" / "warehouse.duckdb"

TABLES = [
    "raw.orders",
    "raw.order_items",
    "staging.stg_olist__orders",
    "staging.stg_olist__order_items",
    "silver.silver_orders",
    "silver.silver_products",
    "silver.silver_sellers",
    "silver.silver_customers",
    "silver.silver_holidays",
    "silver.silver_fx_rates",
    "silver.silver_seller_rolling_on_time_rate",
    "gold.dim_date",
    "gold.dim_product",
    "gold.dim_customer",
    "gold.int_seller_on_time_tier",
    "gold.dim_seller",
    "quality.quarantine_orders",
    "quality.quarantine_order_items",
    "gold.fact_order_item",
]


def run_pipeline(*args: str) -> None:
    print(f"\n$ python run_pipeline.py {' '.join(args)}")
    result = subprocess.run(
        [sys.executable, "run_pipeline.py", *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    for line in result.stdout.splitlines():
        if any(
            key in line
            for key in (
                "extract:",
                "reconcile:",
                "dbt seed:",
                "dbt run:",
                "dbt snapshot:",
                "dbt test:",
                "run_log:",
                "finished",
            )
        ):
            print("  " + line.split(" INFO ", 1)[-1])
    if result.returncode != 0:
        print(result.stdout[-2000:])
        raise SystemExit(f"pipeline run failed with code {result.returncode}")


def snapshot() -> dict[str, tuple[int, str]]:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        out = {}
        for table in TABLES:
            columns = [
                row[0]
                for row in con.execute(
                    "select column_name from information_schema.columns "
                    "where table_schema || '.' || table_name = ? "
                    "and column_name <> '_loaded_at' order by ordinal_position",
                    [table],
                ).fetchall()
            ]
            row_text = " || '|' || ".join(
                f"coalesce(cast({c} as varchar), '')" for c in columns
            )
            count, digest = con.execute(
                f"select count(*), md5(string_agg({row_text}, ',' order by {row_text})) from {table}"
            ).fetchone()
            out[table] = (count, digest)
        return out
    finally:
        con.close()


def main() -> int:
    run_pipeline("--full")
    first = snapshot()
    run_pipeline("--no-advance")
    second = snapshot()

    print(f"\n{'table':<34}{'run 1 rows':>11}{'run 2 rows':>11}  same content")
    same_everywhere = True
    for table in TABLES:
        same = first[table] == second[table]
        same_everywhere &= same
        print(
            f"{table:<34}{first[table][0]:>11,}{second[table][0]:>11,}  {'yes' if same else 'NO'}"
        )
    print("\nIDEMPOTENT" if same_everywhere else "\nNOT IDEMPOTENT")
    return 0 if same_everywhere else 1


if __name__ == "__main__":
    sys.exit(main())
