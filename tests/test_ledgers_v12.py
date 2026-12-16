"""D72: the ledger and the casebook read figures frozen when you answer, so the past never changes."""
from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "addon"))
from anki.collection import Collection  # noqa: E402,F401  (first, avoids a circular import)

from hoederer.state import GameState  # noqa: E402


@pytest.fixture()
def state(tmp_path):
    return GameState(str(tmp_path / "uf"))


def ans(state, day, cid, track="language", rating="good", kind="review", ms=30_000):
    return state.record_answer(day, rating=rating, reading_right=rating == "good", typo=False, override=False, time_ms=ms,
                               momentum=0, track=track, cid=cid, kind=kind)


def test_each_deck_keeps_its_own_answers_lost_new_and_minutes(state):
    for i in range(6):
        ans(state, 100, 10 + i, "studies", "again" if i < 2 else "good", "new" if i < 3 else "review")
    for i in range(4):
        ans(state, 100, 50 + i, "language", "again" if i == 0 else "good", ms=60_000)
    med = state.track_stats("studies", 100, 30)
    kan = state.track_stats("language", 100, 30)
    assert (med["today"]["answers"], med["today"]["lost"], med["today"]["new"], med["today"]["minutes"]) == (6, 2, 3, 3.0)
    assert (kan["today"]["answers"], kan["today"]["lost"], kan["today"]["new"], kan["today"]["minutes"]) == (4, 1, 0, 4.0)
    assert med["week"]["held_pct"] == 67 and kan["week"]["held_pct"] == 75


def test_the_past_does_not_move(state):
    """Nothing about decks or cards is read later: a recorded day reads the same forever."""
    for i in range(5):
        ans(state, 100, i, "studies")
    before = state.track_stats("studies", 100, 30)["series"]
    after = state.track_stats("studies", 103, 30)["series"]
    assert [p["answers"] for p in before if p["ago"] == 0] == [p["answers"] for p in after if p["ago"] == 3] == [5]


def test_undo_takes_the_answer_back_out_of_its_deck(state):
    ans(state, 100, 1, "studies", "again", "new")
    state.undo_last_answer()
    t = state.track_stats("studies", 100, 7)["today"]
    assert (t["answers"], t["lost"], t["new"], t["minutes"]) == (0, 0, 0, 0)


def test_days_from_before_the_split(state):
    """Old days only had totals: one deck that day is exact; both decks split the minutes and don't guess lost."""
    state.data["days"]["90"] = {"answered": 10, "studies_answered": 10, "again": 3, "time_ms": 600_000}
    state.data["days"]["91"] = {"answered": 20, "studies_answered": 5, "again": 4, "time_ms": 1_200_000}
    s = state.track_stats("studies", 91, 7)["series"]
    old, mixed = s[-2], s[-1]
    assert (old["answers"], old["lost"], old["minutes"], old["estimated"]) == (10, 3, 10.0, False)
    assert (mixed["answers"], mixed["lost"], mixed["minutes"], mixed["estimated"]) == (5, None, 5.0, True)
    assert state.track_stats("language", 91, 7)["today"]["answers"] == 15


def test_a_day_already_started_before_the_update_still_adds_up(state):
    state.data["days"]["100"] = {"answered": 4, "studies_answered": 4, "again": 1, "time_ms": 240_000}
    ans(state, 100, 77, "studies", "again", ms=60_000)
    t = state.track_stats("studies", 100, 7)["today"]
    assert (t["answers"], t["lost"], t["minutes"]) == (5, 2, 5.0)


def test_streak_best_average_and_total(state):
    for day, n in ((95, 3), (97, 5), (98, 2), (99, 4)):
        for i in range(n):
            ans(state, day, day * 100 + i, "studies")
    st = state.track_stats("studies", 100, 30)   # nothing yet today: the streak still counts up to yesterday
    assert st["streak"] == 3 and st["best"] == {"answers": 5, "ago": 3} and st["average"] == 4 and st["total"] == 14
    assert st["week"]["days"] == 4
