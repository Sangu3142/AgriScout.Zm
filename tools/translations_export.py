"""Write data/translations.json as a CSV for the translators (Excel or Google Sheets).

Run from the repo root:
  .venv\\Scripts\\python tools\\translations_export.py [--json PATH] [--csv PATH] [--force]

Columns: key, en_short, nyanja, bemba, source, notes
  key        do not change (the app looks text up by it)
  en_short   the brief English phrase to translate (2-5 words)
  nyanja     Nyanja phrase (empty = still to do)
  bemba      Bemba phrase (empty = still to do)
  source     who translated / checked it
  notes      the full English the app shows, for context only (never imported)

Written as UTF-8 with a BOM, so Excel shows °, – and local letters correctly.
Only reads the JSON. Refuses to overwrite an existing CSV (it may hold a translator's work)
unless --force is given.
"""

import argparse
import csv
import json
import os
import sys

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_JSON = os.path.join(REPO_DIR, "data", "translations.json")
DEFAULT_CSV = os.path.join(REPO_DIR, "data", "translations.csv")
COLUMNS = ("key", "en_short", "nyanja", "bemba", "source", "notes")


def export(json_path: str, csv_path: str) -> int:
    """Write the CSV. Returns the number of rows (keys) written."""
    with open(json_path, encoding="utf-8") as f:
        table = json.load(f)
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        for key, entry in table.items():
            writer.writerow([key, entry.get("en_short", ""), entry.get("ny", ""),
                             entry.get("bem", ""), entry.get("source", ""),
                             entry.get("en_detail", "")])
    return len(table)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Export translations.json to a CSV.")
    parser.add_argument("--json", default=DEFAULT_JSON, help="translation table to read")
    parser.add_argument("--csv", default=DEFAULT_CSV, help="CSV file to write")
    parser.add_argument("--force", action="store_true", help="overwrite an existing CSV")
    args = parser.parse_args(argv)
    if os.path.exists(args.csv) and not args.force:
        print("%s already exists (it may hold filled translations): not overwritten. "
              "Use --force to replace it." % args.csv)
        return 1
    try:
        rows = export(args.json, args.csv)
    except (OSError, ValueError) as err:
        print("Export failed: %s" % err)
        return 1
    print("Wrote %d rows to %s" % (rows, args.csv))
    return 0


if __name__ == "__main__":
    sys.exit(main())
