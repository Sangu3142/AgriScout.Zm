"""Language toggle: scout/i18n.py t() fallback rules + data/translations.json kept in sync."""

import json
import os
import re

import pytest

from scout import card, config, i18n
from scout.i18n import Text

TABLE = {
    "status.action": {"en_short": "Remove from batch", "en_detail": "Remove", "ny": "NY-remove",
                      "bem": "", "source": "test"},
    "status.healthy": {"en_short": "Good – keep", "en_detail": "Good", "ny": "", "bem": "",
                       "source": ""},
}


def real_table():
    with open(i18n.TRANSLATIONS_PATH, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- t(): the display rule

def test_english_shows_en_detail_only():
    assert i18n.t("status.action", "en", table=TABLE) == Text("Remove", "")


def test_filled_local_phrase_shows_big_with_english_small():
    assert i18n.t("status.action", "ny", table=TABLE) == Text("NY-remove", "Remove")


@pytest.mark.parametrize("lang", ["ny", "bem"])
def test_empty_local_phrase_falls_back_to_english(lang):
    assert i18n.t("status.healthy", lang, table=TABLE) == Text("Good", "")


def test_empty_bemba_falls_back_even_when_nyanja_is_filled():
    assert i18n.t("status.action", "bem", table=TABLE) == Text("Remove", "")


def test_whitespace_only_counts_as_empty():
    table = {"k": {"en_detail": "Good", "ny": "   "}}
    assert i18n.t("k", "ny", table=table) == Text("Good", "")


@pytest.mark.parametrize("lang", ["fr", "", None, "NY"])
def test_unknown_language_is_english(lang):
    assert i18n.t("status.action", lang, table=TABLE) == Text("Remove", "")
    assert i18n.normalise_lang(lang) == "en"


def test_known_languages():
    assert i18n.LANGS == ("en", "ny", "bem")
    assert [i18n.normalise_lang(x) for x in i18n.LANGS] == list(i18n.LANGS)


def test_unknown_key_never_raises():
    assert i18n.t("no.such.key", "ny", table=TABLE) == Text("no.such.key", "")
    assert i18n.t("no.such.key", "ny", english="Spoiled maize", table=TABLE) == \
        Text("Spoiled maize", "")


def test_callers_english_wins_over_en_detail():
    # e.g. the database row's text: the small English line must match what EN shows
    assert i18n.t("status.action", "ny", english="Remove!", table=TABLE) == \
        Text("NY-remove", "Remove!")
    assert i18n.t("status.action", "en", english="Remove!", table=TABLE) == Text("Remove!", "")


def test_broken_entry_is_ignored():
    assert i18n.t("k", "ny", english="Good", table={"k": "not a dict"}) == Text("Good", "")


# ---------------------------------------------------------------- load(): file handling

def test_missing_file_means_english(tmp_path):
    path = str(tmp_path / "nope.json")
    assert i18n.load(path) == {}
    assert i18n.t("status.action", "ny", english="Remove", table=i18n.load(path)) == \
        Text("Remove", "")


@pytest.mark.parametrize("content", ["{not json", "[1, 2]", ""])
def test_broken_file_means_english(tmp_path, content):
    path = tmp_path / "t.json"
    path.write_text(content, encoding="utf-8")
    assert i18n.load(str(path)) == {}


def test_reloads_when_the_file_changes(tmp_path):
    path = tmp_path / "t.json"
    path.write_text(json.dumps(TABLE), encoding="utf-8")
    assert i18n.load(str(path))["status.healthy"]["ny"] == ""
    changed = json.loads(json.dumps(TABLE))
    changed["status.healthy"]["ny"] = "NY-good"
    path.write_text(json.dumps(changed), encoding="utf-8")
    st = os.stat(path)
    os.utime(path, (st.st_atime, st.st_mtime + 5))  # a clearly newer modification time
    assert i18n.load(str(path))["status.healthy"]["ny"] == "NY-good"


# ---------------------------------------------------------------- html()

def test_html_one_line_is_plain_escaped_text():
    assert str(i18n.html(Text("Good", ""))) == "Good"
    assert str(i18n.html(Text("<b>x</b>", ""))) == "&lt;b&gt;x&lt;/b&gt;"


def test_html_two_lines_escapes_both():
    out = str(i18n.html(Text("<i>ny</i>", "A & B")))
    assert out == ('<span class="tr-main">&lt;i&gt;ny&lt;/i&gt;</span>'
                   '<span class="tr-sub">A &amp; B</span>')


# ---------------------------------------------------------------- data/translations.json

def test_every_entry_has_the_five_fields():
    table = real_table()
    assert table
    for key, entry in table.items():
        assert set(entry) == set(i18n.FIELDS), key
        assert all(isinstance(entry[f], str) for f in i18n.FIELDS), key
        assert entry["en_short"] and entry["en_detail"], key


def test_en_short_is_two_to_five_words():
    for key, entry in real_table().items():
        words = [w for w in re.split(r"\s+", entry["en_short"]) if w not in ("–", "-")]
        assert 2 <= len(words) <= 5, (key, entry["en_short"])


def test_results_and_advice_match_the_knowledge_base():
    """en_detail is the English we already show: it must not drift from the seed."""
    table = real_table()
    with open(config.CONDITIONS_SEED, encoding="utf-8") as f:
        conditions = json.load(f)["conditions"]
    for c in conditions:
        assert table["result." + c["id"]]["en_detail"] == c["name"]
        for field, _title, _icon in card.ADVICE_SECTIONS:
            assert table["advice.%s.%s" % (c["id"], field)]["en_detail"] == c[field]
    # nothing left over from a condition that was removed from the seed
    ids = {c["id"] for c in conditions}
    for key in table:
        if key.startswith(("result.", "advice.")):
            assert key.split(".")[1] in ids, key


def test_status_and_card_texts_match_card_py():
    table = real_table()
    for status, words in card.STATUS_TEXT.items():
        assert table["status." + status]["en_detail"] == words
    for field, title, _icon in card.ADVICE_SECTIONS:
        assert table["section." + field]["en_detail"] == title
    assert table["uncertain.heading"]["en_detail"] == card.UNCERTAIN_HEADING
    assert table["uncertain.advice"]["en_detail"] == card.UNCERTAIN_ADVICE
    assert table["no_produce.heading"]["en_detail"] == card.NO_PRODUCE_HEADING
    assert table["no_produce.text"]["en_detail"] == card.NO_PRODUCE_TEXT


def test_pump_keys_present():
    table = real_table()
    for key in ("pump.on", "pump.off", "pump.lockout"):
        assert table[key]["en_detail"], key
