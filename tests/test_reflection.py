"""Reflection (D98): every word and every shelf card as a lamp. It must read the collection right and never write to it."""

from __future__ import annotations

import json
import os
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "addon"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from anki.collection import Collection  # noqa: E402,F401  (first, avoids a circular import)

from hoederer import reflection as rf  # noqa: E402
from hoederer.engine import SIEGE_TAG  # noqa: E402
from hoederer.reflection import Reflection  # noqa: E402
from hoederer.state import GameState  # noqa: E402
from test_engine import PSY, add_studies_notes, world  # noqa: E402,F401  (fixture)

ID, WORD, READING, MEANING, STATE, STAB, AGO, DECAY = range(8)


@pytest.fixture()
def mind(world):  # noqa: F811
    col, state, engine, overdue = world
    # the fixture answers its cards just now and only moves their due dates; here they were really answered 60 days ago
    back = 60 * 86400
    col.db.execute("update revlog set id = id - ?", back * 1000)
    for cid, data in col.db.all("select id, data from cards where data like '%lrt%'"):
        info = json.loads(data)
        info["lrt"] -= back
        col.db.execute("update cards set data = ? where id = ?", json.dumps(info), cid)
    state.data["created"] = int(time.time()) - 5
    return Reflection(engine)


def lamps(payload, region="words"):
    reg = next((r for r in payload["regions"] if r["key"] == region), None)
    return {w[ID]: w for p in reg["places"] for w in p["words"]} if reg else {}


def deck_words():
    with open(os.path.join(ROOT, "story", "deck_words.tsv"), encoding="utf-8") as f:
        return [(r[1], r[2]) for r in (line.rstrip("\n").split("\t") for line in f)]


# --- where a word belongs ------------------------------------------------------------

def test_every_word_of_the_deck_has_one_place():
    words = deck_words()
    fam = rf.families(words, rf.load_parts())
    assert sorted(i for m in fam.values() for i in m) == list(range(len(words)))
    assert all(len(m) >= rf.SMALLEST for k, m in fam.items() if k != rf.REST and not k.startswith("~"))
    parts = rf.load_parts()
    for key, members in fam.items():
        if key == rf.REST:
            continue
        for i in members:
            word, reading = words[i]
            if key.startswith("~"):
                assert not any(rf.is_kanji(c) for c in word) and rf.row_of(reading or word) == key[1:]
    # a place's sign is really in the words it is on, or in their parts, apart from small families folded into the rest
    for key, members in fam.items():
        if len(key) == 1 and key != rf.REST:
            assert all(any(key == c or key in parts.get(c, (0, ""))[1] for c in words[i][0]) for i in members), key


def test_places_do_not_overlap_and_never_move():
    sizes = {k: len(m) for k, m in rf.families(deck_words(), rf.load_parts()).items()}
    spots = rf.lay_out(sizes, {}, 11)
    keys = list(spots)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            d = ((spots[a]["x"] - spots[b]["x"]) ** 2 + (spots[a]["z"] - spots[b]["z"]) ** 2) ** 0.5
            assert d > rf.radius(sizes[a]) + rf.radius(sizes[b])
    more = {**sizes, "new": 30, "newer": 5}
    again = rf.lay_out(more, spots, 11)
    assert all(again[k] == spots[k] for k in spots) and {"new", "newer"} <= set(again)


def test_grown_places_make_room_and_the_rest_stay():
    sizes = {f"t{i}": 4 + i % 7 for i in range(40)}
    spots = rf.lay_out(sizes, {}, 23, rf.TOPIC_ROOM)
    grown = {**sizes, **{f"t{i}": 70 for i in range(0, 40, 4)}}
    again = rf.lay_out(grown, spots, 23, rf.TOPIC_ROOM)
    keys = list(again)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            d = ((again[a]["x"] - again[b]["x"]) ** 2 + (again[a]["z"] - again[b]["z"]) ** 2) ** 0.5
            assert d > (rf.radius(grown[a]) + rf.radius(grown[b])) * 0.88, (a, b)
    assert sum(again[k] == spots[k] for k in spots) > 15


def test_hundreds_of_topics_are_placed_quickly():
    t = time.time()
    rf.lay_out({f"t{i}": 4 + (i * 13) % 60 for i in range(400)}, {}, 23, rf.TOPIC_ROOM)
    assert time.time() - t < 4


def test_a_place_keeps_its_spot_and_kind_in_the_save(mind):
    first = {p["key"]: (p["x"], p["z"], p["kind"]) for p in mind.payload()["regions"][0]["places"]}
    reopened = GameState(mind.state.folder)
    assert set(first) <= set(reopened.data["reflection"]["spots"]["words"])
    mind.state = reopened
    mind._cache = {}
    assert {p["key"]: (p["x"], p["z"], p["kind"]) for p in mind.payload()["regions"][0]["places"]} == first


# --- the light -----------------------------------------------------------------------------

def test_states_of_words(world, mind):  # noqa: F811
    col, state, engine, overdue = world
    state.data["phase"] = "siege"
    now = lamps(mind.payload())
    notes = {col.get_card(c).nid for c in overdue}
    assert {now[n][STATE] for n in notes} == {"u"}  # due since before the game, not counted yet
    assert {w[STATE] for n, w in now.items() if n not in notes} <= {"n", "c", "h"} and any(w[STATE] == "n" for w in now.values())
    # once the Siege has begun, what is held lights up and what is lost goes under water
    engine.siege_begin(backup=lambda: None)
    kept = engine.siege_next()["card"]
    engine.siege_answer(kept["cid"], "keep")
    light = mind.light(kept["cid"])
    assert light["region"] == "words" and light["id"] == kept["nid"] and light["light"][0] == "h" and light["light"][2] < 0.01
    lost = engine.siege_next()["card"]
    engine.siege_answer(lost["cid"], "lost")
    assert mind.light(lost["cid"])["light"][0] == "l"
    now = lamps(mind.payload())
    assert now[kept["nid"]][STATE] == "h" and now[lost["nid"]][STATE] == "l" and now[lost["nid"]][WORD] == lost["word"]
    engine.undo()
    assert mind.light(lost["cid"])["light"][0] == "u"


def test_recall_is_ankis_own(world, mind):  # noqa: F811
    col, state, engine, overdue = world
    state.data["phase"] = "campaign"
    now = lamps(mind.payload())
    held = [c for c in overdue if col.get_card(c).type == 2]
    assert held
    for cid in held[:8]:
        card = col.get_card(cid)
        w = now[card.nid]
        assert w[STATE] == "h" and w[STAB] > 0
        if col.get_config("fsrs") and card.memory_state:
            info = json.loads(col.db.scalar("select data from cards where id = ?", cid))
            assert w[STAB] == pytest.approx(info["s"], abs=0.01) and w[DECAY] == pytest.approx(info["decay"], abs=1e-3)
            stats = col.card_stats_data(cid)
            assert rf.recall(w[STAB], w[AGO], w[DECAY]) == pytest.approx(stats.fsrs_retrievability, abs=0.02)
    assert rf.recall(10, 0, 0.154) == 1 and rf.recall(10, 10, 0.154) == pytest.approx(0.9) and rf.recall(10, 10, 0.5) == pytest.approx(0.9)


def test_without_fsrs_the_interval_speaks(world, mind):  # noqa: F811
    col, state, engine, overdue = world
    state.data["phase"] = "campaign"
    cid = next(c for c in overdue if col.get_card(c).type == 2)
    col.set_config("fsrs", False)
    col.db.execute("update cards set data = '' where id = ?", cid)
    col.db.execute("delete from revlog where cid = ?", cid)
    col.db.execute("update cards set ivl = 20, due = ? where id = ?", col.sched.today - 5, cid)
    w = lamps(mind.payload())[col.get_card(cid).nid]
    assert (w[STATE], w[STAB], w[AGO], w[DECAY]) == ("h", 20, 25, 0.5)
    assert mind.light(cid)["light"] == w[STATE:]


def test_a_word_with_several_cards_has_one_lamp(world, mind):  # noqa: F811
    """The water, the bowl and an answer must agree: the word is as sure as its least sure card."""
    col, state, engine, overdue = world
    state.data["phase"] = "campaign"
    nt = col.models.by_name("Core 2000")
    t = col.models.new_template("Recall")
    t["qfmt"], t["afmt"] = "{{Vocabulary-English}}", "{{Vocabulary-Kanji}}"
    col.models.add_template(nt, t)
    col.models.update_dict(nt)
    today = col.sched.today
    first, second = col.db.first("select min(id), max(id) from cards where nid = ?", col.get_card(overdue[0]).nid)
    col.db.execute("update cards set data = '' where nid = ?", col.get_card(first).nid)
    col.db.execute("delete from revlog where cid in (?, ?)", first, second)
    col.db.execute("update cards set type = 2, queue = 2, ivl = 50, due = ? where id = ?", today + 50, first)
    col.db.execute("update cards set type = 2, queue = 2, ivl = 5, due = ? where id = ?", today - 60, second)
    nid = col.get_card(first).nid
    on = mind.lit()
    water = lamps(mind.payload())[nid]
    assert water[STATE:] == ["h", 5, 65, 0.5] == mind.light(first)["light"] == mind.light(second)["light"]
    burning = sum(w[STATE] == "h" and rf.recall(*w[STAB:]) > rf.STEADY for w in lamps(mind.payload()).values())
    assert on["lit"] == burning and on["met"] == sum(w[STATE] != "n" for w in lamps(mind.payload()).values())


def test_a_missed_card_is_a_candle_even_without_relearning_steps(world, mind):  # noqa: F811
    col, state, engine, overdue = world
    state.data["phase"] = "campaign"
    conf = col.decks.config_dict_for_deck_id(col.decks.id_for_name(engine.deck_name()))
    conf["lapse"]["delays"] = []
    col.decks.update_config(conf)
    while True:
        shown = engine.contract_next()["card"]
        if shown["kind"] == "review":
            break
        engine.contract_answer(shown["cid"], "good")
    engine.contract_answer(shown["cid"], "again")
    assert col.get_card(shown["cid"]).type == 2 and mind.light(shown["cid"])["light"][0] == "c"
    assert lamps(mind.payload())[shown["nid"]][STATE] == "c"


def test_a_suspended_word_is_not_drawn_but_nothing_else_moves(world, mind):  # noqa: F811
    col, state, engine, overdue = world
    before = {p["key"]: [w[ID] for w in p["words"]] for p in mind.payload()["regions"][0]["places"]}
    card = col.get_card(overdue[0])
    col.sched.suspend_cards([card.id])
    after = {p["key"]: [w[ID] for w in p["words"]] for p in mind.payload()["regions"][0]["places"]}
    assert {k: [i for i in v if i != card.nid] for k, v in before.items() if v != [card.nid]} == after


def test_it_never_writes_to_the_collection(world, mind):  # noqa: F811
    col, state, engine, overdue = world
    add_studies_notes(col)
    state.settings["studies_deck"] = PSY
    dump = lambda: [col.db.all(f"select * from {t} order by 1") for t in ("cards", "notes", "revlog")]  # noqa: E731
    before, step, mod = dump(), col.undo_status().last_step, col.mod
    payload = mind.payload()
    mind.light(overdue[0])
    mind.lit()
    mind.card(next(iter(lamps(payload, "shelf"))))
    assert dump() == before and col.undo_status().last_step == step and col.mod == mod


def test_the_bowl_counts_what_burns(world, mind):  # noqa: F811
    col, state, engine, overdue = world
    state.data["phase"] = "siege"
    assert mind.lit() == {"lit": 0, "met": sum(1 for w in lamps(mind.payload()).values() if w[STATE] != "n"), "day": engine.today()}
    engine.siege_begin(backup=lambda: None)
    engine.siege_answer(engine.siege_next()["card"]["cid"], "keep")
    assert mind.lit()["lit"] == 1


# --- the medic's shelf --------------------------------------------------------------------

def shelf_notes(col, topics, each=6, deck=PSY, field="Topic"):
    mm = col.models
    if not mm.by_name("Shelf"):
        nt = mm.new("Shelf")
        for name in (field, "Question", "Answer"):
            mm.add_field(nt, mm.new_field(name))
        t = mm.new_template("Card 1")
        t["qfmt"], t["afmt"] = "{{" + field + "}} {{Question}}", "{{FrontSide}}<hr id=answer>{{Answer}}"
        mm.add_template(nt, t)
        mm.add(nt)
    nt, did = mm.by_name("Shelf"), col.decks.id(deck)
    for topic in topics:
        for i in range(each):
            n = col.new_note(nt)
            n[field], n["Question"], n["Answer"] = topic, f"What about <b>{topic}</b>, part {i}?", f"Because of reason {i}."
            col.add_note(n, did)


def test_shelf_cards_go_by_their_topic(world, mind):  # noqa: F811
    col, state, engine, overdue = world
    shelf_notes(col, ["1. Memory", "2. Attention", "3. Attachment"])
    shelf_notes(col, ["Odd one"], each=1)
    state.settings["studies_deck"] = PSY
    region = next(r for r in mind.payload()["regions"] if r["key"] == "shelf")
    titles = {p["title"]: len(p["words"]) for p in region["places"]}
    assert titles == {"1. Memory": 6, "2. Attention": 6, "3. Attachment": 6, "Everything else": 1}
    assert {p["kind"] for p in region["places"]} == {"library"}
    card = next(p for p in region["places"] if p["title"] == "1. Memory")["words"][0]
    assert card[WORD] == "What about 1. Memory, part 0?" and card[STATE] == "n"
    full = mind.card(card[ID])
    assert "<b>1. Memory</b>" in full["question"] and "reason 0" in full["answer"]
    assert mind.card(1) == {"question": "", "answer": ""}
    # answering one of them gives back its own lamp
    engine.select_deck(PSY)
    shown = engine.studies_next()["card"]
    engine.studies_answer(shown["cid"], "good")
    light = mind.light(shown["cid"])
    assert light["region"] == "shelf" and light["id"] == shown["cid"] and light["light"][0] in "ch"


def test_a_large_topic_is_several_places_and_plain_decks_still_work(world, mind):  # noqa: F811
    col, state, engine, overdue = world
    state.settings["studies_deck"] = PSY
    add_studies_notes(col)  # no topic, no subdeck: one place
    places = next(r for r in mind.payload()["regions"] if r["key"] == "shelf")["places"]
    assert len(places) == 1 and places[0]["title"] == PSY.split("::")[-1]
    cloze = next(w for w in places[0]["words"] if "neutral stimulus" in w[WORD])
    assert "{{" not in cloze[WORD] and ("[…]" in cloze[WORD] or "[stimulus type]" in cloze[WORD])
    assert any(w[WORD].startswith("Discomfort") for w in places[0]["words"])  # the reversed card asks from its other side
    shelf_notes(col, ["Big"], each=150)
    shelf_notes(col, ["Small"], each=20)
    places = next(r for r in mind.payload()["regions"] if r["key"] == "shelf")["places"]
    assert {p["title"]: len(p["words"]) for p in places if p["title"].startswith("Big")} == {"Big 1": 70, "Big 2": 70, "Big 3": 10}
    assert [p["key"] for p in places if p["title"].startswith("Big")] == ["big", "big#2", "big#3"]  # the first piece stays where the topic was


def test_a_filtered_shelf_shows_the_decks_its_cards_come_from(world, mind):  # noqa: F811
    col, state, engine, overdue = world
    shelf_notes(col, ["Memory", "Attention"], each=8)
    did = col.decks.new_filtered("Cram")
    deck = col.sched.get_or_create_filtered_deck(did)
    deck.config.search_terms[0].search = f'"deck:{PSY}"'
    deck.config.search_terms[0].limit = 3
    col.sched.add_or_update_filtered_deck(deck)
    col.sched.rebuild_filtered_deck(did)
    state.settings["studies_deck"] = "Cram"
    assert len(lamps(mind.payload(), "shelf")) == 16
    col.sched.empty_filtered_deck(did)
    assert len(lamps(mind.payload(), "shelf")) == 16  # an empty gathering doesn't empty the water
    # another filtered deck has its own water
    shelf_notes(col, ["Tests", "Samples"], each=5, deck="Statistics")
    did = col.decks.new_filtered("Cram stats")
    deck = col.sched.get_or_create_filtered_deck(did)
    deck.config.search_terms[0].search = "deck:Statistics"
    col.sched.add_or_update_filtered_deck(deck)
    col.sched.rebuild_filtered_deck(did)
    state.settings["studies_deck"] = "Cram stats"
    titles = {p["title"] for p in next(r for r in mind.payload()["regions"] if r["key"] == "shelf")["places"]}
    assert titles == {"Tests", "Samples"}


def test_no_shelf_no_region(mind):
    assert [r["key"] for r in mind.payload()["regions"]] == ["words"]


def test_a_full_deck_is_read_quickly(world, mind):  # noqa: F811
    col, state, engine, overdue = world
    shelf_notes(col, [f"Topic {i}" for i in range(100)], each=30)
    state.settings["studies_deck"] = PSY
    t = time.time()
    mind.payload()
    cold = time.time() - t
    t = time.time()
    mind.payload()
    warm = time.time() - t
    print("cold", cold, "warm", warm)
    assert cold < 3 and warm < 1
