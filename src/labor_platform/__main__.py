"""Command line: python -m labor_platform <command>"""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

from . import config, sample_data
from .db import Database
from .metrics import print_report
from .pipeline import run


def main() -> None:
    parser = argparse.ArgumentParser(prog="labor_platform", description="Saudi Labor Market Analytics Platform")
    sub = parser.add_subparsers(dest="command", required=True)

    p_sample = sub.add_parser("sample", help="generate SYNTHETIC sample CSVs in data/raw")
    p_sample.add_argument("--with-errors", action="store_true", help="add a few bad rows to demo data quality")
    p_sample.add_argument("--out", default=None)

    p_run = sub.add_parser("run", help="run the full pipeline")
    p_run.add_argument("--raw-dir", default=None)
    p_run.add_argument("--sample-if-missing", action="store_true", help="generate sample data if no CSVs exist")
    p_run.add_argument("--no-forecast", action="store_true")

    sub.add_parser("metrics", help="print measured numbers from the last run")

    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")

    if args.command == "sample":
        out = sample_data.generate(Path(args.out) if args.out else None, with_errors=args.with_errors)
        print(f"Synthetic sample data written to {out}")
    elif args.command == "run":
        summary = run(raw_dir=args.raw_dir, with_forecast=not args.no_forecast, sample_if_missing=args.sample_if_missing)
        print("\nPipeline finished:", summary)
    elif args.command == "metrics":
        with Database(config.database_url()) as db:
            print_report(db)


if __name__ == "__main__":
    main()
