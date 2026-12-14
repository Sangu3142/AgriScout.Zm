"""tools/translations_export.py + tools/translations_import.py (the translators' CSV round trip).

Every test works on a copy of data/translations.json in pytest's tmp_path, with explicit paths:
the real file is never written.
"""

import csv
import importlib.util
import json
import os

import pytest

from conftest import english_only_table

TOOLS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")


def load_tool(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(TOOLS_DIR, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


export_tool = load_tool("translations_export")
import_tool = load_tool("translations_import")


@pytest.fixture
def paths(tmp_path):
    """(json copy, csv path) in the temp folder. The copy has the real English fields but
    empty ny / bem / source, so counts never depend on what the team has translated so far."""
    json_path = str(tmp_path / "translations.json")
    with open(json_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(english_only_table(), f, ensure_ascii=False, indent=2)  # same layout as the tool
        f.write("\n")
    return json_path, str(tmp_path / "translations.csv")


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def write_csv(path, rows, encoding="utf-8"):
    with open(path, "w", encoding=encoding, newline="") as f:
        csv.writer(f).writerows(rows)


def exported_rows(paths):
    json_path, csv_path = paths
    assert export_tool.main(["--json", json_path, "--csv", csv_path]) == 0
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


# ---------------------------------------------------------------- export

def test_export_columns_rows_and_bom(paths):
    json_path, csv_path = paths
    rows = exported_rows(paths)
    table = read_json(json_path)
    assert rows[0] == ["key", "en_short", "nyanja", "bemba", "source", "notes"]
    assert len(rows) == 1 + len(table) == 41
    assert read_bytes(csv_path).startswith(b"\xef\xbb\xbf")     # BOM: Excel reads UTF-8
    by_key = {r[0]: r for r in rows[1:]}
    assert list(by_key) == list(table)                           # same order as the JSON
    for key, entry in table.items():
        assert by_key[key] == [key, entry["en_short"], entry["ny"], entry["bem"],
                               entry["source"], entry["en_detail"]]


def test_export_never_overwrites_without_force(paths, capsys):
    json_path, csv_path = paths
    with open(csv_path, "w", encoding="utf-8") as f:
        f.write("a translator's work")
    assert export_tool.main(["--json", json_path, "--csv", csv_path]) == 1
    assert "not overwritten" in capsys.readouterr().out
    assert read_bytes(csv_path) == b"a translator's work"
    assert export_tool.main(["--json", json_path, "--csv", csv_path, "--force"]) == 0
    assert read_bytes(csv_path).startswith(b"\xef\xbb\xbfkey,")


def test_export_only_reads_the_json(paths):
    json_path, _ = paths
    before = read_bytes(json_path)
    exported_rows(paths)
    assert read_bytes(json_path) == before


# ---------------------------------------------------------------- import: round trip

def fill(rows, key, nyanja="", bemba="", source=""):
    for row in rows:
        if row[0] == key:
            row[2], row[3], row[4] = nyanja or row[2], bemba or row[3], source or row[4]


def test_round_trip_imports_filled_cells_only(paths, capsys):
    json_path, csv_path = paths
    before = read_json(json_path)
    rows = exported_rows(paths)
    fill(rows, "status.action", nyanja="NY-a", bemba="BEM-a", source="test translator")
    fill(rows, "soil.ok", bemba="BEM-ok")
    write_csv(csv_path, rows, encoding="utf-8-sig")
    assert import_tool.main(["--csv", csv_path, "--json", json_path]) == 0
    after = read_json(json_path)
    assert after["status.action"]["ny"] == "NY-a" and after["status.action"]["bem"] == "BEM-a"
    assert after["status.action"]["source"] == "test translator"
    assert after["soil.ok"]["bem"] == "BEM-ok" and after["soil.ok"]["ny"] == ""
    assert list(after) == list(before)                           # no key added / deleted
    for key in before:
        for field in ("en_short", "en_detail"):
            assert after[key][field] == before[key][field]       # English never changed
    out = capsys.readouterr().out
    assert "Nyanja: 1 imported, 0 unchanged, 39 skipped (empty), 0 unknown key" in out
    assert "Bemba:  2 imported, 0 unchanged, 38 skipped (empty), 0 unknown key" in out
    assert "Source: 1 updated" in out and "Saved" in out
    assert not os.path.exists(json_path + ".tmp")


def test_import_keeps_the_json_layout(paths):
    json_path, csv_path = paths
    rows = exported_rows(paths)
    fill(rows, "status.healthy", nyanja="NY – ü")                # non-ASCII stays readable
    write_csv(csv_path, rows)
    import_tool.main(["--csv", csv_path, "--json", json_path])
    text = read_bytes(json_path).decode("utf-8")
    assert '"ny": "NY – ü"' in text and text.endswith("}\n") and '\n  "status.healthy": {' in text


# ---------------------------------------------------------------- import: CSV variants

def test_csv_without_bom_like_google_sheets(paths):
    json_path, csv_path = paths
    write_csv(csv_path, [["key", "nyanja"], ["status.action", "NY-a"]], encoding="utf-8")
    assert not read_bytes(csv_path).startswith(b"\xef\xbb\xbf")
    assert import_tool.main(["--csv", csv_path, "--json", json_path]) == 0
    assert read_json(json_path)["status.action"]["ny"] == "NY-a"


def test_columns_found_by_name_any_order_case_and_extras(paths):
    json_path, csv_path = paths
    write_csv(csv_path, [[" BEMBA ", "comment", "Source", " Nyanja", "KEY"],
                         ["BEM-a", "ignored", "src", "NY-a", "status.action"]])
    assert import_tool.main(["--csv", csv_path, "--json", json_path]) == 0
    entry = read_json(json_path)["status.action"]
    assert (entry["ny"], entry["bem"], entry["source"]) == ("NY-a", "BEM-a", "src")
    assert entry["en_detail"] == "Remove"


def test_only_a_bemba_column(paths, capsys):
    json_path, csv_path = paths
    write_csv(csv_path, [["key", "bemba"], ["soil.dry", "BEM-dry"]])
    assert import_tool.main(["--csv", csv_path, "--json", json_path]) == 0
    assert read_json(json_path)["soil.dry"]["bem"] == "BEM-dry"
    assert "Nyanja: 0 imported, 0 unchanged, 0 skipped (empty), 0 unknown key" in \
        capsys.readouterr().out


def test_short_rows_count_as_empty_cells(paths):
    json_path, csv_path = paths
    write_csv(csv_path, [["key", "nyanja", "bemba"], ["status.action"], [], ["soil.ok", "NY-ok"]])
    assert import_tool.main(["--csv", csv_path, "--json", json_path]) == 0
    assert read_json(json_path)["soil.ok"]["ny"] == "NY-ok"


# ---------------------------------------------------------------- import: never removes anything

def test_empty_cell_keeps_an_existing_translation(paths):
    json_path, csv_path = paths
    write_csv(csv_path, [["key", "nyanja", "source"], ["status.action", "NY-a", "first"]])
    import_tool.main(["--csv", csv_path, "--json", json_path])
    write_csv(csv_path, [["key", "nyanja", "source"], ["status.action", "", ""]])
    import_tool.main(["--csv", csv_path, "--json", json_path])
    entry = read_json(json_path)["status.action"]
    assert entry["ny"] == "NY-a" and entry["source"] == "first"


def test_keys_missing_from_the_csv_are_untouched(paths):
    json_path, csv_path = paths
    before = read_json(json_path)
    write_csv(csv_path, [["key", "nyanja"], ["status.action", "NY-a"]])
    import_tool.main(["--csv", csv_path, "--json", json_path])
    after = read_json(json_path)
    assert list(after) == list(before)
    assert {k: v for k, v in after.items() if k != "status.action"} == \
        {k: v for k, v in before.items() if k != "status.action"}


def test_unknown_and_duplicate_keys_are_reported_and_skipped(paths, capsys):
    json_path, csv_path = paths
    before = read_json(json_path)
    write_csv(csv_path, [["key", "nyanja", "bemba"],
                         ["status.actoin", "NY-typo", ""],              # typo
                         ["new.key", "NY-new", "BEM-new"],              # not in the JSON
                         ["status.action", "NY-first", ""],
                         ["status.action", "NY-second", ""]])           # duplicate
    assert import_tool.main(["--csv", csv_path, "--json", json_path]) == 0
    after = read_json(json_path)
    assert "status.actoin" not in after and "new.key" not in after
    assert list(after) == list(before)
    assert after["status.action"]["ny"] == "NY-first"
    out = capsys.readouterr().out
    assert "Nyanja: 1 imported, 0 unchanged, 0 skipped (empty), 2 unknown key" in out
    assert "Bemba:  0 imported, 0 unchanged, 1 skipped (empty), 1 unknown key" in out
    assert "Unknown keys (not in translations.json, skipped): status.actoin, new.key" in out
    assert "Duplicate keys (only the first row used): status.action" in out


# ---------------------------------------------------------------- import: errors write nothing

@pytest.mark.parametrize("rows, message", [
    ([["id", "nyanja"], ["status.action", "x"]], "no 'key' column"),
    ([["key", "english"], ["status.action", "x"]], "no 'nyanja' or 'bemba' column"),
    ([], "is empty"),
])
def test_bad_csv_writes_nothing(paths, capsys, rows, message):
    json_path, csv_path = paths
    before = read_bytes(json_path)
    write_csv(csv_path, rows)
    assert import_tool.main(["--csv", csv_path, "--json", json_path]) == 1
    out = capsys.readouterr().out
    assert "Import failed (nothing written)" in out and message in out
    assert read_bytes(json_path) == before


def test_non_utf8_csv_gives_a_clear_message(paths, capsys):
    json_path, csv_path = paths
    before = read_bytes(json_path)
    with open(csv_path, "wb") as f:
        f.write("key,nyanja\r\nstatus.action,Mwaswéra\r\n".encode("cp1252"))  # Excel "CSV"
    assert import_tool.main(["--csv", csv_path, "--json", json_path]) == 1
    assert "is not UTF-8" in capsys.readouterr().out
    assert read_bytes(json_path) == before


def test_safety_net_refuses_an_english_change():
    before = {"k": {"en_short": "a", "en_detail": "b", "ny": ""}}
    with pytest.raises(RuntimeError, match="English changed"):
        import_tool.check_english_and_keys(before, {"k": {"en_short": "a", "en_detail": "X"}})
    with pytest.raises(RuntimeError, match="key list changed"):
        import_tool.check_english_and_keys(before, {})


# ---------------------------------------------------------------- import: no needless writes

def test_dry_run_writes_nothing(paths, capsys):
    json_path, csv_path = paths
    before = read_bytes(json_path)
    write_csv(csv_path, [["key", "nyanja"], ["status.action", "NY-a"]])
    assert import_tool.main(["--csv", csv_path, "--json", json_path, "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "1 imported" in out and "Dry run" in out
    assert read_bytes(json_path) == before and not os.path.exists(json_path + ".tmp")


def test_nothing_new_does_not_rewrite_the_file(paths, capsys):
    json_path, csv_path = paths
    write_csv(csv_path, [["key", "nyanja"], ["status.action", "NY-a"]])
    import_tool.main(["--csv", csv_path, "--json", json_path])
    st = os.stat(json_path)
    os.utime(json_path, (st.st_atime, st.st_mtime - 100))       # an old time we can recognise
    old_mtime = os.stat(json_path).st_mtime
    import_tool.main(["--csv", csv_path, "--json", json_path])
    out = capsys.readouterr().out
    assert "0 imported, 1 unchanged" in out and "Nothing new" in out
    assert os.stat(json_path).st_mtime == old_mtime


def test_exported_csv_imports_as_no_change(paths, capsys):
    """Export then import straight back: nothing changes (all cells empty = skipped)."""
    json_path, csv_path = paths
    before = read_bytes(json_path)
    exported_rows(paths)
    assert import_tool.main(["--csv", csv_path, "--json", json_path]) == 0
    assert "Nothing new" in capsys.readouterr().out
    assert read_bytes(json_path) == before
