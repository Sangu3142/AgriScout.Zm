"""User-visible text in English, Nyanja (ny) and Bemba (bem), from data/translations.json.

Each key in the file: {"en_short", "en_detail", "ny", "bem", "source"}.
  en_short   a brief English phrase (2-5 words): what the translators translate
  en_detail  the full English text the app already shows
  ny / bem   the brief local phrase, filled by a human translator (empty until then)
  source     who translated / checked it

The rule (t()):
  English            -> en_detail only
  Nyanja / Bemba     -> the local phrase (big) with en_detail underneath (small)
  local phrase empty -> English, exactly as if EN was chosen

The file is only read, never fetched: the app stays offline. Nothing here writes files.
The phone page (robot/web/app.js) has its own t() with the same rule: keep them in sync.
"""

import json
import os
from typing import NamedTuple, Optional

from markupsafe import Markup, escape

from scout import config

LANGS = ("en", "ny", "bem")
LANG_LABELS = {"en": "EN", "ny": "NY", "bem": "BEM"}  # toggle button text
DEFAULT_LANG = "en"
FIELDS = ("en_short", "en_detail", "ny", "bem", "source")
TRANSLATIONS_PATH = os.path.join(config.DATA_DIR, "translations.json")


class Text(NamedTuple):
    main: str      # shown big
    sub: str = ""  # shown small underneath ("" = one line only)


# path -> (modification time, table). Re-read only when the file changes, so a CSV import is
# picked up without restarting the GUI.
_cache: dict = {}


def load(path: str = TRANSLATIONS_PATH) -> dict:
    """The translation table, or {} if the file is missing or broken (then all text is English)."""
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        return {}
    cached = _cache.get(path)
    if cached and cached[0] == mtime:
        return cached[1]
    try:
        with open(path, encoding="utf-8") as f:
            table = json.load(f)
    except (OSError, ValueError):
        table = {}
    if not isinstance(table, dict):
        table = {}
    _cache[path] = (mtime, table)
    return table


def normalise_lang(value) -> str:
    """A saved / sent language, or "en" if it is not one we know."""
    return value if value in LANGS else DEFAULT_LANG


def t(key: str, lang: str, english: Optional[str] = None, table: Optional[dict] = None) -> Text:
    """The text for `key` in `lang`.

    english: the English text the caller already has (e.g. from the database row). It wins over
    the file's en_detail, so the small English line always matches what EN would show.
    Unknown key: the English text (or the key itself) - never an error.
    """
    if table is None:
        table = load()
    entry = table.get(key)
    if not isinstance(entry, dict):
        entry = {}
    if english is None:
        english = entry.get("en_detail") or key
    if lang in LANGS and lang != "en":
        local = entry.get(lang)
        if isinstance(local, str) and local.strip():
            return Text(local.strip(), english)
    return Text(english, "")


def html(text: Text) -> Markup:
    """Text as HTML. One line: just the escaped text (identical to the English page). Two lines:
    <span class="tr-main">local</span><span class="tr-sub">English</span>. Always escaped."""
    if not text.sub:
        return escape(text.main)
    return Markup('<span class="tr-main">%s</span><span class="tr-sub">%s</span>') % (
        text.main, text.sub)
