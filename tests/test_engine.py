"""Engine tests against a real Anki collection (Anki's own Python package).

Run:  python -m pytest tests -q
They build a Core 2000-style note type from tests/fixtures/core2000_sample.txt,
create review history, make cards overdue, then drive the game's engine.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "addon"))

from anki.collection import Collection  # noqa: E402  (first, avoids a circular import)
from anki.cards import Card  # noqa: E402
from anki.scheduler.v3 import CardAnswer  # noqa: E402

from hoederer import fields as fieldmap  # noqa: E402
from hoederer.engine import SIEGE_TAG, Engine, GameError  # noqa: E402
from hoederer.state import GameState  # noqa: E402

FIELDS = [
    "Optimized-Voc-Index", "Vocabulary-Kanji", "Vocabulary-Furigana", "Vocabulary-Kana",
    "Vocabulary-English", "Vocabulary-Audio", "Vocabulary-Pos", "Caution", "Expression",
    "Reading", "Sentence-Kana", "Sentence-English", "Sentence-Clozed", "Sentence-Audio",
    "Notes", "Core-Index", "Optimized-Sent-Index", "Frequency",
]
DECK = "KANJI::Core 2000 kanji vocab"
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "core2000_sample.txt")


def build_collection(path: str, fsrs: bool = os.environ.get("HOEDERER_TEST_FSRS", "1") == "1") -> Collection:
    col = Collection(path)
    col.set_config("fsrs", fsrs)
    mm = col.models
    nt = mm.new("Core 2000")
    for name in FIELDS:
        mm.add_field(nt, mm.new_field(name))
    tmpl = mm.new_template("Recognition")
    tmpl["qfmt"] = "{{Vocabulary-Kanji}}"
    tmpl["afmt"] = "{{FrontSide}}<hr id=answer>{{Vocabulary-Kana}}<br>{{Vocabulary-English}}"
    mm.add_template(nt, tmpl)
    mm.add(nt)
    nt = mm.by_name("Core 2000")
    did = col.decks.id(DECK)
    with open(FIXTURE, encoding="utf-8") as f:
        rows = [line.rstrip("\n").split("\t") for line in f if not line.startswith("#")]
    for row in rows:
        note = col.new_note(nt)
        for i, name in enumerate(FIELDS):
            note[name] = row[i]
        if len(row) > 18 and row[18].strip():
            note.tags = row[18].split()
        col.add_note(note, did)
    return col


def study(col: Collection, rounds: int) -> None:
    """Answer the queue Good, repeatedly, as the normal reviewer would."""
    col.decks.select(col.decks.id_for_name(DECK))
    for _ in range(rounds):
        qc = col.sched.get_queued_cards(fetch_limit=1)
        if not qc.cards:
            break
        top = qc.cards[0]
        card = Card(col, backend_card=top.card)
        card.start_timer()
        col.sched.answer_card(col.sched.build_answer(card=card, states=top.states, rating=CardAnswer.GOOD))


def make_overdue(col: Collection, days: int = 40) -> list[int]:
    ids = col.find_cards(f'"deck:{DECK}" is:review')
    today = col.sched.today
    col.db.execute(f"update cards set due = ? where id in ({','.join(map(str, ids))})", today - days)
    return list(ids)


@pytest.fixture()
def world():
    tmp = tempfile.mkdtemp()
    col = build_collection(os.path.join(tmp, "collection.anki2"))
    # graduate the first 30 cards into review, then push them overdue
    deck_conf = col.decks.config_dict_for_deck_id(col.decks.id_for_name(DECK))
    deck_conf["new"]["perDay"] = 30
    col.decks.update_config(deck_conf)
    for _ in range(4):
        study(col, 200)
        col.db.execute("update cards set due = due - 100000 where queue = 1")  # skip intraday waits
    overdue = make_overdue(col)
    state = GameState(os.path.join(tmp, "user_files"))
    state.settings["deck"] = DECK
    engine = Engine(col, state)
    yield col, state, engine, overdue
    col.close()
    shutil.rmtree(tmp, ignore_errors=True)


def snapshot(col: Collection, cid: int) -> tuple:
    c = col.get_card(cid)
    ms = c.memory_state
    return (c.type, c.queue, c.due, c.ivl, c.reps, c.lapses, round(ms.stability, 4) if ms else None)


def test_profile_detected():
    profile, mapping = fieldmap.detect(FIELDS)
    assert profile == "Core 2000"
    assert mapping["reading"] == "Vocabulary-Kana"


def test_overdue_setup(world):
    col, state, engine, overdue = world
    assert len(overdue) >= 20
    assert engine.deck_name() == DECK
    assert len(engine.siege_pool()) == len(overdue)


def test_payload_fields(world):
    col, state, engine, overdue = world
    engine.siege_begin(backup=lambda: None)
    res = engine.siege_next()
    card = res["card"]
    assert card["word"] and card["readings"]
    assert "<script" not in card["sentence_furigana"]
    assert card["sentence_furigana"].count("<ruby>") >= 0
    assert card["mode"] == "siege"


def test_siege_keep_matches_reviewer(world, tmp_path):
    """Keeping a card in the Siege gives the same schedule as answering Good in the reviewer."""
    col, state, engine, overdue = world
    engine.siege_begin(backup=lambda: None)
    first = engine.siege_next()["card"]["cid"]
    # same card, answered Good with states taken the normal way
    expected_states = col._backend.get_scheduling_states(first)
    engine.siege_answer(first, "keep")
    after = col.get_card(first)
    assert after.type == 2 and after.queue == 2
    assert after.due > col.sched.today
    assert after.ivl == expected_states.good.normal.review.scheduled_days


def test_siege_lost_resets_and_undo_restores(world):
    col, state, engine, overdue = world
    engine.siege_begin(backup=lambda: None)
    cid = engine.siege_next()["card"]["cid"]
    before = snapshot(col, cid)
    res = engine.siege_answer(cid, "lost")
    assert res["reset"]
    card = col.get_card(cid)
    assert card.type == 0 and card.queue == 0
    assert card.note().has_tag(SIEGE_TAG)
    assert engine.can_undo()
    engine.undo()
    assert snapshot(col, cid) == before
    assert not col.get_card(cid).note().has_tag(SIEGE_TAG)


def test_siege_cap_and_break(world):
    col, state, engine, overdue = world
    state.settings["siege_daily_cap"] = 100
    engine.siege_begin(backup=lambda: None)
    answered = 0
    while True:
        res = engine.siege_next()
        if res["done"]:
            break
        cid = res["card"]["cid"]
        engine.siege_answer(cid, "keep" if answered % 3 else "lost")
        state.record_answer(engine.today(), rating="good", reading_right=True, typo=False, override=False,
                            time_ms=1000, momentum=0, siege_outcome="keep" if answered % 3 else "lost")
        answered += 1
    assert res["broken"] is True
    assert answered == len(overdue)
    assert state.data["phase"] == "campaign"
    lost = col.find_cards(f"tag:{SIEGE_TAG}")
    assert len(lost) == len([i for i in range(answered) if i % 3 == 0])


def test_siege_lost_restores_original_position(world):
    col, state, engine, overdue = world
    engine.siege_begin(backup=lambda: None)
    cid = engine.siege_next()["card"]["cid"]
    engine.siege_answer(cid, "lost")
    reset = col.get_card(cid)
    untouched_new = [col.get_card(c) for c in col.find_cards(f'"deck:{DECK}" is:new -tag:{SIEGE_TAG}')]
    assert untouched_new, "fixture should still have new cards"
    # reclaimed cards come back before the never-studied ones
    assert reset.due < min(c.due for c in untouched_new)


def test_the_shelfs_queue_never_blocks_the_siege(world):
    """Counting the shelf's cards at camp leaves a queue in Anki that used to refuse the first word held after it."""
    col, state, engine, overdue = world
    add_studies_notes(col)
    state.settings["studies_deck"] = PSY
    engine.siege_begin(backup=lambda: None)
    for outcome in ("keep", "keep", "lost", "keep"):
        engine.studies_counts()  # what the camp does
        cid = engine.siege_next()["card"]["cid"]
        before = snapshot(col, cid)
        engine.siege_answer(cid, outcome)
        assert snapshot(col, cid) != before and engine.can_undo()
        engine.undo()
        assert snapshot(col, cid) == before
        assert engine.siege_next()["card"]["cid"] == cid
        engine.studies_counts()  # and even with the card already shown
        engine._current or engine.siege_next()
        engine.siege_answer(cid, outcome)
        assert snapshot(col, cid) != before and engine.can_undo()


def test_contract_answer_and_undo(world):
    col, state, engine, overdue = world
    res = engine.contract_next()
    assert not res["done"]
    cid = res["card"]["cid"]
    before = snapshot(col, cid)
    engine.contract_answer(cid, "again")
    assert snapshot(col, cid) != before
    engine.undo()
    assert snapshot(col, cid) == before


def test_wrong_card_rejected(world):
    col, state, engine, overdue = world
    res = engine.contract_next()
    with pytest.raises(GameError):
        engine.contract_answer(res["card"]["cid"] + 1, "good")


def test_undo_refuses_foreign_ops(world):
    col, state, engine, overdue = world
    res = engine.contract_next()
    engine.contract_answer(res["card"]["cid"], "good")
    # an unrelated change made outside the game
    col.sched.suspend_cards([overdue[-1]])
    assert not engine.can_undo()
    with pytest.raises(GameError):
        engine.undo()


def test_state_ledger_undo(tmp_path):
    state = GameState(str(tmp_path))
    for cid in range(1, 11):
        state.record_answer(5, rating="good", reading_right=True, typo=False, override=False, time_ms=4000, momentum=3, cid=cid, kind="new")
    assert state.day(5)["answered"] == 10 and state.data["supplies"] == 4
    for _ in range(9):
        state.undo_last_answer()
    state.undo_last_answer()
    assert state.day(5)["answered"] == 0 and state.data["supplies"] == 0
    reloaded = GameState(str(tmp_path))
    assert reloaded.day(5)["answered"] == 0


def test_siege_daily_cap(world):
    col, state, engine, overdue = world
    state.settings["siege_daily_cap"] = 5  # below the UI minimum, to test the stop
    engine.siege_begin(backup=lambda: None)
    for i in range(5):
        res = engine.siege_next()
        assert not res["done"]
        engine.siege_answer(res["card"]["cid"], "keep")
        state.record_answer(engine.today(), rating="good", reading_right=True, typo=False, override=False,
                            time_ms=1000, momentum=i, siege_outcome="keep")
    res = engine.siege_next()
    assert res["done"] and not res["broken"]
    assert res["status"]["today"] == 5


def test_portrait_settings_clamped(tmp_path):
    state = GameState(str(tmp_path))
    state.set_setting("portrait_zoom", 9)
    state.set_setting("portrait_focus_y", -5)
    state.set_setting("portrait_backdrop", "parchment")
    assert state.settings["portrait_zoom"] == 3.0
    assert state.settings["portrait_focus_y"] == 0
    assert state.settings["portrait_backdrop"] == "parchment"
    with pytest.raises(ValueError):
        state.set_setting("portrait_backdrop", "neon")
    assert state.data["player"]["name"] == "Luke"


def _play(state, day, n=1, completed=False):
    for _ in range(n):
        state.record_answer(day, rating="good", reading_right=True, typo=False, override=False, time_ms=1000, momentum=0)
    if completed:
        state.day(day)["contract_completed"] = True


def test_clarity_follows_regularity(tmp_path):
    state = GameState(str(tmp_path))
    assert state.clarity(100)["tier"] == 0  # never played: clear
    _play(state, 100, completed=True)
    assert state.clarity(101)["value"] == 100  # played yesterday
    assert state.clarity(102)["value"] == 85   # one day missed: still clear
    assert state.clarity(103)["tier"] == 1     # two missed
    assert state.clarity(104)["tier"] == 1     # three missed (55)
    assert state.clarity(105)["tier"] == 2     # four missed (40)
    assert state.clarity(106)["tier"] == 3     # five missed (25)
    # coming back after five missed days: a few cards help a little, a finished day restores most
    _play(state, 106, n=5)
    assert state.clarity(106)["value"] == 35
    _play(state, 106, n=20)
    assert state.clarity(106)["value"] == 75
    state.day(106)["contract_completed"] = True
    assert state.clarity(106)["value"] == 92 and state.clarity(106)["tier"] == 0
    # the Siege share counts as a finished day
    _play(state, 112, n=1)
    assert state.clarity(112, share_done=True)["value"] == 92


def test_horror_setting_validated(tmp_path):
    state = GameState(str(tmp_path))
    assert state.settings["horror_effects"] == "full"
    state.set_setting("horror_effects", "reduced")
    with pytest.raises(ValueError):
        state.set_setting("horror_effects", "max")


# ---------------------------------------------------------------------------
# studies mode

PSY = "Psychology::Social"


def add_studies_notes(col: Collection) -> dict:
    did = col.decks.id(PSY)
    basic = col.models.by_name("Basic")
    reverse = col.models.by_name("Basic (and reversed card)")
    cloze = col.models.by_name("Cloze")
    ids = {}
    n = col.new_note(basic)
    n["Front"] = "Who proposed the hierarchy of needs?"
    n["Back"] = "Abraham Maslow / Maslow"
    col.add_note(n, did); ids["short"] = n.id
    n = col.new_note(basic)
    n["Front"] = "What is the fundamental attribution error?"
    n["Back"] = "<ul><li>Overestimating <b>dispositional</b> causes</li><li>Underestimating situational causes</li></ul> of <i>other people's</i> behaviour"
    col.add_note(n, did); ids["long"] = n.id
    n = col.new_note(cloze)
    n["Text"] = "{{c1::Classical conditioning}} pairs a neutral stimulus with an {{c2::unconditioned stimulus::stimulus type}}."
    n["Back Extra"] = "Pavlov"
    col.add_note(n, did); ids["cloze"] = n.id
    n = col.new_note(reverse)
    n["Front"] = "Cognitive dissonance"
    n["Back"] = "Discomfort from holding conflicting beliefs or acting against them"
    col.add_note(n, did); ids["reverse"] = n.id
    return ids


def payload_for(engine, col, nid, ord_=0):
    cid = [c for c in col.find_cards(f"nid:{nid}") if col.get_card(c).ord == ord_][0]
    return engine.studies_payload(col.get_card(cid))


def test_studies_payloads(world):
    col, state, engine, overdue = world
    ids = add_studies_notes(col)
    short = payload_for(engine, col, ids["short"])
    assert short["check"] == "typed" and short["answers"] == ["Abraham Maslow", "Maslow"]
    long_ = payload_for(engine, col, ids["long"])
    assert long_["check"] == "self" and "<li>" in long_["answer"] and "<b>dispositional</b>" in long_["answer"]
    c1 = payload_for(engine, col, ids["cloze"], 0)
    assert c1["card_type"] == "cloze" and c1["check"] == "typed"
    assert "cloze-gap" in c1["prompt"] and "Classical conditioning" not in c1["prompt"]
    assert "unconditioned stimulus" in c1["prompt"]  # the other cloze stays visible
    assert c1["answers"] == ["Classical conditioning"] and "Pavlov" in c1["extra"]
    c2 = payload_for(engine, col, ids["cloze"], 1)
    assert "[stimulus type]" in c2["prompt"] and c2["answers"] == ["unconditioned stimulus"]
    rev = payload_for(engine, col, ids["reverse"], 1)
    assert rev["prompt"].startswith("Discomfort") and rev["answer"] == "Cognitive dissonance" and rev["check"] == "typed"


def test_studies_session_answers(world):
    col, state, engine, overdue = world
    add_studies_notes(col)
    state.settings["studies_deck"] = "Psychology"  # parent deck includes the subdeck
    assert engine.studies_counts()["new"] >= 4
    res = engine.studies_next()
    assert not res["done"] and res["card"]["mode"] == "studies"
    cid = res["card"]["cid"]
    engine.studies_answer(cid, "good")
    assert col.get_card(cid).type != 0
    engine.undo()
    assert col.get_card(cid).type == 0
    # the language deck selection is unaffected
    assert engine.contract_next()["card"]["mode"] == "contract"


def test_studies_ledger_and_clarity(tmp_path):
    state = GameState(str(tmp_path))
    state.record_answer(200, rating="good", reading_right=False, typo=False, override=False, time_ms=9000, momentum=0, track="studies")
    day = state.day(200)
    assert day["studies_answered"] == 1 and day["supplies_earned"] == 0 and state.data["supplies"] == 0
    day["studies_completed"] = True
    assert state.clarity(200)["value"] >= 92


def test_campaign_pool_fixed_at_the_break_and_secured_share(world):
    col, state, engine, overdue = world
    assert engine.campaign_pool() == []  # nothing before the Siege breaks
    state.settings["siege_daily_cap"] = 250
    engine.siege_begin(backup=lambda: None)
    n = 0
    while True:
        res = engine.siege_next()
        if res["done"]:
            break
        engine.siege_answer(res["card"]["cid"], "lost" if n % 2 else "keep")
        n += 1
    pool = engine.campaign_pool()
    lost = set(col.find_cards(f"tag:{SIEGE_TAG}"))
    new = set(col.find_cards(f'"deck:{DECK}" is:new'))
    assert set(pool) == lost | new and len(pool) > 0
    assert engine.campaign_progress()["share"] == 0.0
    # a pool card graduates to a 10-day interval: it counts as secured
    col.db.execute(f"update cards set type = 2, queue = 2, ivl = 10 where id = {pool[0]}")
    prog = engine.campaign_progress()
    assert prog["secured"] == 1 and abs(prog["share"] - 1 / len(pool)) < 1e-9
    # fixed: later new cards don't join it
    assert engine.campaign_pool() == pool


def test_current_info_reports_kind_before_grading(world):
    col, state, engine, overdue = world
    res = engine.contract_next()
    cid = res["card"]["cid"]
    info = engine.current_info(cid)
    assert info["kind"] == res["card"]["kind"] and info["leech"] is False
    assert engine.current_info(cid + 1) == {"kind": "review", "leech": False}



def test_day_dates_label_the_last_days(world):
    col, state, engine, _ = world
    days = engine.day_dates(30)
    assert len(days) == 30 and days[-1]["ago"] == 0 and days[0]["ago"] == 29 and days[-1]["date"] > days[0]["date"]
