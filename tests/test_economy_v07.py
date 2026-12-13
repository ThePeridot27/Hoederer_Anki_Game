"""v0.7 supplies (D59), Hoederer's meters (D60) and the campaign map's unlock rules (D61)."""

from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "addon"))

from anki.collection import Collection  # noqa: E402,F401  (first, avoids a circular import)

from hoederer.state import EPISODE_COST, WATCH_BONUS, GameState  # noqa: E402


@pytest.fixture()
def state(tmp_path):
    return GameState(str(tmp_path / "uf"))


def ans(state, day, cid, kind="review", track="language", rating="good", goal=0, leech=False, right=True):
    return state.record_answer(day, rating=rating, reading_right=right, typo=False, override=False, time_ms=3000,
                               momentum=0, track=track, studies_goal=goal, cid=cid, kind=kind, leech=leech)


def test_each_card_pays_once_a_day_whatever_the_grade(state):
    # ten review cards, each failed then passed: the retries never pay
    for cid in range(1, 11):
        ans(state, 10, cid, rating="again")
        ans(state, 10, cid, rating="good")
    day = state.day(10)
    assert day["lang_cards"] == 10 and day["answered"] == 20 and state.data["supplies"] == 2
    # the same cards again tomorrow pay again
    for cid in range(1, 11):
        ans(state, 11, cid)
    assert state.data["supplies"] == 4


def test_new_cards_are_worth_twice_reviews_and_mixed_bundles_carry(state):
    for cid in range(1, 11):
        ans(state, 20, cid, kind="new")
    assert state.data["supplies"] == 4
    # 3 new + 7 reviews = 2.6: pays 2 now, 0.6 carries into the next bundle
    for cid in range(11, 21):
        ans(state, 20, cid, kind="new" if cid < 14 else "review")
    assert state.data["supplies"] == 6 and state.day(20)["lang_tenths"] == 6


def test_studies_crates_new_and_review(state):
    for cid in range(1, 11):
        ans(state, 30, cid, kind="new", track="studies")
    for cid in range(11, 21):
        ans(state, 30, cid, kind="review", track="studies")
    assert state.data["supplies"] == 15 and state.day(30)["studies_crates"] == 2


def test_undo_reverses_bundles_carry_and_first_answer(state):
    for cid in range(1, 10):
        ans(state, 40, cid, kind="new" if cid % 2 else "review")
    before = dict(state.day(40))
    ans(state, 40, 10, kind="new")
    assert state.day(40)["bundles"] == 1
    state.undo_last_answer()
    day = state.day(40)
    for key in ("lang_cards", "lang_tenths", "bundles", "supplies_earned"):
        assert day[key] == before[key], key
    assert 10 not in day["paid_cards"]
    # answering it again pays as a first answer
    ans(state, 40, 10, kind="new")
    assert state.day(40)["bundles"] == 1


def test_watch_bonus_once_a_day_and_undoable(state):
    assert state.complete_watch(50) == 0  # nothing answered: nothing to pay
    ans(state, 50, 1)
    assert state.complete_watch(50) == WATCH_BONUS
    assert state.complete_watch(50) == 0
    assert state.day(50)["watch_done"] and state.clarity(50)["value"] >= 92
    state.undo_last_answer()
    assert not state.day(50)["watch_done"] and state.data["supplies"] == 0


def test_a_light_day_reaches_one_episode_with_either_deck(state):
    # about 100 kanji reviews and the watch finished
    for cid in range(1, 101):
        ans(state, 60, cid)
    state.complete_watch(60)
    assert state.day(60)["supplies_earned"] >= EPISODE_COST
    # about 40 medic's shelf reviews and the shelf cleared
    for cid in range(1001, 1041):
        ans(state, 61, cid, kind="review", track="studies")
    state.complete_studies_goal(61)
    assert state.day(61)["supplies_earned"] >= EPISODE_COST


def test_studies_goal_counts_cards_not_answers(state):
    for cid in range(1, 6):
        ans(state, 70, cid, track="studies", rating="again", goal=6)
        ans(state, 70, cid, track="studies", rating="again", goal=6)
    assert not state.day(70)["studies_completed"]
    assert ans(state, 70, 6, track="studies", goal=6)["studies_goal"] == 1


def test_trust_from_finished_days_with_slow_fall_and_fast_recovery(state):
    for d in range(100, 110):
        ans(state, d, d)
        state.complete_watch(d)
    assert state.meters(109)["trust"] == 10
    # five days away: drops by three when counted on day 115
    assert state.meters(115)["trust"] == 7
    ans(state, 115, 115)
    state.complete_watch(115)
    assert state.meters(115)["trust"] == 9  # the first day back counts double


def test_respect_from_beaten_frayed_words_and_the_siege(state):
    ans(state, 200, 5, leech=True, rating="again", right=False)
    assert state.meters(200)["respect"] == 0
    ans(state, 200, 5, leech=True)
    ans(state, 200, 5, leech=True)  # once per card per day
    assert state.meters(200)["respect"] == 1
    state.data["siege"]["broken_day"] = 200
    assert state.meters(200)["respect"] == 6
    state.undo_last_answer()
    state.undo_last_answer()
    assert state.meters(200)["respect"] == 5


def test_spend_never_goes_below_zero(state):
    state.add_bonus(1, 20)
    with pytest.raises(ValueError):
        state.spend(EPISODE_COST)
    state.add_bonus(1, 10)
    state.spend(EPISODE_COST)
    assert state.data["supplies"] == 0


def test_old_save_counts_seen_scenes_as_unlocked(tmp_path):
    import json
    folder = tmp_path / "old"
    folder.mkdir()
    (folder / "save.json").write_text(json.dumps({
        "story": {"seen": {"prologue": 3, "a1_night": 4}, "last_paced_day": 4},
        "days": {"3": {"answered": 150, "siege_kept": 90, "siege_lost": 60}},
    }))
    st = GameState(str(folder))
    assert st.data["story"]["unlocked"] == {"prologue": 3, "a1_night": 4}
    assert st.data["story"]["last_unlock_day"] == 4
    assert st.meters(4)["trust"] == 1  # an old Siege share day counts as finished


def test_daily_work_rule_and_fog(state):
    from hoederer.story import StoryBook
    book = StoryBook("/nonexistent", state)
    book.data = {"scenes": [
        {"id": "p", "title": "P", "part": "Prologue", "trigger": "first", "cost": "0", "order": 0},
        {"id": "c1a", "title": "One A", "part": "Chapter One", "leg": "1", "trigger": "first", "order": 1},
        {"id": "c1b", "title": "One B", "part": "Chapter One", "leg": "1", "trigger": "first", "order": 2},
        {"id": "c2a", "title": "Two A", "part": "Chapter Two", "leg": "2", "trigger": "first", "order": 3},
    ], "story": "{}"}
    state.data["supplies"] = 500
    sg = {"started": True, "broken": False, "initial": 10, "kept": 1, "lost": 1, "today": 0, "cap": 150}
    worked = {"studied_today": True}
    book.due(10, sg, worked)
    book.mark_seen("p", 10, {}, [])
    m = book.map(10, sg, worked)
    assert m["legs"][1]["reached"] and m["legs"][1]["title"] == "Chapter One"
    assert m["legs"][2]["title"] is None and not m["legs"][2]["nodes"]
    book.unlock("c1a", 10, sg, worked)
    book.mark_seen("c1a", 10, {}, [])
    book.unlock("c1b", 11, sg, worked)
    book.mark_seen("c1b", 11, {}, [])
    # no chapter spacing any more: the next chapter opens the next day after a day's work
    assert book.walk(12, sg, {"studied_today": False, "study_minutes": 5})[3]["status"] == "study"
    assert book.walk(12, sg, worked)[3]["status"] == "open"
    assert book.map(12, sg, worked)["legs"][2]["title"] == "Chapter Two"


def test_a_days_work_is_30_minutes_on_any_deck_or_a_finished_watch(state):
    for cid in range(1, 16):  # 15 shelf cards at 2 minutes each = 30 minutes
        ans(state, 300, cid, track="studies", kind="review")
        state.day(300)["time_ms"] += 0
    day = state.day(300)
    day["time_ms"] = 29 * 60_000
    assert not state.study_today(300)["done"] and state.study_today(300)["minutes"] == 29
    day["time_ms"] = 30 * 60_000
    assert state.study_today(300)["done"]
    assert state.meters(300)["trust"] == 1  # Trust counts a psychology-only day too
    ans(state, 301, 999)
    state.complete_watch(301)  # a short watch finished counts as a day's work
    assert state.study_today(301)["done"]
