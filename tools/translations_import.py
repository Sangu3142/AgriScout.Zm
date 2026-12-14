"""Read the translators' filled CSV back into data/translations.json.

Run from the repo root:
  .venv\\Scripts\\python tools\\translations_import.py [--csv PATH] [--json PATH] [--dry-run]

Rules:
  - Columns are found by their header name (any order, any letter case, extra columns ignored).
    Needed: "key" and at least one of "nyanja" / "bemba". "source" is optional.
  - Read as utf-8-sig: works with a BOM (Excel) and without one (Google Sheets).
  - Only non-empty nyanja / bemba / source cells are copied. An empty cell never clears a
    translation that is already in the JSON.
  - The English (en_short, en_detail) is never changed, and no key is ever added or deleted.
    A CSV key that is not in the JSON is reported as unknown and skipped.
  - The JSON is rewritten only if something changed, in one step (temp file + rename), with the
    same layout (UTF-8, indent 2, key order kept). --dry-run prints the summary, writes nothing.
"""

import argparse
import copy
import csv
import json
import os
import sys

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_JSON = os.path.join(REPO_DIR, "data", "translations.json")
DEFAULT_CSV = os.path.join(REPO_DIR, "data", "translations.csv")
LANG_COLUMNS = (("nyanja", "ny", "Nyanja"), ("bemba", "bem", "Bemba"))  # header, field, name
ENGLISH_FIELDS = ("en_short", "en_detail")


class CsvFormatError(ValueError):
    """The CSV cannot be imported (no header, missing columns, not UTF-8)."""


def read_csv(csv_path: str) -> tuple[dict, list]:
    """(column name -> index, data rows). Header names are compared trimmed and lower-case."""
    try:
        with open(csv_path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
    except UnicodeDecodeError:
        raise CsvFormatError("%s is not UTF-8. In Excel use Save As > 'CSV UTF-8'; "
                             "Google Sheets downloads are already UTF-8." % csv_path)
    if not rows:
        raise CsvFormatError("%s is empty" % csv_path)
    columns = {}
    for index, name in enumerate(rows[0]):
        columns.setdefault(name.strip().lower(), index)  # first column wins if a name repeats
    if "key" not in columns:
        raise CsvFormatError("no 'key' column in %s (found: %s)" % (csv_path, ", ".join(rows[0])))
    if not any(header in columns for header, _field, _name in LANG_COLUMNS):
        raise CsvFormatError("no 'nyanja' or 'bemba' column in %s" % csv_path)
    return columns, rows[1:]


def check_english_and_keys(before: dict, after: dict) -> None:
    """Safety net: the keys and the English must be exactly what they were. An explicit raise,
    not assert (python -O removes asserts)."""
    if list(after) != list(before):
        raise RuntimeError("key list changed: refusing to write")
    for key, entry in after.items():
        for field in ENGLISH_FIELDS:
            if entry.get(field) != before[key].get(field):
                raise RuntimeError("English changed for %s: refusing to write" % key)


def import_csv(csv_path: str, json_path: str, dry_run: bool = False) -> dict:
    """Copy the filled cells into the JSON. Returns the summary (see print_summary)."""
    with open(json_path, encoding="utf-8") as f:
        table = json.load(f)
    before = copy.deepcopy(table)
    columns, rows = read_csv(csv_path)

    def cell(row: list, name: str) -> str:
        index = columns.get(name)
        return row[index].strip() if index is not None and index < len(row) else ""

    summary = {field: {"imported": 0, "unchanged": 0, "skipped": 0, "unknown": 0}
               for _header, field, _name in LANG_COLUMNS}
    summary["source_updated"] = 0
    summary["unknown_keys"] = []
    summary["duplicate_keys"] = []
    seen = set()
    for row in rows:
        key = cell(row, "key")
        if not key:
            continue                                    # blank line
        if key in seen:
            summary["duplicate_keys"].append(key)       # only the first row of a key counts
            continue
        seen.add(key)
        entry = table.get(key)
        for header, field, _name in LANG_COLUMNS:
            if header not in columns:
                continue
            value = cell(row, header)
            if entry is None:
                if value:
                    summary[field]["unknown"] += 1
            elif not value:
                summary[field]["skipped"] += 1          # empty cell: existing text kept
            elif value == entry.get(field):
                summary[field]["unchanged"] += 1
            else:
                entry[field] = value
                summary[field]["imported"] += 1
        if entry is None:
            summary["unknown_keys"].append(key)
            continue
        source = cell(row, "source")
        if source and source != entry.get("source"):
            entry["source"] = source
            summary["source_updated"] += 1

    check_english_and_keys(before, table)
    summary["changed"] = table != before
    summary["written"] = summary["changed"] and not dry_run
    if summary["written"]:
        tmp = json_path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(table, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, json_path)                      # all or nothing
    return summary


def print_summary(summary: dict, json_path: str) -> None:
    for _header, field, name in LANG_COLUMNS:
        s = summary[field]
        print("%-7s %d imported, %d unchanged, %d skipped (empty), %d unknown key"
              % (name + ":", s["imported"], s["unchanged"], s["skipped"], s["unknown"]))
    print("Source: %d updated" % summary["source_updated"])
    if summary["unknown_keys"]:
        print("Unknown keys (not in translations.json, skipped): "
              + ", ".join(summary["unknown_keys"]))
    if summary["duplicate_keys"]:
        print("Duplicate keys (only the first row used): " + ", ".join(summary["duplicate_keys"]))
    if summary["written"]:
        print("Saved %s" % json_path)
    elif summary["changed"]:
        print("Dry run: %s not changed" % json_path)
    else:
        print("Nothing new: %s not changed" % json_path)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Import a filled CSV into translations.json.")
    parser.add_argument("--csv", default=DEFAULT_CSV, help="filled CSV to read")
    parser.add_argument("--json", default=DEFAULT_JSON, help="translation table to update")
    parser.add_argument("--dry-run", action="store_true", help="show the summary, write nothing")
    args = parser.parse_args(argv)
    try:
        summary = import_csv(args.csv, args.json, args.dry_run)
    except (OSError, ValueError, RuntimeError) as err:  # CsvFormatError is a ValueError
        print("Import failed (nothing written): %s" % err)
        return 1
    print_summary(summary, args.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
