"""Append-only manifest of every raw extraction: source, URL/query, when, how many rows.

Shared by every extractor in src/extract/ so data/raw/manifest.json always has one
entry per pull, regardless of which source wrote it.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

MANIFEST_PATH = Path(__file__).resolve().parents[2] / "data" / "raw" / "manifest.json"


def append_entry(source: str, url: str, record_count: int, notes: str = "") -> None:
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    entries = []
    if MANIFEST_PATH.exists():
        entries = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    entries.append(
        {
            "source": source,
            "url": url,
            "pulled_at": datetime.now(timezone.utc).isoformat(),
            "record_count": record_count,
            "notes": notes,
        }
    )
    MANIFEST_PATH.write_text(json.dumps(entries, indent=2), encoding="utf-8")
