"""One command: extract -> transform -> test -> load.

Stub only for now — each phase logs a placeholder line. Real logic lands as the
pipeline is built (see CLAUDE.md section 7 for the build order).

Run with: python run_pipeline.py
"""
import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

LOG_DIR = Path(__file__).parent / "logs"


def setup_logging() -> logging.Logger:
    LOG_DIR.mkdir(exist_ok=True)
    log_file = LOG_DIR / f"run_{datetime.now():%Y%m%d_%H%M%S}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(log_file), logging.StreamHandler(sys.stdout)],
    )
    return logging.getLogger("run_pipeline")


def extract(logger: logging.Logger) -> None:
    logger.info("extract: not implemented yet")


def transform(logger: logging.Logger) -> None:
    logger.info("transform: not implemented yet")


def test(logger: logging.Logger) -> None:
    logger.info("test: not implemented yet")


def load(logger: logging.Logger) -> None:
    logger.info("load: not implemented yet")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the late-deliveries pipeline.")
    parser.parse_args()

    logger = setup_logging()
    logger.info("pipeline run started")

    extract(logger)
    transform(logger)
    test(logger)
    load(logger)

    logger.info("pipeline run finished")


if __name__ == "__main__":
    main()
