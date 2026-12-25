"""Story runtime, sealed files, portraits and the v0.4 save fields.

These tests never print story text: they check structure, triggers and pacing.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "addon"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from anki.collection import Collection  # noqa: E402,F401  (first, avoids a circular import)

from hoederer import portraits  # noqa: E402
from hoederer.seal import SealError, read_sealed, seal, unseal  # noqa: E402
from hoederer.state import GameState  # noqa: E402
from hoederer.story import StoryBook, evaluate  # noqa: E402

STORY = os.path.join(ROOT, "addon", "story", "story.sealed")
PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
       b"\x00\x00\x00\rIDATx\x9cc\xf8\xff\xff?\x00\x05\xfe\x02\xfe\xa75\x81\x84\x00\x00\x00\x00IEND\xaeB`\x82")


@pytest.fixture()
def state(tmp_path):
    return GameState(str(tmp_path / "user_files"))


def siege(initial=1000, kept=0, lost=0, today=0, cap=150, started=True, broken=False):
    return {"initial": initial, "kept": kept, "lost": lost, "today": today, "cap": cap, "started": started, "broken": broken}


# --- sealing -----------------------------------------------------------------

def test_seal_roundtrip_and_guard():
    text = "line one\nライン　二\n" * 50
    blob = seal(text)
    assert blob.startswith("HOEDERER-SEALED-1")
    assert "line one" not in blob and "ライン" not in blob
    assert unseal(blob) == text
    with pytest.raises(SealError):
        unseal("plain text")
    with pytest.raises(SealError):
        unseal(blob.splitlines()[0] + "\n!!!!")


def test_story_file_ships_act1_and_part_two():
    book = StoryBook(STORY, GameState(tempfile.mkdtemp()))
    assert book.available, book.error
    ids = [s["id"] for s in book.scenes]
    assert ids[0] == "prologue" and len(set(ids)) == len(ids)
    act1 = [s for s in book.scenes if s["part"] in ("Prologue", "The Siege")]
    assert len(act1) == 9 and all(book.leg_of(s) == 0 for s in act1)
    assert [s.get("stage") for s in book.scenes].count("2") == 1  # one scene moves Hoederer to stage 2
    legs = [book.leg_of(s) for s in book.ordered()]
    assert legs == sorted(legs)  # the road only goes forward
    for leg in set(legs) - {0}:
        own = [s for s in book.scenes if book.leg_of(s) == leg]
        assert 3 <= len(own) <= 6 and len({s["part"] for s in own}) == 1  # 3 to 6 knots, one chapter title
    for scene in book.scenes:
        assert scene["title"] and scene["trigger"]
    json.loads(book.story_json())  # the compiled Ink is valid JSON
    assert book.woven_words()  # woven words are listed with their readings
    assert "pname" in book.data["vars"] and "pname_jp" in book.data["vars"]


def test_sealed_sources_lint_clean():
    import build_story

    deck = build_story.load_deck_words()
    srcs = build_story.sources()
    speakers = build_story.speakers_in([t for _, t in srcs])
    assert "Hoederer" in speakers and "Luke" in speakers
    for name, text in srcs:
        errors, warnings = build_story.lint(name, text, deck, speakers)
        assert errors == [], errors[:5]
        assert warnings == [], warnings[:5]


def test_linter_catches_problems():
    import build_story

    deck = build_story.load_deck_words()
    bad = "\n".join([
        "Hoederer: 水《みず》だ。",            # Japanese line without a translation
        "Marthe: «食べる/たべた/eat»",         # woven reading differs from the deck
        "Stranger: hello",                     # unknown speaker
        "Hoederer: 水だ。⟨Water.⟩",            # kanji without furigana (warning)
        "Hoederer: 「unbalanced ⟨x⟩",         # unbalanced brackets
    ])
    errors, warnings = build_story.lint("t", bad, deck, {"Hoederer", "Marthe"})
    joined = " | ".join(errors)
    assert "without a ⟨translation⟩" in joined
    assert "woven reading differs" in joined
    assert "unknown speaker" in joined
    assert "unbalanced" in joined
    assert any("furigana" in w for w in warnings)


# --- triggers and pacing -------------------------------------------------------

def test_evaluate():
    ctx = {"siege_pct": 0.41, "siege_broken": 0, "siege_shares": 2}
    assert evaluate("first", ctx)
    assert evaluate("siege_pct >= 0.40", ctx)
    assert not evaluate("siege_pct >= 0.52", ctx)
    assert not evaluate("siege_broken", ctx)
    assert evaluate("siege_shares >= 1 && siege_pct > 0.4", ctx)
    assert not evaluate("nonsense((", ctx)
    assert not evaluate("unknown_name", ctx)


def test_map_unlocks_one_episode_a_day_after_a_days_work(state):
    from hoederer.state import EPISODE_COST
    book = StoryBook(STORY, state)
    ids = [s["id"] for s in sorted(book.scenes, key=lambda s: s["order"])]
    day = 500
    idle = {"studied_today": False, "study_minutes": 12, "study_needed": 30}
    worked = {"studied_today": True, "study_minutes": 31, "study_needed": 30}
    # a fresh game: the prologue opens by itself, free, even before any study
    assert book.due(day, siege(started=False), idle) == ["prologue"]
    assert state.data["supplies"] == 0
    book.mark_seen("prologue", day, {}, ["hoederer", "ilse"])
    # the next episode waits for today's 30 minutes, whatever the Siege's progress (D67)
    node = book.walk(day, siege(started=False), idle)[1]
    assert node["status"] == "study" and "30 minutes" in node["reason"] and "12 so far" in node["reason"]
    # work done, but no supplies yet
    assert book.walk(day, siege(started=False), worked)[1]["status"] == "short"
    with pytest.raises(ValueError):
        book.unlock(ids[1], day, siege(started=False), worked)
    state.data["supplies"] = 100
    book.unlock(ids[1], day, siege(started=False), worked)
    assert state.data["supplies"] == 100 - EPISODE_COST and book.due(day, siege(started=False), worked) == [ids[1]]
    # opening it again costs nothing; the next one is queued behind it
    book.unlock(ids[1], day, siege(started=False), worked)
    assert state.data["supplies"] == 100 - EPISODE_COST
    assert book.walk(day, siege(started=False), worked)[2]["status"] == "queued"
    book.mark_seen(ids[1], day, {}, [])
    # one episode a day
    assert book.walk(day, siege(started=False), worked)[2]["status"] == "tomorrow"
    assert book.walk(day + 1, siege(started=False), worked)[2]["status"] == "open"
    # the map shows titles only up to the next episode, and no legs beyond the Siege
    m = book.map(day + 1, siege(started=False), worked)
    assert m["next"]["id"] == ids[2] and m["next"]["title"] and m["study"]["done"]
    leg0 = m["legs"][0]
    assert leg0["title"] == "Vell Toll" and leg0["reached"]
    assert all(n["title"] is None for n in leg0["nodes"][3:])
    assert not any(leg["reached"] or leg["title"] or leg["nodes"] for leg in m["legs"][1:])
    # the Siege's story ends with its episodes, not with the backlog: the Siege is never broken here
    unbroken = siege(today=10, kept=20, lost=20)
    for sid in ids[2:9]:
        state.data["supplies"] = EPISODE_COST
        day += 1
        book.unlock(sid, day, unbroken, worked)
        book.mark_seen(sid, day, {}, [])
    assert state.data["stage"] == 2
    nxt = book.map(day + 1, unbroken, worked)["next"]
    assert nxt and nxt["leg"] == 1 and nxt["status"] in ("open", "short")  # Chapter One waits for nothing but the day


def test_mark_seen_keeps_choices_not_computed_vars(state):
    book = StoryBook(STORY, state)
    book.mark_seen("prologue", 7, {"answered_name": True, "pname": "X", "kept": 3, "door_word": "snow", "bad": {"x": 1}}, ["ilse", "ilse", ""])
    prog = state.data["story"]
    assert prog["vars"] == {"answered_name": True, "door_word": "snow"}
    assert prog["met"] == ["ilse"]
    assert prog["seen"] == {"prologue": 7}
    payload = book.payload(7, siege(started=False))
    assert payload["journal"][0]["id"] == "prologue" and payload["due"] == []


def test_missing_story_file_is_harmless(state, tmp_path):
    book = StoryBook(str(tmp_path / "nope.sealed"), state)
    assert not book.available
    assert book.due(1, siege()) == []
    assert book.payload(1, siege())["available"] is False


# --- portraits and save fields ---------------------------------------------------

def test_portrait_install_replace_remove(tmp_path):
    folder = str(tmp_path / "portraits")
    src_png = tmp_path / "me.png"
    src_png.write_bytes(PNG)
    src_jpg = tmp_path / "me.jpeg"
    src_jpg.write_bytes(b"\xff\xd8\xff\xe0" + b"0" * 64)
    assert portraits.install(folder, "hoederer_stern", str(src_png)) == "hoederer_stern.png"
    assert portraits.install(folder, "hoederer_stern", str(src_jpg)) == "hoederer_stern.jpg"
    assert sorted(os.listdir(folder)) == ["hoederer_stern.jpg"]  # the png was replaced
    listing = portraits.listing(folder, "/_addons/x/user_files/portraits", {"hoederer_stern": {"zoom": 2}})
    assert listing["hoederer_stern"]["url"].startswith("/_addons/x/user_files/portraits/hoederer_stern.jpg?v=")
    assert listing["hoederer_stern"]["frame"] == {"zoom": 2}
    portraits.remove(folder, "hoederer_stern")
    assert os.listdir(folder) == []
    with pytest.raises(portraits.PortraitError):
        portraits.install(folder, "not_a_slot", str(src_png))
    bad = tmp_path / "notes.txt"
    bad.write_text("x")
    with pytest.raises(portraits.PortraitError):
        portraits.install(folder, "ilse", str(bad))


def test_portrait_frames_and_migration(tmp_path):
    folder = tmp_path / "uf"
    folder.mkdir()
    old = {"settings": {"portrait_zoom": 1.6, "portrait_focus_y": 30, "portrait_backdrop": "parchment"}}
    (folder / "save.json").write_text(json.dumps(old), encoding="utf-8")
    st = GameState(str(folder))
    assert st.portrait_frame("hoederer") == {"zoom": 1.6, "x": 50, "y": 30, "backdrop": "parchment"}
    saved = st.set_portrait_frame("ilse", {"zoom": 9, "x": -4, "y": 140, "backdrop": "none"})
    assert saved == {"zoom": 4.0, "x": 0.0, "y": 100.0, "backdrop": "none"}
    with pytest.raises(ValueError):
        st.set_portrait_frame("ilse", {"backdrop": "glitter"})
    st.set_portrait_frame("ilse", None)
    assert st.portrait_frame("ilse")["zoom"] == 1.0
    with pytest.raises(ValueError):
        st.set_setting("portraits", {})


def test_player_name_and_reading_settings(state):
    assert state.data["player"] == {"name": "Luke", "name_jp": "ルーク"}
    assert state.set_player("  Luke   Ashby ", "ルーク") == {"name": "Luke Ashby", "name_jp": "ルーク"}
    with pytest.raises(ValueError):
        state.set_player("", "ルーク")
    with pytest.raises(ValueError):
        state.set_player("Luke", "ruuku")
    state.set_setting("text_speed", "fast")
    state.set_setting("text_size", "l")
    state.set_setting("furigana_woven", "always")
    for key, value in (("text_speed", "warp"), ("text_size", "xl"), ("furigana_woven", "never")):
        with pytest.raises(ValueError):
            state.set_setting(key, value)


def test_known_words(tmp_path):
    from test_engine import DECK, build_collection

    from hoederer.engine import Engine

    tmp = tempfile.mkdtemp()
    col = build_collection(os.path.join(tmp, "collection.anki2"))
    try:
        st = GameState(str(tmp_path / "uf"))
        st.settings["deck"] = DECK
        engine = Engine(col, st)
        ids = list(col.find_cards(f'"deck:{DECK}"'))
        words = []
        for i, cid in enumerate(ids[:4]):
            card = col.get_card(cid)
            word = card.note()["Vocabulary-Kanji"]
            words.append(word)
            # first two: review with a long interval; third: review with a short one; fourth: stays new
            if i < 3:
                col.db.execute("update cards set type = 2, queue = 2, ivl = ?, due = ? where id = ?", 10 if i < 2 else 1, col.sched.today + 5, cid)
        known = engine.known_words(words + ["存在しない語"])
        assert sorted(known) == sorted(words[:2])
        assert engine.known_words([]) == []
    finally:
        col.close()
        shutil.rmtree(tmp, ignore_errors=True)


def test_page_and_python_versions_match():
    """The page compares its version with the loaded Python code to detect a missing restart."""
    import re as _re
    with open(os.path.join(ROOT, "addon", "hoederer", "window.py"), encoding="utf-8") as f:
        py = _re.search(r'VERSION = "([\d.]+)', f.read()).group(1)
    with open(os.path.join(ROOT, "addon", "web", "js", "app.js"), encoding="utf-8") as f:
        js = _re.search(r'APP_VERSION = "([\d.]+)"', f.read()).group(1)
    assert py == js


def test_revised_scene_is_flagged_and_replay_records_new_choices(state):
    book = StoryBook(STORY, state)
    first = book.scenes[0]["id"]
    book.mark_seen(first, 10, {"said_thanks": True}, [])
    assert not book.revised(first)
    # simulate a save from before the scene was rewritten (it was played at revision 1)
    state.data["story"]["seen_rev"][first] = 0
    assert book.revised(first)
    assert next(e for e in book.journal() if e["id"] == first)["revised"] is True
    book.mark_seen(first, 20, {"said_thanks": False}, [])
    assert not book.revised(first)
    assert state.data["story"]["vars"]["said_thanks"] is False
    assert state.data["story"]["seen"][first] == 10  # the first-seen day and pacing are unchanged


def test_renamed_portrait_slot_migrates(tmp_path):
    from hoederer.portraits import listing
    folder = tmp_path / "portraits"
    folder.mkdir()
    (folder / "olga.png").write_bytes(b"\x89PNG\r\n\x1a\nx")
    out = listing(str(folder), "/base", {})
    assert "dagmar" in out and (folder / "dagmar.png").exists() and not (folder / "olga.png").exists()
    st = GameState(str(tmp_path / "save"))
    st.data["settings"]["portraits"]["olga"] = {"zoom": 2}
    st.data["story"]["met"] = ["olga", "ilse"]
    st.data["migrations"] = [m for m in st.data.get("migrations", []) if m != "renamed_dagmar"]
    st._migrate()
    assert st.data["settings"]["portraits"]["dagmar"]["zoom"] == 2
    assert st.data["story"]["met"] == ["dagmar", "ilse"]


def test_tiered_lines_are_tagged_and_linted():
    import build_story

    deck = build_story.load_deck_words()
    core = build_story.load_core_words()
    src = "\n".join([
        "Hoederer: ⟦W: Drink. «水/みず/water».⟧⟦S: 水《みず》だ。飲《の》め。⟨Water. Drink.⟩⟧",
        "Hoederer: ⟦S: 水《みず》だ。⟨Water.⟩⟧",                       # no woven tier
        "Hoederer: ⟦W: Water.⟧⟦S: 水だ。⟨Water.⟩⟧",                    # kanji without furigana
        "Hoederer: ⟦W: Water.⟧⟦S: 水《みず》だ。⟧",                     # no translation
        "Hoederer: ⟦W: x⟧⟦S: 鬱憤《うっぷん》だ。⟨Pent-up anger.⟩⟧",    # outside deck and core list
    ])
    tagged, errors, outside = build_story.tag_tiers("t", src, deck, core)
    first = tagged.splitlines()[0]
    assert "⟦S⦂" in first and "水" in first.split("⦂")[1] and "飲む" in first.split("⦂")[1]
    joined = " | ".join(errors)
    assert "t:2: tiered line without a ⟦W⟧ tier" in joined
    assert "t:3: S tier has kanji without furigana" in joined
    assert "t:4: S tier without a ⟨translation⟩" in joined
    assert "t:5: S tier uses 1 word(s) outside" in joined and outside == ["t:5\t鬱憤"]
    assert not any(e.startswith("t:1:") for e in errors)


def test_map_reveals_only_what_played_episodes_showed(state):
    """D69: map marks and the company count come from scenes already seen, never from ones ahead."""
    book = StoryBook(STORY, state)
    ids = [s["id"] for s in sorted(book.scenes, key=lambda s: s["order"])]
    blank = book.map(500, siege(started=False))
    assert blank["features"] == [] and blank["count"] is None
    tagged = [s for s in book.scenes if s.get("map") or s.get("count")]
    assert tagged, "the story should carry map/count tags"
    for i, sid in enumerate(ids):
        book.mark_seen(sid, 500 + i, {}, ["hoederer", "ilse"])
        m = book.map(500 + i, siege(started=False))
        seen = set(ids[: i + 1])
        allowed = {f.strip() for s in book.scenes if s["id"] in seen for f in str(s.get("map", "")).split(",") if f.strip()}
        assert set(m["features"]) == allowed
        counts = [int(s["count"]) for s in sorted(book.scenes, key=lambda s: s["order"]) if s["id"] in seen and str(s.get("count", "")).isdigit()]
        assert m["count"] == (counts[-1] if counts else None)


def test_map_remembers_how_far_the_marker_has_walked(state):
    """D84: the page walks the company on from the last episode it showed; a fresh or older save starts at the beginning."""
    book = StoryBook(STORY, state)
    assert book.map(500, siege(started=False))["shown"] == 0
    state.data["story"]["map_shown"] = 2
    assert book.map(500, siege(started=False))["shown"] == 2


def test_every_face_and_place_the_story_uses_exists():
    """A person met in a scene has a portrait slot, a place in Customize and a figure in the scene player;
    every background has its rule; every map mark is one the map can draw. Names only, never text."""
    import re
    from hoederer.portraits import CAST_SLOTS
    root = os.path.join(os.path.dirname(__file__), "..", "addon")
    read = lambda *p: open(os.path.join(root, *p), encoding="utf-8").read()
    data = json.loads(read_sealed(STORY))
    text = data["story"] if isinstance(data["story"], str) else json.dumps(data["story"], ensure_ascii=False)
    art = read("web", "js", "camp_art.js")
    stages = json.loads(art[art.index("{"):art.rindex(";")])["stages"]
    app, scene, css, marks = read("web", "js", "app.js"), read("web", "js", "scene.js"), read("web", "css", "game.css"), read("web", "js", "map.js")
    for who in set(re.findall(r"\^meet: (\w+)", text)):
        assert 'slot: "%s"' % who in scene, who
        assert who == "hoederer" or (who in CAST_SLOTS and 'meet: "%s"' % who in app), who
    for bg in set(re.findall(r"\^bg: (\w+)", text)) - {"black"}:
        stands_in = [g[bg]["flat"] for g in stages.values() if bg in g]  # the painted silhouette, where the place itself can't be drawn
        assert stands_in and all("[data-bg=%s]" % flat in css for flat in stands_in), bg
    for mark in {m.strip() for s in data["scenes"] for m in str(s.get("map", "")).split(",") if m.strip()} - {"kesselhall", "fort"}:
        assert "feats." + mark in marks, mark
