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


def maps(story):
    """Campaign-map payloads from the real StoryBook, for a few preview scenarios (?map=...)."""
    if not story:
        return {}
    import tempfile
    from anki.collection import Collection  # noqa: F401  (import order)
    from hoederer.state import GameState
    from hoederer.story import StoryBook
    out = {}
    ids = [s["id"] for s in sorted(story["scenes"], key=lambda s: s["order"])]
    siege = {"started": True, "broken": False, "initial": 1323, "kept": 300, "lost": 250, "today": 0, "cap": 150}
    for name, seen, unlocked, supplies, kept in (
        ("early", 2, 2, 214, 300), ("ready", 2, 3, 184, 300), ("locked", 3, 3, 214, 120), ("short", 2, 2, 12, 300),
        ("first", 1, 1, 214, 300), ("you", 3, 3, 125, 300), ("march", 10, 11, 214, 0), ("far", 14, 14, 214, 0), ("town", 16, 17, 214, 0), ("valley", 19, 19, 214, 0),
    ):
        with tempfile.TemporaryDirectory() as tmp:
            st = GameState(tmp)
            book = StoryBook(os.path.join(ROOT, "addon", "story", "story.sealed"), st)
            st.data["supplies"] = supplies
            for i, sid in enumerate(ids[:unlocked]):
                st.data["story"]["unlocked"][sid] = 590 + i
                if i < seen:
                    st.data["story"]["seen"][sid] = 590 + i
            sg = dict(siege, kept=kept, lost=kept, broken=kept == 0)
            out[name] = {"map": book.map(600, sg), "due": book.due(600, sg), "seen": ids[:seen]}
    return out


def chests():
    """Real chest payloads (?chest=empty | some | full), so the preview can't drift from the add-on."""
    import tempfile
    from anki.collection import Collection  # noqa: F401  (import order)
    from hoederer import chest
    from hoederer.state import GameState
    margins = chest.load_margins(os.path.join(ROOT, "addon", "story", "margins.sealed"))
    out = {}
    for name, days, kit, supplies in (("empty", 1, [], 35), ("some", 11, ["ribbon", "lamp", "kettle"], 214), ("full", 60, [i["id"] for i in chest.ITEMS], 640)):
        with tempfile.TemporaryDirectory() as tmp:
            st = GameState(tmp)
            st.data["supplies"] = supplies
            st.data["kit"] = {k: 1 for k in kit}
            for d in range(days):
                st.day(500 + d).update(studies_cards=30, studies_answered=30, answered=30, tracked=True)
            for m in margins[: max(0, days // 3 - 1)]:
                st.data["margins_read"].append(m["id"])
            out[name] = chest.payload(st, margins)
    return out


def stalls():
    """Real payloads of Dagmar's stall (?stores=empty | some | full | march | out | news | letter), from the add-on's own rules."""
    import tempfile
    sys.path.insert(0, os.path.join(ROOT, "addon"))
    from hoederer import stores
    from hoederer.state import GameState
    script = stores.load_road(os.path.join(ROOT, "addon", "story", "road.sealed"))
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("empty", "some", "full", "march", "out", "news", "letter"):
            st, kit = GameState(os.path.join(tmp, "s" + name)), {"empty": [], "full": list(stores.LASTING)}.get(name, ["ribbon", "lamp", "kettle", "board", "pins", "slips", "index", "almanac"])
            st.data["created"], st.data["supplies"] = 1_760_000_000, {"empty": 35, "full": 640}.get(name, 214)
            st.data["kit"] = {i: 1 for i in kit}
            day, s = 600, st.data["stores"]
            for cid in range(1, 13):
                st.record_answer(day, rating="good", reading_right=False, typo=False, override=False, time_ms=60_000, momentum=0, track="studies", cid=cid, kind="new", now=day * 86400 + cid * 60)
            if name != "empty":
                s["satchel"] = {"tea": 1, "candle": 1, "shield": 1}
                s["finds"] = {f["id"]: 1 for f in script["finds"][:: 1 if name == "full" else 4]}
            if name in ("full", "march"):
                s["order"], s["candle_ms"], st.day(day)["st"]["sledge"] = {"kind": "new", "day": day, "base": 3}, 13 * 60_000, True
            if name in ("out", "news"):
                road, sign = stores.ROADS[1], stores.sign_of(st, day)["need"]
                stores.send(st, "road", [road["need"], sign], day, script, True)
            if name == "letter":
                s["letter"] = {"text": "Start with the long ones, and don't mix up the two kinds of conditioning again.", "day": day - 1}
            out[name] = stores.payload(st, day + (1 if name == "news" else 0), script, name != "empty")
            out[name]["supplies_now"] = st.data["supplies"]
    return out


def mind(cards):
    """What reflection.py sends (?state=siege | campaign), for the player's real words with made-up memories, and a shelf of
    made-up topics. The sorting, the places and their spots are the add-on's own."""
    import math
    import random
    from hoederer import reflection as rf
    with open(os.path.join(ROOT, "story", "deck_words.tsv"), encoding="utf-8") as f:
        rows = [line.rstrip("\n").split("\t") for line in f]
    mine = {c["word"]: c["nid"] for c in cards}
    fam = rf.families([(r[1], r[2]) for r in rows], rf.load_parts())
    ranked = sorted(fam, key=lambda k: -len(fam[k]))
    spots = rf.lay_out({k: len(fam[k]) for k in ranked}, {}, 11)
    out = {}
    for state in ("siege", "campaign"):
        rand, places = random.Random(7), []
        def light(care, new, counting):
            u = rand.random()
            if new:
                return ["n", 0, 0, 0]
            if counting and u > 0.12:
                return ["u", 9, 180, 0.154] if u > 0.30 else ["l", 0, 0, 0] if u > 0.21 else ["h", round(rand.uniform(12, 60), 1), round(rand.uniform(0, 6), 1), 0.154]
            if u < 0.35 + 0.6 * care:
                return ["h", round(math.exp(rand.gauss(3.0 + 1.7 * care, 0.9)), 1), round(rand.expovariate(1 / (7 + 38 * (1 - care))), 1), 0.154]
            return ["c", 1.2, 0.3, 0.154] if u < 0.6 + 0.38 * care else ["l", 0, 0, 0]
        for j, k in enumerate(ranked):
            care = rand.betavariate(1.1, 0.9)
            places.append({"key": k, "title": k.lstrip("~"), "kana": k.startswith("~"), "r": round(rf.radius(len(fam[k])), 2), **spots[k],
                           "kind": "station" if k.startswith("~") else rf.KINDS[j % len(rf.KINDS)],
                           "words": [[mine.get(rows[i][1], 20000 + i), rows[i][1], rows[i][2], rows[i][3], *light(care, i >= 1415, state == "siege")] for i in sorted(fam[k])]})
        topics = ["01 Uvod v svetovanje", "02 Osnovne veščine", "03 Teoretski pristopi", "04 Transakcijska analiza", "05 Razvojna psihologija", "06 Navezanost", "07 Krizno svetovanje", "08 Etika in meje",
                  "09 Skupinska dinamika", "10 Družinski sistemi", "11 Kognitivno vedenjska terapija", "12 Psihodinamski pogled", "13 Humanistični pristop", "14 Vrednotenje", "15 Supervizija"]
        asks = ["Katere so štiri življenjske pozicije v transakcijski analizi?", "Kaj je brezpogojno sprejemanje?", "Kako prepoznamo kontratransfer in kaj z njim naredimo?", "Naštej tri vrste vprašanj, ki odpirajo pogovor.", "V čem se empatija razlikuje od simpatije?", "Kdaj svetovalec prekine zaupnost?"]
        sizes = {t: 12 + (i * 17) % 50 for i, t in enumerate(topics)}
        at, shelf, cid = rf.lay_out(sizes, {}, 23, rf.TOPIC_ROOM), [], 40000
        for t in topics:
            care, words = rand.betavariate(1.1, 0.9), []
            for q in range(sizes[t]):
                cid += 1
                words.append([9009 if t.startswith("03") and q == 0 else cid, asks[q % len(asks)], "", "", *light(care, rand.random() < 0.35, False)])
            shelf.append({"key": t.lower(), "title": t, "kana": False, "r": round(rf.radius(sizes[t]), 2), **at[t], "kind": "library", "words": words})
        out[state] = {"regions": [{"key": "words", "deck": "KANJI::Core 2000 kanji vocab", "places": places}, {"key": "shelf", "deck": "Psihologija", "places": shelf}], "day": 600}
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
    cards = payloads()
    data = {"cards": cards, "mind": mind(cards), "lines": lines, "story": story, "version": version, "maps": maps(story), "chests": chests(), "stores": stalls()}
    with open(os.path.join(ROOT, "tools", "preview", "mock_data.js"), "w", encoding="utf-8") as f:
        f.write("window.MOCK_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n")
    css = "".join(f'<link rel="stylesheet" href="{web}css/{n}">' for n in ("fonts.css", "game.css", "table.css", "map.css", "stores.css", "reflection.css"))
    js = "".join(f'<script src="{p}"></script>' for p in (
        "mock_data.js", "mock_bridge.js", web + "vendor/wanakana.min.js", web + "vendor/ink.js", web + "js/bridge.js", web + "js/checker.js",
        web + "js/sfx.js", web + "js/embers.js", web + "js/unease.js", web + "js/tiers.js", web + "js/scene.js", web + "js/map_art.js", web + "js/map.js", web + "js/chest.js", web + "js/stall_art.js", web + "js/stores.js", web + "js/table_art.js", web + "js/table.js", web + "js/stage.js", web + "js/hush.js", web + "js/reflection_art.js", web + "js/reflection.js", web + "js/app.js"))
    html = f"<!doctype html><html><head><meta charset='utf-8'><title>Preview</title>{css}</head><body>{body}{js}" \
           "<script>window.addEventListener('load',function(){Game.boot(window.__mockBoot())});</script></body></html>"
    with open(os.path.join(ROOT, "tools", "preview", "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print("preview written")


if __name__ == "__main__":
    main()
