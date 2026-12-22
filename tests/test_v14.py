"""v0.14: what the evaluation of 22 Dec 2026 found (D73 to D76), so it stays fixed."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "addon"))
sys.path.insert(0, os.path.join(ROOT, "tests"))

from test_engine import DECK, world  # noqa: E402,F401  (the shared collection fixture)

from hoederer import chest  # noqa: E402
from hoederer import state as state_module  # noqa: E402
from hoederer.engine import GameError  # noqa: E402
from hoederer.state import GameState  # noqa: E402

MARGINS = chest.load_margins(os.path.join(ROOT, "addon", "story", "margins.sealed"))


@pytest.fixture()
def state(tmp_path):
    return GameState(str(tmp_path / "user_files"), str(tmp_path / "profile"))


def ans(st, day, cid, rating="good", track="studies", right=False, **kw):
    return st.record_answer(day, rating=rating, reading_right=right, typo=False, override=False, time_ms=kw.pop("ms", 5000),
                            momentum=0, track=track, cid=cid, **kw)


# the save ------------------------------------------------------------------------


def test_an_import_can_be_taken_back_even_with_ten_daily_backups(state, tmp_path):
    state.data["supplies"] = 777
    state.save()
    for i in range(1, 13):
        shutil.copy(state.path, os.path.join(state.backup_dir, f"save-202511{i:02d}.json"))
    other = GameState(str(tmp_path / "other"))
    other.data["supplies"] = 5
    other.export_to(str(tmp_path / "export.json"))
    state.data["supplies"] = 778  # newer than the file on disk
    state.import_from(str(tmp_path / "export.json"))
    for _ in range(3):
        state.save()
    kept = [f for f in os.listdir(state.backup_dir) if f.startswith("before-import-")]
    assert len(kept) == 1
    assert json.load(open(os.path.join(state.backup_dir, kept[0]), encoding="utf-8"))["supplies"] == 778
    assert len([f for f in os.listdir(state.backup_dir) if f.startswith("save-")]) == 10


def test_a_file_held_for_a_moment_is_retried(state, monkeypatch):
    real, tries = os.replace, []

    def held(src, dst):
        tries.append(dst)
        if len(tries) < 3:
            raise PermissionError(13, "in use")
        real(src, dst)

    monkeypatch.setattr(state_module.os, "replace", held)
    monkeypatch.setattr(state_module, "WRITE_WAIT", 0)
    state.data["supplies"] = 41
    assert state.save() and state.save_error is None
    assert json.load(open(state.path, encoding="utf-8"))["supplies"] == 41


def test_a_file_held_for_long_never_interrupts_an_answer(state, monkeypatch):
    real = os.replace
    monkeypatch.setattr(state_module, "WRITE_WAIT", 0)
    monkeypatch.setattr(state_module.os, "replace", lambda *a: (_ for _ in ()).throw(PermissionError(13, "in use")))
    ans(state, 5, 1)  # doesn't raise
    assert state.save_error and state.data["totals"]["studies_answered"] == 1
    monkeypatch.setattr(state_module.os, "replace", real)
    ans(state, 5, 2)
    assert state.save_error is None
    assert json.load(open(state.path, encoding="utf-8"))["totals"]["studies_answered"] == 2


@pytest.mark.parametrize("damage", [b"", b"\x00" * 400, b"null", b"[]", b'{"days": 3}'])
def test_a_damaged_save_falls_back_to_the_newest_good_copy(state, damage):
    state.data["supplies"] = 50
    state.save()
    shutil.rmtree(state.backup_dir)
    open(state.path, "wb").write(damage)
    again = GameState(state.folder, state.mirror)
    assert again.data["supplies"] == 50 and again.restored_from_mirror


def test_only_today_remembers_which_cards_paid(state):
    ans(state, 5, 1)
    ans(state, 6, 2)
    assert "paid_cards" not in state.data["days"]["5"] and state.data["days"]["6"]["paid_cards"] == [2]


# rewards ---------------------------------------------------------------------------


def test_a_self_grade_never_earns_respect(state):
    ans(state, 5, 1, leech=True)
    ans(state, 5, 1, leech=True)
    assert state.meters(5)["respect"] == 0
    ans(state, 5, 2, leech=True, right=True)  # typed and checked
    assert state.meters(5)["respect"] == 1


def test_meeting_a_frayed_card_on_three_days_earns_respect_whatever_the_grade(state):
    ans(state, 5, 1, leech=True, rating="again")
    ans(state, 5, 1, leech=True)
    ans(state, 6, 1, leech=True, rating="again")
    assert state.meters(6)["respect"] == 0
    ans(state, 8, 1, leech=True, rating="again")
    assert state.meters(8)["respect"] == 1
    state.undo_last_answer()
    assert state.meters(8)["respect"] == 0 and state.data["faced"] == {"1": [5, 6]}


def test_meeting_a_word_for_the_first_time_is_neither_held_nor_lost(state):
    for cid in range(1, 21):
        ans(state, 5, cid, rating="again", track="language", kind="new", intro=True)
    for cid in range(1, 21):
        ans(state, 5, cid, track="language", kind="learning", right=True)
    st = state.track_stats("language", 5)
    assert (st["today"]["answers"], st["today"]["intro"], st["today"]["lost"]) == (40, 20, 0)
    assert st["week"]["held_pct"] == 100
    state.undo_last_answer()
    ans(state, 5, 20, rating="again", track="language", kind="learning")
    assert state.track_stats("language", 5)["week"]["held_pct"] == 95


def test_half_an_hour_on_any_deck_clears_the_mind(state):
    ans(state, 100, 1)
    for i in range(20):
        ans(state, 103, 10 + i, ms=100_000)
    assert state.study_today(103)["done"] and state.clarity(103)["tier"] == 0


# the Siege -------------------------------------------------------------------------


def test_another_language_deck_cannot_end_the_siege(world):  # noqa: F811
    col, state, engine, overdue = world
    engine.siege_begin(backup=lambda: None)
    before = len(engine.siege_pool())
    col.decks.id("Somewhere else")
    state.settings["deck"] = "Somewhere else"
    res = engine.siege_next()
    assert not res["done"] and res["status"]["remaining"] == before
    assert state.data["phase"] == "siege"


def test_a_siege_cannot_begin_over_nothing(world):  # noqa: F811
    col, state, engine, overdue = world
    col.decks.id("Somewhere else")
    state.settings["deck"] = "Somewhere else"
    with pytest.raises(GameError):
        engine.siege_begin(backup=lambda: pytest.fail("no backup for a Siege that doesn't start"))
    assert not state.data["siege"]["started"]


def test_an_old_siege_looking_at_the_wrong_deck_waits(world):  # noqa: F811
    col, state, engine, overdue = world
    engine.siege_begin(backup=lambda: None)
    state.data["siege"]["deck_id"] = None  # begun before v0.14
    col.decks.id("Somewhere else")
    state.settings["deck"] = "Somewhere else"
    res = engine.siege_next()
    assert res["done"] and not res["broken"] and res["waiting"]
    state.settings["deck"] = DECK
    assert not engine.siege_next()["done"]
    assert state.data["siege"]["deck_id"] == col.decks.id_for_name(DECK)


def test_buried_words_keep_the_siege_open(world):  # noqa: F811
    col, state, engine, overdue = world
    engine.siege_begin(backup=lambda: None)
    col.sched.bury_cards(overdue, manual=True)
    res = engine.siege_next()
    assert res["done"] and not res["broken"] and "tomorrow" in res["waiting"]


def test_taking_back_the_last_word_takes_back_the_break(world):  # noqa: F811
    col, state, engine, overdue = world
    engine.siege_begin(backup=lambda: None)
    col.sched.suspend_cards(overdue[1:])
    cid = engine.siege_next()["card"]["cid"]
    engine.siege_answer(cid, "keep")
    state.record_answer(engine.today(), rating="good", reading_right=True, typo=False, override=False, time_ms=1, momentum=1,
                        siege_outcome="keep", cid=cid)
    res = engine.siege_next()
    engine.campaign_pool()
    assert res["broken"] and res["siege_bonus"] == 25 and engine.siege_next()["siege_bonus"] == 0
    assert state.data["supplies"] == 25
    engine.undo()
    state.undo_last_answer()
    assert state.data["phase"] == "siege" and state.data["siege"]["broken_day"] is None
    assert state.data["supplies"] == 0 and state.data["campaign"]["pool"] is None
    assert engine.siege_next()["card"]["cid"] == cid


def test_a_small_share_is_allowed(state):
    state.set_setting("siege_daily_cap", 20)
    assert state.settings["siege_daily_cap"] == 20


# the shelf --------------------------------------------------------------------------


def shelf(col, n=12):
    did = col.decks.id("Psychology")
    basic = col.models.by_name("Basic")
    for i in range(n):
        note = col.new_note(basic)
        note["Front"], note["Back"] = f"Question {i}?", "An answer"
        col.add_note(note, did)
    deck = col.sched.get_or_create_filtered_deck(deck_id=0)
    deck.name = "Exam"
    deck.config.search_terms[0].search = "deck:Psychology"
    del deck.config.search_terms[1:]
    col.sched.add_or_update_filtered_deck(deck)
    return deck


def test_a_filtered_deck_can_be_rebuilt_from_the_shelf(world):  # noqa: F811
    col, state, engine, overdue = world
    shelf(col, 12)
    state.settings["studies_deck"] = "Exam"
    cid = engine.studies_next()["card"]["cid"]
    engine.studies_answer(cid, "good")
    note = col.new_note(col.models.by_name("Basic"))
    note["Front"], note["Back"] = "A new one?", "Yes"
    col.add_note(note, col.decks.id("Psychology"))
    assert engine.rebuild_studies() == 13
    assert not engine.can_undo()  # the game's undo stops at the rebuild...
    assert col.undo_status().undo  # ...and Anki's own can still take it back
    state.settings["studies_deck"] = "Psychology"
    with pytest.raises(GameError):
        engine.rebuild_studies()


def test_grades_from_a_held_key_are_found_not_touched(world):  # noqa: F811
    col, state, engine, overdue = world
    shelf(col, 6)
    state.settings["studies_deck"] = "Exam"
    fast = []
    for i in range(4):
        cid = engine.studies_next()["card"]["cid"]
        if i % 2:
            engine._current["card"].timer_started -= 3  # three seconds of reading
        else:
            fast.append(cid)
        engine.studies_answer(cid, "good")
    before = col.db.all("select * from cards order by id")
    assert sorted(set(engine.hasty_grades(0)) & set(fast)) == sorted(fast)
    assert len(set(engine.hasty_grades(0)) & set(col.find_cards("deck:Exam or deck:Psychology"))) == 2
    assert col.db.all("select * from cards order by id") == before


# the chest --------------------------------------------------------------------------


def test_one_trade_a_day_for_supplies_and_nothing_else(state):
    state.data["supplies"] = 200
    meters = state.meters(5)
    chest.trade(state, "ribbon", 5)
    assert state.data["supplies"] == 160
    for again in ("ribbon", "herbs"):
        with pytest.raises(ValueError):
            chest.trade(state, again, 5)
    chest.trade(state, "herbs", 6)
    with pytest.raises(ValueError):
        chest.trade(state, "a horse", 7)
    state.data["supplies"] = 10
    with pytest.raises(ValueError):
        chest.trade(state, "bell", 8)
    assert state.data["supplies"] == 10 and set(state.data["kit"]) == {"ribbon", "herbs"}
    assert state.meters(5) == meters
    assert GameState(state.folder, state.mirror).data["kit"] == {"ribbon": 5, "herbs": 6}


def test_pages_open_by_showing_up_whatever_the_grades(state):
    for day in range(1, 8):
        for cid in range(10 if day != 4 else 9):  # day 4 falls short of a crate
            ans(state, day, day * 100 + cid + 1, rating="again" if day % 2 else "good")
    p = chest.payload(state, 7, MARGINS)
    assert state.shelf_days() == 6 and len(p["notes"]) == 2 and p["unread"] == 2 and p["next_in"] == 3
    chest.mark_read(state, p["notes"][0]["id"], MARGINS)
    with pytest.raises(ValueError):
        chest.mark_read(state, MARGINS[5]["id"], MARGINS)
    assert chest.payload(state, 30, MARGINS)["unread"] == 1  # three weeks away took nothing


def test_shelf_days_count_from_before_the_chest(state):
    state.data["days"]["3"] = {"answered": 40, "studies_answered": 40}  # a day as v0.4 wrote it
    assert state.shelf_days() == 1


def test_the_margins_are_complete_and_name_nobody():
    assert len(MARGINS) == 12 and len({m["id"] for m in MARGINS}) == 12
    cast = "Hoederer Luke Hugo Marthe Pim Dagmar Erich Wenzel Mirka Rolf Benno Mercer Halloran".split()
    for m in MARGINS:
        words = len(m["note"].split())
        assert m["title"].startswith("Of ") and m["book"] and 40 <= words <= 95, m["id"]
        assert not any(name in m["book"] + m["note"] for name in cast), m["id"]


# the page and the bridge ----------------------------------------------------------------


def read(*parts):
    return open(os.path.join(ROOT, *parts), encoding="utf-8").read()


def test_page_add_on_and_preview_speak_the_same_language():
    app, window, mock = read("addon", "web", "js", "app.js"), read("addon", "hoederer", "window.py"), read("tools", "preview", "mock_bridge.js")
    calls = set(re.findall(r'Bridge\.call\("([\w.]+)"', app)) | set(re.findall(r'cardTool\("([\w.]+)"', app))
    calls |= {m + s for m in ("siege", "contract", "studies") for s in (".next", ".answer")}
    handlers = set(re.findall(r"def cmd_(\w+)", window))
    assert {c.replace(".", "_") for c in calls} == handlers
    known = set(re.findall(r'case "([\w.]+)"', mock))
    assert calls - {"quit"} <= known | {"quit"}
    fields = set(re.findall(r'^            "(\w+)":', window[window.index('return {\n            "phase": phase'):window.index("def _hasty")], re.M))
    camp = mock[mock.index("function camp()"):mock.index("function part(")]
    missing = {f for f in fields if not re.search(r"\b" + f + r":", camp)}
    assert not missing, missing


def test_every_script_is_loaded_by_the_add_on_and_the_preview():
    scripts = {f for f in os.listdir(os.path.join(ROOT, "addon", "web", "js")) if f.endswith(".js")}
    for source in (read("addon", "hoederer", "window.py"), read("tools", "preview", "build_preview.py")):
        assert {s for s in scripts if "js/" + s not in source} == set()


def test_chapters_stay_in_order_past_nine():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from build_story import story_order

    names = ["ch10.ink.sealed", "ch2.ink.sealed", "act1.ink.sealed", "finale.ink.sealed", "ch1.ink.sealed"]
    assert sorted(names, key=story_order) == ["act1.ink.sealed", "ch1.ink.sealed", "ch2.ink.sealed", "ch10.ink.sealed", "finale.ink.sealed"]
