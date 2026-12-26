"""The camp (D101): where it stands follows the story by itself, and it answers to the day's study, never to a grade."""
import json
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "addon"), os.path.join(ROOT, "tools", "story")]
from anki.collection import Collection  # noqa: E402,F401  (import order)
import backdrops  # noqa: E402
from hoederer import camp, stores  # noqa: E402
from hoederer.state import GameState  # noqa: E402

SCENES = [{"id": "a"}, {"id": "b", "camp": "march"}, {"id": "c"}, {"id": "d", "camp": "elsewhere"}, {"id": "e"}]


def art():
    with open(os.path.join(ROOT, "addon", "web", "js", "camp_art.js"), encoding="utf-8") as f:
        t = f.read()
    return json.loads(t[t.index("{"):t.rindex(";")])


def test_the_ground_follows_the_story():
    assert camp.ground(SCENES, {}) == camp.FIRST
    assert camp.ground(SCENES, {"a": 1}) == camp.FIRST
    assert camp.ground(SCENES, {"a": 1, "b": 1}) == "march"
    assert camp.ground(SCENES, {"a": 1, "b": 1, "c": 1, "d": 1, "e": 1}) == "elsewhere"
    # an episode plays where the camp stood when it began, on a replay too
    assert camp.grounds(SCENES) == {"a": camp.FIRST, "b": camp.FIRST, "c": "march", "d": "march", "e": "elsewhere"}


def test_the_fire_grows_with_the_work_and_never_with_the_grade():
    assert camp.studied({}, False) == 0
    few, many = camp.studied({"lang_cards": 5}, False), camp.studied({"lang_cards": 40, "studies_cards": 40}, False)
    assert 0 < few < many < 1 and camp.studied({"lang_cards": 5}, True) == 1
    assert camp.studied({"studies_cards": 5}, False) == few  # either deck
    assert camp.studied({"lang_cards": 5, "answered": 5, "lost": 5}, False) == few


def test_days_away_snow_it_in_and_one_card_brings_it_back(tmp_path):
    assert [camp.away(100, d) for d in (None, 100, 99, 98, 97, 96, 95, 94, 60)] == [0, 0, 0, 0, .25, .5, .75, 1, 1]
    st = GameState(str(tmp_path))
    st.data["last_day_played"] = 90
    before = json.dumps(st.data, sort_keys=True)
    assert camp.payload(st, 100, SCENES, False)["away"] == 1
    assert json.dumps({k: v for k, v in st.data.items() if k != "days"}, sort_keys=True) == json.dumps({k: v for k, v in json.loads(before).items() if k != "days"}, sort_keys=True)  # nothing is lost
    st.record_answer(100, rating="again", reading_right=False, typo=False, override=False, time_ms=9000, momentum=0, track="language", cid=1, kind="review")
    p = camp.payload(st, 100, SCENES, False)
    assert p["away"] == 0 and p["study"] > 0


def test_one_weather_for_the_road_and_the_camp(tmp_path):
    st = GameState(str(tmp_path))
    for day in range(500, 540):
        assert camp.payload(st, day, SCENES, False)["sign"] == stores.sign_of(st, day)["need"]
    with open(os.path.join(ROOT, "addon", "web", "js", "sky.js"), encoding="utf-8") as f:
        sky = f.read()
    for sign in stores.SIGNS:
        assert re.search(r"\b%s: \{ name:" % sign, sky), sign


def test_every_place_is_whole():
    a = art()
    assert a["grounds"].get(camp.FIRST) and a["fallback"] in a["grounds"]
    web = os.path.join(ROOT, "addon", "web", "img", "camp")
    for key, e in a["places"].items():
        d = os.path.join(web, *key.split("."))
        for tag, s in e.get("sets", {}).items():
            for n in e["lights"] + ["c", "z", "a", "m", "f", "g"]:
                assert os.path.exists(os.path.join(d, f"{tag}_{n}.webp")), (key, tag, n)
            assert set(s["hi"]) == set(e["lights"])
        for n in e.get("patches", {}):
            assert os.path.exists(os.path.join(d, f"p_{n}_l.webp")) and os.path.exists(os.path.join(d, f"p_{n}_c.webp")), (key, n)
        assert e["name"] and e["sounds"]["fire"]
        assert e.get("spots") or not any(key in g["row"] for g in a["grounds"].values()), key  # where one can go, there is something to do
        assert bool(e.get("wall")) == bool(e.get("indoors"))
    for g, v in a["grounds"].items():  # home is there, or nothing of it is yet
        have = [k for k in v["row"] if k in a["places"]]
        assert not have or v["home"] in have, g


def test_the_linter_refuses_a_scene_with_nowhere_to_play():
    check = lambda text: backdrops.check([("x.ink", text)], {"toll.yard", "toll.hall"})[0]  # noqa: E731
    assert not check("=== a ===\n# bg: mess # hour: evening # sky: snow\nText.\n# bg: black\nText # hour: 6:40\n")
    assert any("hour" in e for e in check("=== a ===\n# bg: mess\n"))
    assert any("no such hour" in e for e in check("=== a ===\n# bg: mess # hour: teatime # sky: snow\n"))
    assert any("no such weather" in e for e in check("=== a ===\n# bg: mess # hour: dawn # sky: hail\n"))
    assert any("no backdrop" in e for e in check("=== a ===\n# bg: moon # hour: dawn # sky: snow\n"))
    assert any("no such ground" in e for e in check("=== a ===\n# camp: moon\n"))
    # a new episode starts with no hour of its own, and on the ground the last one moved to
    assert any("hour" in e for e in check("=== a ===\n# bg: mess # hour: dawn # sky: snow\n=== b ===\n# bg: mess\n"))
    assert any("no backdrop 'mess'" in e for e in check("=== a ===\n# camp: march\n# bg: mess # hour: dawn # sky: snow\n=== b ===\n# bg: mess # hour: dawn # sky: snow\n"))


def test_the_linter_says_what_would_otherwise_go_wrong_in_silence(monkeypatch):
    """Whoever writes the next chapter doesn't know how the page reads it."""
    every = {k for g in backdrops.places.GROUNDS.values() for k in g["row"]}
    check = lambda text, pics=every: backdrops.check([("x.ink", text)], pics)  # noqa: E731
    head = "# hour: dawn # sky: snow\n"
    # a tag nobody reads
    assert any("unknown tag '# hours'" in e for e in check("=== a ===\n# bg: mess # hours: dawn # sky: snow\n")[0])
    assert any("unknown tag '# Sky'" in e for e in check("=== a ===\n# bg: mess # hour: dawn # Sky: snow\n")[0])
    # the camp moves with an episode, not in the middle of one
    assert not check("=== a ===\n# title: A\n\n# camp: march\nText.\n")[0]
    assert any("belongs to the headings" in e for e in check("=== a ===\n# title: A\nText.\n# camp: march\n")[0])
    # the camp itself, on a ground that has its own pictures, is never another ground's camp
    assert not check("=== a ===\n# camp: march\n=== b ===\n# bg: camp " + head)[0]
    assert any("another camp" in e for e in check("=== a ===\n# bg: camp " + head)[0])
    assert not check("=== a ===\n# bg: snow " + head)[0]  # out in the woods one may be from anywhere
    # a ground without pictures works, and says what it looks like until then
    monkeypatch.setitem(backdrops.places.GROUNDS, "bridge", {"home": "bridge.camp", "row": ["bridge.camp"]})
    errors, notes = check("=== a ===\n# camp: bridge\n=== b ===\n# bg: camp " + head)
    assert not errors and any("'bridge' has no pictures yet" in n for n in notes)


def test_the_page_was_packed_after_the_last_change():
    assert backdrops.stale() == []


def test_a_new_place_changes_only_data(monkeypatch):
    monkeypatch.setitem(backdrops.places.STAGES["*"], "bridge", {"place": "way.bridge", "flat": "snow"})
    assert backdrops.stale()  # forgotten: pack.py data


@pytest.mark.parametrize("name", ["fire", "table"])
def test_where_the_camp_opens(tmp_path, name):
    st = GameState(str(tmp_path))
    st.set_setting("camp_home", name)
    assert st.settings["camp_home"] == name
    with pytest.raises(ValueError):
        st.set_setting("camp_home", "moon")


def test_each_thing_opens_in_one_place_only():
    """D105: on any ground every thing has one spot, everything has one, and every place has its drawing for the war table."""
    a = art()
    for name, g in a["grounds"].items():
        does = [s["do"] for k in g["row"] for s in a["places"].get(k, {}).get("spots", [])]
        assert sorted(does) == sorted(set(does)), name
        assert set(does) == {"study", "table", "stores", "mind", "map", "journal", "ledgers", "studies", "plan"}, name
        keys = [s["key"] for k in g["row"] for s in a["places"].get(k, {}).get("spots", []) if s.get("key")]
        assert len(keys) == len(set(keys)) and len(g["row"]) <= 7  # 3 to 9 go there from the table
        for k in g["row"]:
            assert os.path.exists(os.path.join(ROOT, "addon", "web", "img", "camp", *k.split("."), "sketch.webp")), k


def test_the_pictures_of_the_war_table_are_all_there():
    web = os.path.join(ROOT, "addon", "web")
    with open(os.path.join(web, "js", "wartable_art.js"), encoding="utf-8") as f:
        t = f.read()
    where = json.loads(t[t.index("{"):t.rindex(";")])
    with open(os.path.join(web, "js", "table.js"), encoding="utf-8") as f:
        used = set(re.findall(r'"(wr?_[a-z]+)"', f.read()))
    assert used == set(where)
    for n in where:
        for hour in ("day", "night"):
            assert os.path.exists(os.path.join(web, "img", "table", f"{n}_{hour}.webp")), n


def test_the_volume_of_the_surroundings_and_the_sparing_camp_are_kept(tmp_path):
    st = GameState(str(tmp_path))
    assert st.data["settings"]["amb_volume"] <= .5 and st.data["settings"]["camp_power"] == "full"
    st.set_setting("amb_volume", .15)
    st.set_setting("camp_power", "low")
    assert st.data["settings"]["amb_volume"] == .15 and st.data["settings"]["camp_power"] == "low"
    for key, bad in (("camp_power", "most"), ("amb_volume", "loud"), ("amb_volume", 7)):
        try:
            st.set_setting(key, bad)
        except (ValueError, TypeError):
            pass
        assert st.data["settings"]["camp_power"] == "low" and 0 <= st.data["settings"]["amb_volume"] <= 1
