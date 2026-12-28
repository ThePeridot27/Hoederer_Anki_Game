"""Stars and topics on the medic's shelf (D118): what comes up, and above all that nothing studied is ever lost."""

from __future__ import annotations

import os
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "addon"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from anki.collection import Collection  # noqa: E402

from hoederer import shelf  # noqa: E402
from hoederer.engine import Engine, GameError  # noqa: E402
from hoederer.state import GameState  # noqa: E402
from test_studies_v05 import make_note_type  # noqa: E402

DECK = "Izpit"
STARS = {3: "★★★", 2: "★★", 1: "★"}


@pytest.fixture()
def exam(tmp_path):
    """60 cards in three topics, a third of each with three, two and one star, in the player's own note type."""
    col = Collection(str(tmp_path / "c.anki2"))
    col.set_config("fsrs", True)
    nt = make_note_type(col, "Psiho vprašanja", ["Tema", "Pomembnost", "Vprašanje", "Odgovor", "Zakaj", "Vir"],
                        "{{Tema}}<br>{{Pomembnost}}<br>{{Vprašanje}}", "{{FrontSide}}<hr id=answer>{{Odgovor}}<br>{{Zakaj}}<br>{{Vir}}")
    did = col.decks.id(DECK)
    for i in range(60):
        n = col.new_note(nt)
        n["Tema"], n["Pomembnost"] = f"{i // 20 + 1:02d} Tema {'ABC'[i // 20]}", STARS[1 + i % 3]
        n["Vprašanje"], n["Odgovor"] = f"Vprašanje {i}?", f"Odgovor {i}"
        col.add_note(n, did)
    conf = col.decks.config_dict_for_deck_id(did)
    conf["new"]["perDay"], conf["rev"]["perDay"], conf["new"]["delays"] = 9999, 9999, [1, 10]
    col.decks.update_config(conf)
    state = GameState(str(tmp_path / "uf"))
    state.settings["studies_deck"] = DECK
    yield col, state, Engine(col, state)
    col.close()


def stars_of(col, cid):
    return len(col.get_card(cid).note()["Pomembnost"])


def tomorrow(col, days=1):
    """The next day, as far as Anki can tell: everything that happened moves back in time."""
    back = 86400 * days
    col.db.execute("update cards set due = due - ? where queue in (2, 3)", days)
    col.db.execute("update cards set due = due - ? where queue = 1", back)
    for cid, data in col.db.all("select id, data from cards where data like '%\"lrt\"%'"):
        import json
        d = json.loads(data)
        d["lrt"] -= back
        col.db.execute("update cards set data = ? where id = ?", json.dumps(d), cid)
    for (rid,) in col.db.all("select id from revlog order by id"):
        col.db.execute("update revlog set id = id - ? where id = ?", back * 1000, rid)
    for d in col.decks.all_names_and_ids():
        deck = col.decks.get(d.id)
        deck["newToday"], deck["revToday"] = [0, 0], [0, 0]
        col.decks.save(deck)


def sit(col, engine, rating="good", most=500):
    """Study until the shelf is clear, waiting out the learning steps. Returns the cards met, in order."""
    met = []
    for _ in range(most):
        res = engine.studies_next()
        if res["done"]:
            if not res["later"]:
                return met, res
            col.db.execute("update cards set due = due - 100000 where queue = 1")
            continue
        met.append(res["card"]["cid"])
        engine.studies_answer(res["card"]["cid"], rating)
        col.db.execute("update cards set due = due - 100000 where queue = 1")
    raise AssertionError("the shelf never cleared")


def test_only_three_stars_come_up_and_they_stay_in_their_deck(exam):
    col, state, engine = exam
    engine.set_studies_filter(stars=[3])
    assert engine.studies_counts() == {"new": 20, "learning": 0, "review": 0}
    met, res = sit(col, engine)
    assert {stars_of(col, c) for c in met} == {3} and len(set(met)) == 20
    assert res["left"] == [{"stars": 2, "new": 20}, {"stars": 1, "new": 20}]
    did = col.decks.id_for_name(DECK)
    assert col.db.scalar("select count() from cards where did = ? and odid = 0", did) == 60
    assert not [d for d in col.decks.all_names_and_ids() if engine.is_filtered(d.name)]


def test_every_card_studied_comes_back_on_its_day(exam):
    """The player's own trouble with filtered decks: done today, gone tomorrow. Two weeks with a choice that changes."""
    col, state, engine = exam
    plan = {0: [3], 3: [3], 5: [2], 8: [3, 2], 11: [1]}
    met_ever = set()
    for day in range(14):
        if day in plan:
            engine.set_studies_filter(stars=plan[day])
        due = set(col.db.list("select id from cards where queue in (2, 3) and due <= ?", col.sched.today))
        engine.set_today_limits(DECK, new=8)
        met, _ = sit(col, engine)
        assert due <= set(met), f"day {day}: due cards that never came up"
        met_ever |= set(met)
        assert not col.db.scalar("select count() from cards where queue in (2, 3) and due <= ?", col.sched.today)
        tomorrow(col)
    assert len(met_ever) == 60


def test_a_filtered_deck_does_lose_them(exam):
    """What this replaces, so that nobody goes back to it: the same two days with Anki's filtered deck."""
    col, state, engine = exam
    fd = col.sched.get_or_create_filtered_deck(deck_id=0)
    fd.name = "Samo tri"
    fd.config.search_terms[0].search = f"deck:{DECK} Pomembnost:★★★"
    col.sched.add_or_update_filtered_deck(fd)
    state.settings["studies_deck"] = "Samo tri"
    met, _ = sit(col, engine)
    assert len(set(met)) == 20
    tomorrow(col, 3)
    assert col.db.scalar("select count() from cards where queue = 2 and due <= ?", col.sched.today) == 20
    assert engine.studies_next()["done"]  # twenty cards are due, and the filtered deck knows nothing of them
    # the way out: the shelf finds their deck, even though the filtered deck is empty
    assert engine.studies_filter() == {"filtered": True, "home": DECK}
    assert engine.studies_home()["deck"] == DECK
    assert engine.studies_counts()["review"] == 20


def test_the_order(exam):
    """Due cards that fit, new ones that fit, and only then what is due outside the choice."""
    col, state, engine = exam
    engine.set_studies_filter(stars=[3, 1])
    engine.set_today_limits(DECK, new=10)
    sit(col, engine)
    tomorrow(col, 4)
    engine.set_studies_filter(stars=[3])
    engine.set_today_limits(DECK, new=5)
    seen = []
    while not (res := engine.studies_next())["done"]:
        c = col.get_card(res["card"]["cid"])
        if c.type != 1:
            seen.append((stars_of(col, c.id), c.type == 0, res["card"]["outside"]))
        engine.studies_answer(c.id, "good")
        col.db.execute("update cards set due = due - 100000 where queue = 1")
    kinds = [k for i, k in enumerate(seen) if i == 0 or seen[i - 1] != k]
    assert kinds == [(3, False, False), (3, True, False), (1, False, True)]


def test_stars_first_keeps_everything(exam):
    col, state, engine = exam
    engine.set_studies_filter(first=True)
    first = [c for c in dict.fromkeys(sit(col, engine)[0])]
    assert len(first) == 60
    assert [stars_of(col, c) for c in first] == [3] * 20 + [2] * 20 + [1] * 20
    assert first[:20] == sorted(first[:20])  # inside a rating, the deck's own order


def test_topics_and_stars_together_and_what_plan_today_offers(exam):
    col, state, engine = exam
    info = engine.studies_filter()
    assert [(r["stars"], r["new"]) for r in info["ranks"]] == [(3, 20), (2, 20), (1, 20)]
    assert [t["name"] for t in info["names"]] == ["01 Tema A", "02 Tema B", "03 Tema C"]
    assert not info["active"]
    engine.set_studies_filter(topics=["02 Tema B"])
    info = engine.studies_filter()
    assert sum(r["new"] for r in info["ranks"]) == 20 and engine.studies_counts()["new"] == 20
    engine.set_studies_filter(stars=[3])
    assert engine.studies_counts()["new"] == info["ranks"][0]["new"]
    met, _ = sit(col, engine)
    assert {col.get_card(c).note()["Tema"] for c in met} == {"02 Tema B"}
    engine.set_studies_filter(stars=[], topics=[])
    assert state.settings["studies_filter"] == {}


def test_the_choice_belongs_to_its_deck_and_survives_a_restart(exam):
    col, state, engine = exam
    engine.set_studies_filter(stars=[3], first=True)
    other = col.decks.id("Drugi izpit")
    state.settings["studies_deck"] = "Drugi izpit"
    assert not engine.studies_filter()["active"]
    state.settings["studies_deck"] = DECK
    assert GameState(state.folder).settings["studies_filter"][str(col.decks.id_for_name(DECK))] == {"stars": [3], "topics": [], "first": True}
    col.decks.rename(col.decks.id_for_name(DECK), "Izpit januar")
    state.settings["studies_deck"] = "Izpit januar"
    assert engine.studies_filter()["stars"] == [3] and other


def test_counts_match_anki_when_nothing_is_left_out(exam):
    """With everything chosen the shelf must count what Anki counts, whatever the limits, also with subdecks."""
    col, state, engine = exam
    sub = col.decks.id(DECK + "::Dodatek")
    col.set_deck(col.db.list("select id from cards order by id desc limit 15"), sub)
    everything = {"stars": [3, 2, 1], "topics": [], "first": False}
    did = col.decks.id_for_name(DECK)
    for day in range(6):
        for new, rev in ((9999, 9999), (7, 9999), (7, 4), (0, 3)):
            engine.set_today_limits(DECK, new=new, review=rev)
            anki = engine.studies_counts()
            assert engine.shelf.counts(did, everything) == anki, (day, new, rev)
        engine.set_today_limits(DECK, new=6, review=9999)
        for _ in range(9):
            res = engine.studies_next()
            if not res["done"]:
                engine.studies_answer(res["card"]["cid"], "good" if day % 2 else "again")
        col.db.execute("update cards set due = due - 100000 where queue = 1")
        for _ in range(40):
            if (res := engine.studies_next())["done"]:
                break
            engine.studies_answer(res["card"]["cid"], "good")
            col.db.execute("update cards set due = due - 100000 where queue = 1")
        tomorrow(col, 2)


def test_subdeck_limits_hold(exam):
    col, state, engine = exam
    sub = col.decks.id(DECK + "::Dodatek")
    col.set_deck(col.db.list("select id from cards order by id desc limit 30"), sub)
    engine.set_today_limits(DECK + "::Dodatek", new=2)
    engine.set_studies_filter(stars=[3, 2])
    met = set(sit(col, engine)[0])
    assert sum(1 for c in met if col.get_card(c).did == sub) == 2


def test_undo_goes_back_more_than_one_answer(exam):
    """Anki throws its history away when it refuses a card, so the shelf must never let it come to that."""
    col, state, engine = exam
    engine.set_studies_filter(stars=[3])
    cids = []
    for _ in range(3):
        engine.studies_counts()
        cid = engine.studies_next()["card"]["cid"]
        engine.studies_answer(cid, "good")
        cids.append(cid)
    engine.studies_next()
    assert engine.can_undo()
    engine.undo()
    assert engine.studies_next()["card"]["cid"] == cids[-1]
    assert col.undo_status().undo == "Answer Card"
    col.undo()
    assert [col.get_card(c).reps for c in cids] == [1, 0, 0]


def test_a_choice_changed_while_a_card_lies_open(exam):
    col, state, engine = exam
    for before, after in (({"stars": [3]}, {"stars": []}), ({"stars": []}, {"stars": [2]})):
        engine.set_studies_filter(**before)
        cid = engine.studies_next()["card"]["cid"]
        engine.set_studies_filter(**after)
        engine.studies_counts()
        engine.studies_answer(cid, "good")
        assert col.get_card(cid).reps == 1


def test_cards_away_in_a_filtered_deck_are_seen_and_brought_home(exam):
    col, state, engine = exam
    fd = col.sched.get_or_create_filtered_deck(deck_id=0)
    fd.name = "Včeraj"
    fd.config.search_terms[0].search = f"deck:{DECK}"
    fd.config.search_terms[0].limit = 12
    col.sched.add_or_update_filtered_deck(fd)
    away = engine.studies_filter()["away"]
    assert [(a["name"], a["cards"]) for a in away] == [("Včeraj", 12)]
    assert engine.studies_home()["count"] == 12
    assert not engine.studies_filter()["away"] and engine.studies_counts()["new"] == 60
    state.settings["studies_deck"] = "Včeraj"
    with pytest.raises(GameError):
        engine.set_studies_filter(stars=[3])


@pytest.mark.parametrize("search", ["deck:Praper", "deck:Praper*", '"deck:Praper"', "deck:Praper tag:jedro", "tag:jedro", "tag:jedro -is:suspended", "(deck:Praper tag:jedro)"])
@pytest.mark.parametrize("done", [False, True])
def test_the_way_home_leads_to_the_whole_deck(exam, search, done):
    """Not to the one chapter whose cards happen to be left in the filtered deck."""
    col, state, engine = exam
    basic = col.models.by_name("Basic")
    for i in range(24):
        n = col.new_note(basic)
        n["Front"], n["Back"], n.tags = f"Kdo {i}?", f"Avtor {i}", ["jedro"]
        col.add_note(n, col.decks.id(f"Praper::{i // 8 + 1:02d} Poglavje"))
    fd = col.sched.get_or_create_filtered_deck(deck_id=0)
    fd.name = "Jedro"
    fd.config.search_terms[0].search, fd.config.search_terms[0].limit = search, 5  # five cards, all from one chapter
    fd.config.search_terms[0].order = 5
    col.sched.add_or_update_filtered_deck(fd)
    state.settings["studies_deck"] = "Jedro"
    if done:
        sit(col, engine)
    assert engine.studies_filter() == {"filtered": True, "home": "Praper"}
    assert engine.studies_home()["deck"] == "Praper"
    assert engine.studies_counts()["new"] + col.db.scalar("select count() from cards where type = 2") == 24


def test_what_counts_as_a_rating():
    assert [shelf.rate(v, False) for v in ("★★★", "★★☆", "⭐⭐", "2/3", "3", "beseda", "")] == [3, 2, 2, 2, None, None, None]
    assert shelf.rate("3", True) == 3
    assert [shelf.rate_tags(t) for t in ("izpit P1 T03", "p3", "praper::jedro", "podrobnost", "P10 T01")] == [3, 1, 3, 1, 0]
    assert sorted(["10 Z", "2 B", "01 A"], key=shelf.natural) == ["01 A", "2 B", "10 Z"]
    assert shelf.clean({"stars": ["3", 9, "x"], "topics": ["a", "a"]}) == {"stars": [3], "topics": ["a"], "first": False}


def test_decks_without_stars_use_tags_and_subdecks(exam):
    """His older decks: a subdeck for each chapter, and the tags jedro and podrobnost instead of a field."""
    col, state, engine = exam
    basic = col.models.by_name("Basic")
    for i in range(20):
        n = col.new_note(basic)
        n["Front"], n["Back"] = f"Kdo {i}?", f"Avtor {i}"
        n.tags = ["jedro" if i % 2 else "podrobnost"]
        col.add_note(n, col.decks.id(f"Praper::{i % 4 + 1:02d} Poglavje"))
    state.settings["studies_deck"] = "Praper"
    info = engine.studies_filter()
    assert [(r["stars"], r["new"]) for r in info["ranks"]] == [(3, 10), (1, 10)]
    assert [t["name"] for t in info["names"]] == [f"{i:02d} Poglavje" for i in (1, 2, 3, 4)]
    engine.set_studies_filter(stars=[3], topics=["02 Poglavje"])
    assert engine.studies_counts()["new"] == 5


def test_a_big_deck_stays_quick(exam):
    col, state, engine = exam
    nt = col.models.by_name("Psiho vprašanja")
    did = col.decks.id_for_name(DECK)
    for i in range(1500):
        n = col.new_note(nt)
        n["Tema"], n["Pomembnost"], n["Vprašanje"], n["Odgovor"] = f"{i % 14:02d} T", STARS[1 + i % 3], f"Dolgo {i}?", "x" * 300
        col.add_note(n, did)
    engine.set_studies_filter(stars=[3], first=True)
    engine.studies_next()
    start = time.time()
    for _ in range(10):
        engine.studies_answer(engine.studies_next()["card"]["cid"], "good")
    assert (time.time() - start) / 10 < 0.12
