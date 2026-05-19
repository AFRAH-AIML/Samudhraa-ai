"""
Load every Argo-profile CSV from a folder into PostgreSQL + Chroma.

Default folder: pipelines/data (same layout as your existing *_prof.csv files).

Usage (from project root):

    py -3 -m pipelines.migrate_local_data

Custom folder / glob:

    py -3 -m pipelines.migrate_local_data --data-dir "D:\\argo\\csvs" --pattern "*.csv"

Requires .env with DB_* and Chroma settings; table `ocean_data` must exist (see scripts/schema_ocean_data.sql).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Repo root on sys.path when run as `python -m pipelines.migrate_local_data` or this file directly
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from pipelines.data_db_process_pipeline import process_csv  # noqa: E402


def main() -> None:
    default_dir = Path(__file__).resolve().parent / "data"
    p = argparse.ArgumentParser(description="Migrate local CSV Argo profiles to Postgres + Chroma")
    p.add_argument(
        "--data-dir",
        type=Path,
        default=default_dir,
        help=f"Directory containing CSV files (default: {default_dir})",
    )
    p.add_argument("--pattern", default="*.csv", help="Glob pattern under data-dir (default: *.csv)")
    args = p.parse_args()

    data_dir: Path = args.data_dir.expanduser().resolve()
    if not data_dir.is_dir():
        print(f"Not a directory: {data_dir}")
        sys.exit(1)

    files = sorted(data_dir.glob(args.pattern))
    files = [f for f in files if f.is_file()]
    if not files:
        print(f"No files matching {args.pattern!r} in {data_dir}")
        sys.exit(1)

    print(f"Migrating {len(files)} CSV file(s) from {data_dir}")
    for path in files:
        print(f"\n--- {path.name} ---")
        process_csv(str(path))
    print("\nDone.")


if __name__ == "__main__":
    main()
