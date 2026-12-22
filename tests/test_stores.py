"""Dagmar's stall (D86): what it sells, what the things do in a sitting, and what they must never touch."""
import copy
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "addon"))
sys.path.insert(0, os.path.join(ROOT, "tests"))

from test_engine import DECK, add_studies_notes, world  # noqa: E402,F401  (the shared collection fixture)

from hoederer import chest, effects, stores  # noqa: E402
from hoederer.state import GameState  # noqa: E402

SCRIPT = stores.load_road(os.path.join(ROOT, "addon", "story", "road.sealed"))


@pytest.fixture()
def state(tmp_path):
    st = GameState(str(tmp_path / "user_files"), str(tmp_path / "profile"))
    st.data["created"] = 1_760_000_000
    st.data["supplies"] = 1000
    return st


def ans(st, day, cid, rating="good", track="studies", now=None, ms=5000, **kw):
    return st.record_answer(day, rating=rating, reading_right=False, typo=False, override=False, time_ms=ms, momentum=0,
                            track=track, cid=cid, now=now if now is not None else day * 86400 + cid, **kw)


def give(st, *things):
    for t in things:
        if t in stores.PROVISION:
            st.data["stores"]["satchel"][t] = st.data["stores"]["satchel"].get(t, 0) + 1
        else:
            st.data["kit"][t] = 1


def goods(st, day):
    return {o["id"]: o for o in stores.stall(st, day)["offers"]}


# the stall ---------------------------------------------------------------------------


def test_the_stall_is_the_same_all_day_and_new_tomorrow(state):
    first = copy.deepcopy(stores.stall(state, 5))
    assert stores.stall(GameState(state.folder, state.mirror), 5) == first
    days = [tuple(goods(state, d)) for d in range(6, 40)]
    assert len(set(days)) > 20
    for d in range(6, 60):
        offers = stores.stall(state, d)["offers"]
        lasting = [o for o in offers if o["id"] in stores.LASTING]
        assert len(offers) == 5 and len(lasting) == 2 and len({o["id"] for o in offers}) == 5
        assert any(o["id"] in stores.TOOL for o in lasting), "something useful every day while there is any"
        assert sum(o["price"] < o["full"] for o in offers) == 1


def test_buying_takes_supplies_and_nothing_else(state):
    meters, item = state.meters(5), next(i for i in goods(state, 5) if i in stores.LASTING)
    price = goods(state, 5)[item]["price"]
    stores.buy(state, item, 5)
    assert state.data["supplies"] == 1000 - price and state.data["kit"] == {item: 5}
    with pytest.raises(ValueError):
        stores.buy(state, item, 5)
    with pytest.raises(ValueError):
        stores.buy(state, "a horse", 5)
    state.data["supplies"] = 1
    left = next(o for o in stores.stall(state, 5)["offers"] if not o["sold"])
    with pytest.raises(ValueError):
        stores.buy(state, left["id"], 5)
    assert state.data["supplies"] == 1 and state.meters(5) == meters


def test_everything_can_be_had_in_the_end_and_old_chests_keep_what_they_have(state):
    state.data["kit"] = {"ribbon": 1, "lamp": 2}  # bought before v0.18
    for day in range(5, 60):
        state.data["supplies"] = 1000
        for o in list(stores.stall(state, day)["offers"]):
            if o["id"] in stores.LASTING and not o["sold"]:
                stores.buy(state, o["id"], day)
    assert set(state.data["kit"]) == set(stores.LASTING)
    assert state.data["kit"]["ribbon"] == 1
    offers = stores.stall(state, 80)["offers"]
    assert len(offers) == 5 and all(o["id"] in stores.PROVISION for o in offers)


def test_one_thing_is_kept_back(state):
    wanted = next(i for i in goods(state, 5) if i in stores.LASTING)
    stores.set_aside(state, wanted, 5)
    for day in range(6, 12):
        offers = stores.stall(state, day)["offers"]
        assert [o["id"] for o in offers].count(wanted) == 1 and len(offers) == 6
    provision = next(i for i in goods(state, 11) if i in stores.PROVISION)
    with pytest.raises(ValueError):
        stores.set_aside(state, provision, 11)
    stores.buy(state, wanted, 11)
    assert state.data["stores"]["aside"] is None and wanted not in goods(state, 12)


def test_one_reshuffle_a_day_and_the_sold_stay_sold(state):
    item = next(iter(goods(state, 5)))
    stores.buy(state, item, 5)
    before, have = [o["id"] for o in stores.stall(state, 5)["offers"]], state.data["supplies"]
    stores.shuffle(state, 5)
    after = stores.stall(state, 5)["offers"]
    assert state.data["supplies"] == have - stores.SHUFFLE_PRICE and [o["id"] for o in after] != before
    assert [o["sold"] for o in after if o["id"] == item] == [True] and len(after) == 5
    with pytest.raises(ValueError):
        stores.shuffle(state, 5)


def test_the_satchel_has_few_places(state):
    give(state, "tea", "tea", "candle", "order")
    prov = next(i for i in goods(state, 5) if i in stores.PROVISION)
    with pytest.raises(ValueError):
        stores.buy(state, prov, 5)
    give(state, "satchel")
    stores.buy(state, prov, 5)
    assert stores.carried(state) == 5


# what the things do ------------------------------------------------------------------


def crate(st, day, start=1, n=10, track="studies", kind="new", **kw):
    return [ans(st, day, start + i, track=track, kind=kind, **kw) for i in range(n)][-1]


def test_a_place_on_the_sledge_pays_by_the_crate_and_undo_takes_it_back(state):
    give(state, "sledge")
    stores.use(state, "sledge", 5)
    last = crate(state, 5)
    assert last["supplies"] == 12 and last["extras"] == [{"k": "sledge", "n": 2}]
    have = state.data["supplies"]
    state.undo_last_answer()
    assert state.data["supplies"] == have - 12 and not state.day(5)["st"].get("sledge_units")
    assert ans(state, 5, 10, kind="new")["supplies"] == 12
    assert crate(state, 6)["supplies"] == 10, "only for the day"
    total = sum(sum(e["n"] for e in ans(state, 7, c)["extras"]) for c in range(1, 200))
    assert total == 0


def test_the_sledge_stops_at_ten(state):
    give(state, "sledge")
    stores.use(state, "sledge", 5)
    assert sum(sum(e["n"] for e in ans(state, 5, c)["extras"]) for c in range(1, 151)) == effects.SLEDGE_MAX * effects.SLEDGE_PAY


def test_a_candle_burns_by_answered_time_and_keeps_what_is_left(state):
    give(state, "candle")
    stores.use(state, "candle", 5)
    for c in range(1, 13):
        ans(state, 5, c, ms=60_000)
    assert effects.pack(state.data, 5)["candle"]["left"] == 13
    got = [e for c in range(1, 14) for e in ans(state, 9, 100 + c, ms=60_000)["extras"]]
    assert got == [{"k": "candle", "n": effects.CANDLE_PAY}] and state.data["stores"]["candle_ms"] is None
    state.undo_last_answer()
    assert state.data["stores"]["candle_ms"] == 60_000


def test_a_grade_never_changes_what_the_things_pay(tmp_path):
    out = []
    for rating in ("good", "again"):
        st = GameState(str(tmp_path / rating))
        st.data["created"] = 7
        give(st, "sledge", "candle", "tea", "whetstone", "pot", "baskets")
        ans(st, 2, 1)
        for p in ("sledge", "candle", "tea"):
            stores.use(st, p, 5)
        for c in range(1, 31):
            ans(st, 5, c, rating=rating, leech=c % 5 == 0, ms=60_000)
            ans(st, 5, 1000 + c, rating=rating, track="language", ms=60_000)
        out.append(st.data["supplies"])
        assert {e["k"] for d in st._undo_stack for e in d["extras"]} == {"sledge", "candle", "tea", "whetstone", "pot", "baskets"}
    assert out[0] == out[1]


def test_the_pot_is_for_the_day_after_a_missed_one(state):
    give(state, "pot")
    assert crate(state, 5)["supplies"] == 10
    assert crate(state, 6)["supplies"] == 10
    assert crate(state, 8)["extras"] == [{"k": "pot", "n": 10}]
    assert crate(state, 8, start=50)["extras"] == []


def test_the_shield_leaves_the_satchel_only_when_it_took_something(state):
    give(state, "shield")
    ans(state, 5, 1, track="language")
    assert state.data["stores"]["satchel"] == {"shield": 1}
    d = ans(state, 5, 2, rating="again", track="language", shield=True)
    assert state.data["stores"]["satchel"] == {} and d["again"] == 1
    state.undo_last_answer()
    assert state.data["stores"]["satchel"] == {"shield": 1}
    with pytest.raises(ValueError):
        stores.use(state, "shield", 5)


@pytest.mark.parametrize("kind", list(effects.ORDERS))
def test_every_sealed_order_can_be_finished(state, kind):
    for c in range(1, 8):  # work done before the seal was broken doesn't count towards a sum
        ans(state, 5, 900 + c, kind="new", leech=True, ms=100_000)
    state.data["stores"]["order"] = effects.new_order(state.data, kind, 5)
    have, day, paid = state.data["supplies"], 5, []
    for day in range(5, 9):
        for block, track in ((0, "studies"), (3, "language")):
            for c in range(1, 26):
                d = ans(state, day, block * 1000 + c, track=track, kind="new" if c % 2 else "review", leech=c % 6 == 0, ms=50_000,
                        now=day * 86400 + block * 3600 + c * 60)
                paid += [e["n"] for e in d["extras"]]
    assert paid == [effects.ORDERS[kind]["pay"]] and state.data["stores"]["order"] is None
    assert state.data["supplies"] > have and state.data["stores"]["orders_done"] == 1


def test_an_order_is_drawn_once_and_waits_as_long_as_it_takes(state):
    give(state, "order", "order")
    stores.use(state, "order", 5)
    first = state.data["stores"]["order"]
    with pytest.raises(ValueError):
        stores.use(state, "order", 5)
    assert GameState(state.folder, state.mirror).data["stores"]["order"] == first
    assert effects.pack(state.data, 300)["order"]["pay"] == effects.ORDERS[first["kind"]]["pay"]


def test_a_letter_comes_the_next_day(state):
    give(state, "letter")
    with pytest.raises(ValueError):
        stores.use(state, "letter", 5, "   ")
    stores.use(state, "letter", 5, "Start with the long ones.\n")
    assert stores.payload(state, 5, SCRIPT, True)["letter"] is None
    assert stores.payload(state, 9, SCRIPT, True)["letter"] == "Start with the long ones."
    stores.letter_read(state)
    assert stores.payload(state, 9, SCRIPT, True)["letter"] is None


def test_pins_stay_and_can_be_put_away(state):
    with pytest.raises(ValueError):
        stores.pin(state, 12, "a hook")
    give(state, "pins")
    stores.pin(state, 12, "a hook")
    state.save()
    assert stores.pin_of(GameState(state.folder, state.mirror), 12) == "a hook"
    stores.toggle(state, "pins")
    assert stores.pin_of(state, 12) == ""
    stores.toggle(state, "pins")
    assert stores.pin_of(state, 12) == "a hook"
    stores.pin(state, 12, "")
    assert state.data["stores"]["pins"] == {}


# the pair ----------------------------------------------------------------------------


def test_the_road_is_shut_until_there_is_a_road_and_a_days_start(state):
    assert stores.payload(state, 5, SCRIPT, False)["road"]["shut"]
    assert "10 more cards" in stores.payload(state, 5, SCRIPT, True)["road"]["shut"]
    crate(state, 5)
    assert stores.payload(state, 5, SCRIPT, True)["road"]["shut"] == ""
    assert stores.payload(state, 5, {}, True)["road"]["shut"]


def test_the_pair_always_comes_back_and_good_packing_always_finds_something(state):
    seen, texts = set(), set()
    for trip in range(12):
        day = 10 + trip * 5
        crate(state, day)
        road = stores.ROADS[trip % 3]
        sign = stores.sign_of(state, day)["need"]
        stores.send(state, road["id"], [road["need"], sign], day, SCRIPT, True)
        with pytest.raises(ValueError):
            stores.send(state, road["id"], [], day, SCRIPT, True)
        assert stores.payload(state, day, SCRIPT, True)["road"]["news"] is None
        news = stores.payload(state, day + 4, SCRIPT, True)["road"]["news"]  # missed days change nothing
        assert news["tier"] == "good" and news["goods"] and news["find"] and news["text"]
        seen.add(news["find"]["id"])
        texts.add(news["text"])
        assert stores.payload(state, day + 4, SCRIPT, True)["road"]["news"] == news, "told until it is read"
        stores.news_read(state)
        state.data["stores"]["satchel"] = {}
    assert len(seen) == 12 == len(SCRIPT["finds"]) and len(texts) >= 6


def test_a_badly_packed_trip_still_brings_something(state):
    day = next(d for d in range(10, 60) if stores.sign_of(state, d)["need"] == "canvas")
    crate(state, day)
    stores.send(state, "woods", ["snowshoes"], day, SCRIPT, True)
    news = stores.payload(state, day + 1, SCRIPT, True)["road"]["news"]
    assert news["tier"] == "poor" and news["goods"] and not news["find"]
    assert set(news["wanted"]) == {"A lantern", "Tarred canvas"}
    stores.news_read(state)
    give(state, "boots")
    crate(state, day + 1)
    stores.send(state, "woods", [], day + 1, SCRIPT, True)
    assert stores.payload(state, day + 2, SCRIPT, True)["road"]["news"]["tier"] == "fair"


def test_every_road_and_ending_has_its_report():
    for r in stores.ROADS:
        for tier in ("good", "fair", "poor"):
            assert len([1 for x in SCRIPT["reports"] if x["road"] == r["id"] and x["tier"] == tier]) >= 3
        assert r["need"] in {t["id"] for t in stores.THINGS}
    assert set(stores.SIGNS) == {t["id"] for t in stores.THINGS}
    assert len({f["id"] for f in SCRIPT["finds"]}) == len(SCRIPT["finds"])


def test_the_payload_is_plain_data(state):
    give(state, "tea", "pins", "almanac", "slips")
    json.dumps(stores.payload(state, 5, SCRIPT, True))
    assert not set(stores.COMFORT) & set(stores.TOOL) and len(stores.LASTING) == 17
    assert chest.payload(state, [])["items"]


# the reading aids, on a real collection --------------------------------------------------


def test_the_index_and_the_almanac_only_look(world):  # noqa: F811
    col, state, engine, _ = world
    ids = col.find_cards(f'"deck:{DECK}"')
    words = engine._word_index()
    assert len(words) > 50
    a = next(w for w in words if len(w["word"]) >= 2 and w["readings"])
    cid = col.db.scalar("select id from cards where nid = ?", a["nid"])
    other = next(w for w in words if w["word"] != a["word"] and w["readings"])
    before = col.db.all("select * from cards order by id"), col.db.scalar("select count() from revlog")
    kin = engine.kin(cid, other["readings"][0])
    assert other["word"] in [m["word"] for m in kin["mixed"]] or len(kin["mixed"]) == 2
    assert engine.kin(cid, "")["mixed"] == []
    for w in engine.kin(cid, "")["family"]:
        assert set(w["word"]) & set(a["word"])
    days = engine.coming_back(7)
    assert [d["in"] for d in days] == [1, 2, 3, 4, 5, 6, 7]
    col.db.execute(f"update cards set type = 2, queue = 2, ivl = 9, due = {engine.today() + 3} where id = {ids[0]}")
    assert engine.coming_back(7)[2]["kanji"] == days[2]["kanji"] + 1
    after = col.db.all("select * from cards where id != ? order by id", ids[0])
    assert after == [r for r in before[0] if r[0] != ids[0]] and col.db.scalar("select count() from revlog") == before[1]
