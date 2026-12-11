"""Text helpers: cleaning card fields for display and for answer checking.

Pure Python, no Anki imports, so it can be unit-tested anywhere.
"""

from __future__ import annotations

import html
import re

SOUND_RE = re.compile(r"\[sound:([^\]]+)\]")
TAG_RE = re.compile(r"<\s*(/?)\s*([a-zA-Z0-9]+)[^>]*?>")
ANY_TAG_RE = re.compile(r"<[^>]*>")
# Anki's own furigana syntax: "漢字[かんじ]", with an optional leading space as delimiter.
FURI_RE = re.compile(r" ?([^ >\[\]]+?)\[([^\]]+)\]")
ALLOWED_TAGS = {"b", "i", "u", "br", "ruby", "rt", "rb"}
READING_SPLIT_RE = re.compile(r"[、,，・/／;；]|\s+or\s+")
STRIP_MARKS_RE = re.compile(r"[〜~\s　。.！!？?「」()（）]")


def sounds(value: str) -> list[str]:
    """Filenames referenced by [sound:...] tags."""
    return SOUND_RE.findall(value or "")


def sanitize(value: str) -> str:
    """Keep only simple formatting tags; drop every attribute and every other tag."""
    value = SOUND_RE.sub("", value or "")

    def repl(m: re.Match) -> str:
        closing, tag = m.group(1), m.group(2).lower()
        if tag not in ALLOWED_TAGS:
            return ""
        if tag == "br":
            return "<br>"
        return f"<{closing}{tag}>"

    return TAG_RE.sub(repl, value).strip()


def plain(value: str) -> str:
    """Field text without tags, sounds or entities, whitespace collapsed."""
    value = SOUND_RE.sub("", value or "")
    value = ANY_TAG_RE.sub("", value)
    value = html.unescape(value).replace(" ", " ")
    return re.sub(r"\s+", " ", value).strip()


def furigana_html(value: str) -> str:
    """Convert Anki furigana syntax to <ruby> markup (after sanitizing)."""
    clean = sanitize(value)
    return FURI_RE.sub(lambda m: f"<ruby>{m.group(1)}<rt>{m.group(2)}</rt></ruby>", clean)


def furigana_base(value: str) -> str:
    """Drop the bracketed readings, keeping only the base text."""
    return FURI_RE.sub(lambda m: m.group(1), sanitize(value))


def kata_to_hira(value: str) -> str:
    out = []
    for ch in value:
        code = ord(ch)
        if 0x30A1 <= code <= 0x30F6:
            out.append(chr(code - 0x60))
        else:
            out.append(ch)
    return "".join(out)


def normalize_reading(value: str) -> str:
    """Loose form used to compare readings: hiragana, no marks or spaces."""
    return STRIP_MARKS_RE.sub("", kata_to_hira(plain(value)))


def split_readings(value: str) -> list[str]:
    """All accepted readings in a reading field, cleaned, in order, unique."""
    raw = plain(value)
    parts = [p.strip() for p in READING_SPLIT_RE.split(raw)]
    seen: list[str] = []
    for part in parts:
        part = STRIP_MARKS_RE.sub("", part)
        if part and part not in seen:
            seen.append(part)
    return seen
