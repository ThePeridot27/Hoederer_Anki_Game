"""Build a browser preview of the game UI with a mock bridge (no Anki needed).

    python tools/preview/build_preview.py && python -m http.server -d . 8765
    open http://localhost:8765/tools/preview/index.html
"""
import json
import re
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "addon"))
from hoederer import fields, text  # noqa: E402
from hoederer.seal import read_sealed  # noqa: E402

FIELDS = ["Optimized-Voc-Index", "Vocabulary-Kanji", "Vocabulary-Furigana", "Vocabulary-Kana", "Vocabulary-English",
          "Vocabulary-Audio", "Vocabulary-Pos", "Caution", "Expression", "Reading", "Sentence-Kana", "Sentence-English",
          "Sentence-Clozed", "Sentence-Audio", "Notes", "Core-Index", "Optimized-Sent-Index", "Frequency", "Tags"]


def payloads():
    _, m = fields.detect(FIELDS)
    out = []
    with open(os.path.join(ROOT, "tests", "fixtures", "core2000_sample.txt"), encoding="utf-8") as f:
        rows = [l.rstrip("\n").split("\t") for l in f if not l.startswith("#")]
    for i, row in enumerate(rows):
        note = dict(zip(FIELDS, row))
        g = lambda role: note.get(m.get(role, ""), "")
        word = text.plain(g("word")); readings = text.split_readings(g("reading"))
        out.append({
            "cid": 1000 + i, "nid": 5000 + i, "kind": "review", "leech": "leech" in note.get("Tags", ""), "lapses": 0,
            "reps": 6, "interval": 20, "difficulty": 5.1, "flag": 0, "profile": "Core 2000", "word": word,
            "word_furigana": text.furigana_html(g("word_furigana")), "readings": readings, "alt_readings": [],
            "kana_only": text.normalize_reading(word) in [text.normalize_reading(r) for r in readings],
            "meaning": text.sanitize(g("meaning")), "pos": text.plain(g("pos")), "caution": text.plain(g("caution")),
            "word_audio": [], "sentence": text.furigana_base(g("sentence")),
            "sentence_furigana": text.furigana_html(g("sentence_furigana")), "sentence_english": text.sanitize(g("sentence_english")),
            "sentence_clozed": text.furigana_html(g("sentence_clozed")), "sentence_audio": [],
        })
    return out


def main():
    web = "../../addon/web/"
    with open(os.path.join(ROOT, "addon", "web", "body.html"), encoding="utf-8") as f:
        body = f.read()
    with open(os.path.join(ROOT, "addon", "content", "lines_m1.json"), encoding="utf-8") as f:
        lines = json.load(f)
    story_path = os.path.join(ROOT, "addon", "story", "story.sealed")
    story = json.loads(read_sealed(story_path)) if os.path.exists(story_path) else None
    with open(os.path.join(ROOT, "addon", "hoederer", "window.py"), encoding="utf-8") as f:
        version = re.search(r'VERSION = "([^"]+)"', f.read()).group(1)
    data = {"cards": payloads(), "lines": lines, "story": story, "version": version}
    with open(os.path.join(ROOT, "tools", "preview", "mock_data.js"), "w", encoding="utf-8") as f:
        f.write("window.MOCK_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n")
    css = "".join(f'<link rel="stylesheet" href="{web}css/{n}">' for n in ("fonts.css", "game.css"))
    js = "".join(f'<script src="{p}"></script>' for p in (
        "mock_data.js", "mock_bridge.js", web + "vendor/wanakana.min.js", web + "vendor/ink.js", web + "js/bridge.js", web + "js/checker.js",
        web + "js/sfx.js", web + "js/embers.js", web + "js/unease.js", web + "js/scene.js", web + "js/app.js"))
    html = f"<!doctype html><html><head><meta charset='utf-8'><title>Preview</title>{css}</head><body>{body}{js}" \
           "<script>window.addEventListener('load',function(){Game.boot(window.__mockBoot())});</script></body></html>"
    with open(os.path.join(ROOT, "tools", "preview", "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print("preview written")


if __name__ == "__main__":
    main()
