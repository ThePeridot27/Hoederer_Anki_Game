"""Hoederer's camp lines (D62): enough of them, gated so none mentions someone too early or after they're gone."""

from __future__ import annotations

import itertools
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "addon"))

from anki.collection import Collection  # noqa: E402,F401  (first, avoids a circular import)

from hoederer import chest  # noqa: E402
from hoederer.lines import Lines, part_of_day  # noqa: E402
from hoederer.seal import read_sealed  # noqa: E402
from hoederer.state import GameState  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
LINES = os.path.join(ROOT, "addon", "content", "camp_lines.sealed")
POOL = json.loads(read_sealed(LINES))["camp"]
ACT1 = ["prologue", "a1_night", "a1_ledger", "a1_sentry", "a1_test", "a1_envoy", "a1_lost_hour", "a1_plan", "a1_breakout"]
# who may be named in a Siege line only after their scene (march lines come after the whole Siege)
MET_IN = {"Marthe": "a1_night", "Pim": "a1_night", "Hugo": "a1_night", "Benno": "a1_night", "Rolf": "a1_night",
          "Wenzel": "a1_night", "Mirka": "a1_night", "Dagmar": "a1_ledger", "Erich": "a1_test", "Mercer": "a1_envoy"}
# who leaves the story, and when, is sealed: this file is readable, so it must never say
_GATES = json.loads(read_sealed(os.path.join(ROOT, "story", "sealed", "cast_gates.json.sealed")))
GONE = {name: ("before", scene) for name, scene in _GATES["gone"].items()}
GONE_LEG = {name: int(leg) for name, leg in _GATES["gone_leg"].items()}


def ctx(**kw):
    base = {"phase": "siege", "when": "fresh", "time": "day", "stage": 1, "seen": {"prologue"}, "legs": {0}}
    base.update(kw)
    return base


def test_there_are_many_lines_and_every_moment_has_choices():
    assert len(POOL) >= 130
    for time in ("dawn", "day", "evening", "night"):
        assert sum(Lines.fits(e, ctx(time=time)) for e in POOL) >= 3, time
        march = ctx(phase="march", time=time, stage=2, seen=set(ACT1))
        assert sum(Lines.fits(e, march) for e in POOL) >= 5, time
    for when in ("done", "back", "back_long", "unstarted"):
        assert sum(Lines.fits(e, ctx(when=when)) for e in POOL) >= 3, when


def test_nobody_is_named_before_they_are_met_or_after_they_are_gone():
    order = {sid: i for i, sid in enumerate(ACT1)}
    for e in POOL:
        text = e.get("t", "") + e.get("jp", "")
        for name, scene in MET_IN.items():
            if not re.search(r"\b" + name + r"\b", text) or e.get("phase") == "march":
                continue
            assert e.get("after") and order[e["after"]] >= order[scene], name  # names only: a failure must not print the line
        for name, (_, scene) in GONE.items():
            if re.search(r"\b" + name + r"\b", text) and not text.startswith("The space by the door"):
                assert e.get("before") and order[e["before"]] <= order[scene], name
        for name, leg in GONE_LEG.items():
            if re.search(r"\b" + name + r"\b", text) and e.get("phase") != "siege":
                assert e.get("before_leg") is not None and int(e["before_leg"]) <= leg, name


def test_lines_are_short_and_the_tongue_has_translations():
    for e in POOL:
        assert ("t" in e) != ("jp" in e), e
        if "jp" in e:
            assert e.get("tr") and "《" in e["jp"] or not re.search(r"[一-鿿]", e["jp"]), e
        else:
            assert len(e["t"]) <= 200, e["t"]
        for key in ("after", "before"):
            if key in e:
                assert e[key] in ACT1 or e[key].startswith("ch"), e[key]


def test_pick_varies_and_avoids_repeats(tmp_path):
    state = GameState(str(tmp_path))
    lines = Lines(os.path.join(ROOT, "addon", "content", "lines_m1.json"), state,
                  LINES)
    picks = [lines.camp(ctx(seen=set(ACT1[:5]), time="day"))["text"] for _ in range(12)]
    assert len(set(picks)) >= 10
    for when in ("back", "back_long", "done"):
        assert lines.camp(ctx(when=when))["text"]
    jp = lines.camp(ctx(phase="march", seen=set(ACT1), stage=2, time="night", when="fresh"))
    assert jp["kind"] in ("speech", "narr", "jp")


def test_parts_of_day():
    assert [part_of_day(h) for h in (2, 5, 12, 18, 23)] == ["night", "dawn", "day", "evening", "night"]


def test_lines_about_the_chest_wait_for_the_thing_itself():
    known = {i["id"] for i in chest.ITEMS}
    about = [e for e in POOL if e.get("kit")]
    assert {e["kit"] for e in about} == known  # one for each thing
    everything = set(ACT1)
    for e in about:
        assert not Lines.fits(e, ctx(seen=everything))
        assert Lines.fits(e, ctx(seen=everything, kit={e["kit"]}))


def test_no_readable_file_says_who_leaves_the_story():
    """The names and when they go live only in sealed files."""
    for folder in ("tests", "tools", "addon/hoederer", "addon/content"):
        for name in os.listdir(os.path.join(ROOT, folder)):
            if name.endswith((".py", ".json")):
                source = open(os.path.join(ROOT, folder, name), encoding="utf-8").read()
                for who, leg in GONE_LEG.items():
                    assert not re.search(r"[\"']" + who + r"[\"']\s*:\s*" + str(leg) + r"\b", source), name
