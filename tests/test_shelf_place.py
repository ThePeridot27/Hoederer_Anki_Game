"""The places one studies in on the medic's shelf (D120): how far the day has come, and what a card says about itself."""

from __future__ import annotations

import json
import os
import re
import time

import pytest

from test_shelf_filter import DECK, exam, stars_of, tomorrow  # noqa: F401
from test_studies_v05 import make_note_type

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "addon", "web")


def look(engine, state):
    """What the page gets with every card (window.cmd_studies_next)."""
    res, today = engine.studies_next(), engine.today()
    if res["done"] and not res.get("later"):
        state.complete_studies_goal(today)
    return res, engine.studies_place(state.day(today), res["counts"], int(res.get("later") or 0))


def answer(col, engine, state, card, rating="good"):
    info = engine.current_info(card["cid"])
    engine.studies_answer(card["cid"], rating)
    state.record_answer(engine.today(), rating=rating, reading_right=False, typo=False, override=False, time_ms=1000, momentum=0, track="studies",
                        cid=card["cid"], kind=info.get("kind", "review"), studies_goal=int(state.settings["studies_goal"]))


def day_of(col, engine, state, rate=lambda n: "good", most=200):
    """Everything there is today, one after the other; how far the day was at every card. When only cards in their steps are left, time goes by."""
    seen, n = [], 0
    while n < most:
        res, place = look(engine, state)
        seen.append(place["p"])
        if res["done"] and not res.get("later"):
            break
        if res["done"]:
            col.db.execute("update cards set due = due - 86400 where queue = 1")
            continue
        answer(col, engine, state, res["card"], rate(n))
        n += 1
    return seen, n


def few(col, new):
    did = col.decks.id(DECK)
    conf = col.decks.config_dict_for_deck_id(did)
    conf["new"]["perDay"] = new
    col.decks.update_config(conf)


def test_without_a_goal_the_day_is_done_when_the_shelf_is_clear(exam):  # noqa: F811
    col, state, engine = exam
    few(col, 12)
    seen, n = day_of(col, engine, state, lambda n: "again" if n % 5 == 1 else "good")
    assert seen[0] == 0 and seen[-1] == 1 and max(seen[:-1]) < 1
    assert all(b >= a for a, b in zip(seen, seen[1:])), seen  # a miss doesn't take anything back either
    assert n > 12  # cards came more than once, and counted as one


def test_a_goal_of_cards_is_the_measure_unless_the_shelf_holds_less(exam):  # noqa: F811
    col, state, engine = exam
    few(col, 30)
    state.set_setting("studies_goal", 20)
    for i in range(20):
        res, place = look(engine, state)
        assert place["p"] == pytest.approx(i / 20, abs=1e-3)
        answer(col, engine, state, res["card"])
    res, place = look(engine, state)
    assert place["p"] == 1 and not res["done"]
    answer(col, engine, state, res["card"])
    state.set_setting("studies_goal", 90)  # a goal that was reached stays reached for the day
    assert look(engine, state)[1]["p"] == 1


def test_a_goal_larger_than_the_shelf_still_gets_there(exam):  # noqa: F811
    col, state, engine = exam
    few(col, 5)
    state.set_setting("studies_goal", 120)
    seen, _n = day_of(col, engine, state)
    assert seen[-1] == 1 and seen[-2] > .8 and all(b >= a for a, b in zip(seen, seen[1:]))


def test_undo_takes_the_step_back_and_the_next_day_begins_at_nothing(exam):  # noqa: F811
    col, state, engine = exam
    few(col, 10)
    before = look(engine, state)[1]["p"]
    answer(col, engine, state, engine.studies_next()["card"])
    after = look(engine, state)[1]["p"]
    engine.undo()
    state.undo_last_answer()
    assert after > before and look(engine, state)[1]["p"] == before
    day = engine.today()
    empty = state.day(day + 1)
    assert engine.studies_place(empty, {"new": 5, "learning": 0, "review": 3})["p"] == 0


def test_the_topics_count_what_is_there_learned_and_done_today(exam):  # noqa: F811
    col, state, engine = exam
    res, place = look(engine, state)
    assert [t["name"] for t in place["topics"]] == ["01 Tema A", "02 Tema B", "03 Tema C"]
    assert all(t == {"name": t["name"], "all": 20, "have": 0, "today": 0} for t in place["topics"])
    for _ in range(3):
        answer(col, engine, state, engine.studies_next()["card"])
    place = look(engine, state)[1]
    assert sum(t["today"] for t in place["topics"]) == 3 and sum(t["have"] for t in place["topics"]) == 0  # in their steps still
    col.db.execute("update cards set type = 2, queue = 2, due = ?, ivl = 3 where type = 1", engine.today() + 3)
    assert sum(t["have"] for t in look(engine, state)[1]["topics"]) == 3
    engine.set_studies_filter(topics=["02 Tema B"])
    assert [t["name"] for t in look(engine, state)[1]["topics"]] == ["02 Tema B"]


def test_a_card_says_how_many_stars_it_has_and_which_field_said_so(exam):  # noqa: F811
    col, state, engine = exam
    for _ in range(4):
        card = engine.studies_next()["card"]
        assert card["stars"] == stars_of(col, card["cid"]) and card["stars_field"] == "Pomembnost" and card["topic"].startswith("0")
        answer(col, engine, state, card)


def test_stars_from_tags_and_topics_from_subdecks(exam):  # noqa: F811
    col, state, engine = exam
    nt = make_note_type(col, "Prosto", ["Vprašanje", "Odgovor"], "{{Vprašanje}}", "{{Odgovor}}")
    for i, tag in enumerate(("P1", "P2", "jedro", "")):
        n = col.new_note(nt)
        n["Vprašanje"], n["Odgovor"], n.tags = f"Kaj {i}?", "To.", [tag] if tag else []
        col.add_note(n, col.decks.id(f"Drugi::{'Prvo' if i < 2 else 'Drugo'}"))
    state.settings["studies_deck"] = "Drugi"
    got = {}
    for _ in range(4):
        card = engine.studies_next()["card"]
        got[card["prompt"]] = (card["stars"], card["topic"], card["stars_field"])
        answer(col, engine, state, card)
    assert got == {"Kaj 0?": (3, "Prvo", ""), "Kaj 1?": (2, "Prvo", ""), "Kaj 2?": (3, "Drugo", ""), "Kaj 3?": (0, "Drugo", "")}


def test_it_stays_quick_with_a_big_deck(exam):  # noqa: F811
    col, state, engine = exam
    nt, did = col.models.by_name("Psiho vprašanja"), col.decks.id(DECK)
    for i in range(3000):
        n = col.new_note(nt)
        n["Tema"], n["Pomembnost"], n["Vprašanje"] = f"{i % 12:02d} Tema", "★★", f"Še eno {i}?"
        col.add_note(n, did)
    look(engine, state)
    t = time.perf_counter()
    for _ in range(5):
        look(engine, state)
    assert (time.perf_counter() - t) / 5 < .25


def test_the_settings_refuse_what_there_is_not(exam):  # noqa: F811
    _col, state, _engine = exam
    for v in ("lot", "sky", "garden", "wagon", "records", "plain"):
        state.set_setting("shelf_theme", v)
    for v in ("once", "none", "stay"):
        state.set_setting("shelf_lines", v)
    for key, v in (("shelf_theme", "beach"), ("shelf_lines", "flash")):
        with pytest.raises(ValueError):
            state.set_setting(key, v)


def test_every_picture_there_is_a_place_for_is_there_and_no_other():
    folder = os.path.join(WEB, "img", "shelf")
    files = {f[:-5] for f in os.listdir(folder) if f.endswith(".webp")}
    with open(os.path.join(folder, "index.json"), encoding="utf-8") as f:
        index = json.load(f)
    named = {k for k, v in index.items() if isinstance(v, dict) and "top" in v}
    assert named <= files, named - files
    loose = {f for f in files - named if not f.endswith("_aux")}
    assert loose == {"fire", "sprig"}, loose
    with open(os.path.join(folder, "road.json"), encoding="utf-8") as f:
        road = json.load(f)
    assert sorted(len(q) for q in road["quarters"]) == [4, 4, 4, 4]
    for q in road["quarters"]:
        for name in q:
            assert len(road["hours"][name]) == 3 and {f"road_{name}_{k}" for k in ("amb", "sun", "aux")} <= files, name
            assert all(f"air_{h['sky']}" in files for h in road["hours"][name]), name


def test_the_new_recordings_are_credited():
    folder = os.path.join(WEB, "sounds")
    with open(os.path.join(folder, "CREDITS.txt"), encoding="utf-8") as f:
        text = f.read()
    part = text[text.index("The folder shelf/"):]
    for name in {re.sub(r"(_\d+)?\.ogg$", "", n) for n in os.listdir(os.path.join(folder, "shelf"))}:
        assert re.search(rf"^- [a-z, ]*\b{name}\b", part, re.M), name
