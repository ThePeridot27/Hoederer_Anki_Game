"""v0.5 medic's shelf: crate rewards, daily goal, field roles, Anki's today-only limits."""

from __future__ import annotations

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "addon"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from anki.collection import Collection  # noqa: E402,F401  (first, avoids a circular import)

from hoederer.state import STUDIES_CRATE, GameState  # noqa: E402
from test_engine import add_studies_notes, world  # noqa: E402,F401  (fixture)


_CIDS = iter(range(1, 10**9))


def answer(state, day, track="studies", goal=0, rating="good", kind="new", cid=None):
    return state.record_answer(day, rating=rating, reading_right=False, typo=False, override=False,
                               time_ms=4000, momentum=0, track=track, studies_goal=goal,
                               cid=next(_CIDS) if cid is None else cid, kind=kind)


@pytest.fixture()
def state(tmp_path):
    return GameState(str(tmp_path / "uf"))


# --- rewards ---------------------------------------------------------------------

def test_crates_pay_every_ten_and_undo_takes_them_back(state):
    for i in range(STUDIES_CRATE - 1):
        assert answer(state, 300, rating="again" if i % 2 else "good")["supplies"] == 0
    assert state.data["supplies"] == 0
    delta = answer(state, 300)
    assert delta["supplies"] == 10 and delta["studies_crates"] == 1
    day = state.day(300)
    assert day["studies_crates"] == 1 and state.data["supplies"] == 10 and day["supplies_earned"] == 10
    state.undo_last_answer()
    assert state.data["supplies"] == 0 and state.day(300)["studies_crates"] == 0 and state.day(300)["studies_cards"] == 9
    # the count survives a break: a new GameState on the same folder keeps today's progress
    reopened = GameState(state.folder)
    assert reopened.studies_today(300)["answered"] == 9 and reopened.studies_today(300)["to_next_crate"] == 1
    assert answer(reopened, 300)["supplies"] == 10


def test_numeric_goal_pays_once_and_counts_for_clarity(state):
    for _ in range(11):
        answer(state, 400, goal=12)
    assert state.data["supplies"] == 10 and not state.day(400)["studies_completed"]
    delta = answer(state, 400, goal=12)
    assert delta["studies_goal"] == 1 and delta["supplies"] == 10
    assert state.day(400)["studies_completed"] and state.clarity(400)["value"] >= 92
    assert answer(state, 400, goal=12)["studies_goal"] == 0  # once a day
    state.undo_last_answer()
    state.undo_last_answer()  # the goal-reaching answer
    assert not state.day(400)["studies_completed"] and state.data["supplies"] == 10


def test_clearing_the_shelf_pays_the_goal_and_undo_reverts_it(state):
    assert state.complete_studies_goal(500) == 0  # nothing answered yet: nothing to pay
    for _ in range(3):
        answer(state, 500)
    assert state.complete_studies_goal(500) == 10
    assert state.complete_studies_goal(500) == 0
    assert state.day(500)["studies_completed"] and state.data["supplies"] == 10
    state.undo_last_answer()
    assert not state.day(500)["studies_completed"] and state.data["supplies"] == 0


def test_language_answers_pay_by_the_bundle(state):
    # v0.7 (D59): kanji cards pay by the bundle of 10, not one supply per answer
    for _ in range(9):
        assert answer(state, 600, track="language")["supplies"] == 0
    assert answer(state, 600, track="language")["supplies"] == 4
    assert state.data["supplies"] == 4 and state.day(600)["studies_answered"] == 0 and state.day(600)["bundles"] == 1


def test_studies_settings(state):
    assert state.settings["studies_commit"] == "think" and state.settings["studies_goal"] == 0
    for value in ("think", "short", "type"):
        state.set_setting("studies_commit", value)
    with pytest.raises(ValueError):
        state.set_setting("studies_commit", "shout")
    state.set_setting("studies_goal", "45")
    assert state.settings["studies_goal"] == 45
    for bad in (-1, 1001):
        with pytest.raises(ValueError):
            state.set_setting("studies_goal", bad)
    with pytest.raises(ValueError):
        state.set_setting("studies_layout", {})
    assert state.set_studies_layout("NT", "Tema", "hide") == {"Tema": "hide"}
    assert state.set_studies_layout("NT", "Tema", "auto") == {}
    with pytest.raises(ValueError):
        state.set_studies_layout("NT", "Tema", "shout")


# --- which front field is the question ---------------------------------------------

def make_note_type(col, name, fields, qfmt, afmt):
    mm = col.models
    nt = mm.new(name)
    for f in fields:
        mm.add_field(nt, mm.new_field(f))
    t = mm.new_template("Card 1")
    t["qfmt"], t["afmt"] = qfmt, afmt
    mm.add_template(nt, t)
    mm.add(nt)
    return mm.by_name(name)


def test_roles_from_names_and_repetition(world):
    col, state, engine, _ = world
    nt = make_note_type(col, "Psiho vprašanja", ["Tema", "Pomembnost", "Vprašanje", "Odgovor", "Vir"],
                        "{{Tema}}<br>{{Pomembnost}}<br>{{Vprašanje}}", "{{FrontSide}}<hr id=answer>{{Odgovor}}<br>{{Vir}}")
    did = col.decks.id("Psihologija")
    nids = []
    for i in range(12):
        n = col.new_note(nt)
        n["Tema"] = "02 Vrste svetovanja in Programske smernice" if i % 2 else "03 Teorije razvoja"
        n["Pomembnost"] = "★★★" if i % 3 else "★"
        n["Vprašanje"] = f"Razloži pojem številka {i}."
        n["Odgovor"] = "<ul><li>ena</li><li>dva</li></ul>"
        n["Vir"] = "Učbenik, str. 12"
        col.add_note(n, did)
        nids.append(n.id)
    card = col.get_card(col.find_cards(f"nid:{nids[1]}")[0])
    p = engine.studies_payload(card)
    roles = {x["field"]: x["role"] for x in p["prompt_parts"]}
    assert roles == {"Tema": "label", "Pomembnost": "badge", "Vprašanje": "question"}
    assert p["note_type"] == "Psiho vprašanja"
    assert p["extra_parts"] == [{"field": "Vir", "html": "Učbenik, str. 12"}]
    # the player can override a role; hidden fields leave the plain prompt
    state.set_studies_layout("Psiho vprašanja", "Tema", "hide")
    p = engine.studies_payload(card)
    tema = next(x for x in p["prompt_parts"] if x["field"] == "Tema")
    assert tema["role"] == "hide" and tema["auto"] is False and "Vrste svetovanja" not in p["prompt"]


def test_roles_with_generic_field_names(world):
    col, state, engine, _ = world
    nt = make_note_type(col, "Plain three", ["Field 1", "Field 2", "Field 3", "Field 4"],
                        "{{Field 1}}{{Field 2}}{{Field 3}}", "{{FrontSide}}<hr id=answer>{{Field 4}}")
    n = col.new_note(nt)
    n["Field 1"] = "02 Vrste svetovanja in Programske smernice in še nekaj daljšega besedila"
    n["Field 2"] = "★★★"
    n["Field 3"] = "Razloži krizno svetovanje."
    n["Field 4"] = "Odgovor"
    col.add_note(n, col.decks.id("Psihologija"))
    p = engine.studies_payload(col.get_card(col.find_cards(f"nid:{n.id}")[0]))
    roles = {x["field"]: x["role"] for x in p["prompt_parts"]}
    # a numbered heading is a label even when it is longer than the question
    assert roles == {"Field 1": "label", "Field 2": "badge", "Field 3": "question"}


def test_basic_cards_keep_one_question(world):
    col, state, engine, _ = world
    ids = add_studies_notes(col)
    cid = col.find_cards(f"nid:{ids['long']}")[0]
    p = engine.studies_payload(col.get_card(cid))
    assert [x["role"] for x in p["prompt_parts"]] == ["question"]
    cloze_cid = col.find_cards(f"nid:{ids['cloze']}")[0]
    pc = engine.studies_payload(col.get_card(cloze_cid))
    assert [x["role"] for x in pc["prompt_parts"]] == ["question"] and "cloze-gap" in pc["prompt_parts"][0]["html"]


# --- Anki's today-only limits ---------------------------------------------------------

def test_today_limits_set_clear_and_undo(world):
    col, state, engine, _ = world
    did = col.decks.id("Psihologija")
    basic = col.models.by_name("Basic")
    for i in range(40):
        n = col.new_note(basic)
        n["Front"], n["Back"] = f"q{i}", f"a{i}"
        col.add_note(n, did)
    state.settings["studies_deck"] = "Psihologija"
    usual = engine.studies_counts()["new"]
    lim = engine.set_today_limits("Psihologija", new=7)
    assert lim["new_today"] == 7 and engine.studies_counts()["new"] == 7
    assert col.undo_status().undo  # an undoable Anki operation
    col.undo()
    assert engine.studies_counts()["new"] == usual
    engine.set_today_limits("Psihologija", new=35, review=50)
    assert engine.studies_counts()["new"] == 35 and engine.deck_limits("Psihologija")["review_today"] == 50
    engine.set_today_limits("Psihologija", new="usual")
    assert engine.deck_limits("Psihologija")["new_today"] is None and engine.studies_counts()["new"] == usual
    from hoederer.engine import GameError
    with pytest.raises(GameError):
        engine.set_today_limits("Psihologija", new="lots")


def test_old_default_moves_to_reveal_once(tmp_path):
    import json as _json
    folder = tmp_path / "old"
    folder.mkdir()
    (folder / "save.json").write_text(_json.dumps({"settings": {"studies_commit": "type"}}), encoding="utf-8")
    st = GameState(str(folder))
    assert st.settings["studies_commit"] == "think"
    st.set_setting("studies_commit", "type")  # choosing it again later sticks
    assert GameState(str(folder)).settings["studies_commit"] == "type"


# --- filtered decks on the medic's shelf (v0.8.1) ---------------------------------------

def test_filtered_deck_on_the_medics_shelf(world):
    from hoederer.engine import GameError
    col, state, engine, _ = world
    did = col.decks.id("Psihologija")
    basic = col.models.by_name("Basic")
    for i in range(12):
        n = col.new_note(basic)
        n["Front"], n["Back"] = f"fq{i}", f"fa{i}"
        col.add_note(n, did)
    fd = col.sched.get_or_create_filtered_deck(deck_id=0)
    fd.name = "Exam cram"
    fd.config.search_terms[0].search = "deck:Psihologija"
    col.sched.add_or_update_filtered_deck(fd)
    assert "Exam cram" in engine.study_deck_names() and "Exam cram" not in engine.deck_names()
    assert engine.is_filtered("Exam cram") and not engine.is_filtered("Psihologija")
    state.settings["studies_deck"] = "Exam cram"
    assert engine.studies_deck_name() == "Exam cram"
    counts = engine.studies_counts()
    in_deck = set(col.find_cards('deck:"Exam cram"'))
    assert in_deck and sum(counts.values()) > 0
    lim = engine.deck_limits("Exam cram")
    assert lim["filtered"] is True and lim["new_usual"] is None
    with pytest.raises(GameError):
        engine.set_today_limits("Exam cram", new=3)
    res = engine.studies_next()
    assert not res["done"]
    cid = res["card"]["cid"]
    assert cid in in_deck  # the shelf serves the filtered deck's own queue
    engine.studies_answer(cid, "good")
    assert col.get_card(cid).reps == 1


def test_ctrl_z_after_the_next_card_is_shown(world):
    """The game shows the next card before you press Ctrl+Z; the answer must still come back (regular and filtered)."""
    from test_engine import snapshot
    col, state, engine, _ = world
    did = col.decks.id("Psihologija")
    basic = col.models.by_name("Basic")
    for i in range(12):
        n = col.new_note(basic)
        n["Front"], n["Back"] = f"uq{i}", f"ua{i}"
        col.add_note(n, did)
    for deck in ("Psihologija", "Exam cram"):
        if deck == "Exam cram":  # a filtered deck takes the cards out of their home deck, so it comes second
            fd = col.sched.get_or_create_filtered_deck(deck_id=0)
            fd.name = "Exam cram"
            fd.config.search_terms[0].search = "deck:Psihologija"
            col.sched.add_or_update_filtered_deck(fd)
        state.settings["studies_deck"] = deck
        for rating in ("again", "good"):
            cid = engine.studies_next()["card"]["cid"]
            before = snapshot(col, cid)
            engine.studies_answer(cid, rating)
            engine.studies_next()
            engine.undo()
            assert snapshot(col, cid) == before, (deck, rating)
    # once taken back, a second Ctrl+Z has nothing of the game's to undo
    cid = engine.studies_next()["card"]["cid"]
    engine.studies_answer(cid, "good")
    engine.undo()
    assert not engine.can_undo()
