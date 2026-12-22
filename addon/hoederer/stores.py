"""Dagmar's stall (D86): what she lays out each day, what the player carries, and the pair on the road.

Built like the shop of a roguelike, for somebody who studies: a few goods a day out of many, one of them marked down, one
paid reshuffle, one thing kept back on request. Three kinds of goods:

- comforts (chest.py, D76): seen or heard at the shelf.
- tools: lasting things that change how a sitting works.
- provisions: carried in a satchel with few places, and used once.

None of it buys Trust, Respect, Bond, story, speed or a better grade; nothing here reads or writes Anki's schedule; what
is bought or found stays until the player uses it. The stall is drawn from the day's number, so closing the game doesn't
change it, and the pair's luck is only in what they find: a well packed trip always goes well.
"""

from __future__ import annotations

import json
import os
import random
from typing import Any

from . import chest, effects
from .seal import SealError, read_sealed
from .state import GameState

PLACES = 4  # provisions the satchel holds
PLACES_BIG = 6
LASTING_OUT, PROVISIONS_OUT = 2, 3  # what lies on the stall each day
MARKED_DOWN = 0.7
SHUFFLE_PRICE = 5
PIN_LENGTH, LETTER_LENGTH = 300, 200
LEAVE_AFTER = 10  # cards answered today before the pair sets out

TOOLS: list[dict[str, Any]] = [
    {"id": "board", "name": "A copying board", "price": 90,
     "effect": "After a sitting, the cards you lost are written up on it. Go through them once more, question first. Nothing is graded.",
     "line": "Ninety. What you got wrong, in one place. Most people pay me to lose that."},
    {"id": "pins", "name": "A box of pins", "price": 100,
     "effect": "Pin a note of your own to any card. It's there beside the answer every time the card comes back.",
     "line": "A hundred. A hundred pins, less four. The four were sat on."},
    {"id": "index", "name": "An interpreter's index", "price": 150,
     "effect": "When you lose a word, it finds the word of yours you mixed it up with, and others you know that share a kanji.",
     "line": "A hundred and fifty. Two drawers, one language in each. Drop it and you have three."},
    {"id": "slips", "name": "A tin of question slips", "price": 100,
     "effect": "Once in every crate on the shelf, a slip asks one more thing of a card: say why it's true, give a case, tell it from its neighbour.",
     "line": "A hundred. Ilse wrote them. The tin is four of that. The rest is for having to answer her."},
    {"id": "almanac", "name": "An almanac", "price": 80,
     "effect": "Shows how many cards come back on each of the next seven days, for both decks.",
     "line": "Eighty. It's wrong about the weather and right about the work."},
    {"id": "pot", "name": "A pot kept warm", "price": 50,
     "effect": "After a day or more away, your first crate or bundle pays double.",
     "line": "Fifty. You'll miss a day. Everybody misses a day. This is for the one after."},
    {"id": "baskets", "name": "Two baskets on a yoke", "price": 90,
     "effect": "A day with ten cards from each deck pays 8 more.",
     "line": "Ninety the pair. Load one side only and you walk in circles. I've watched it done."},
    {"id": "whetstone", "name": "A whetstone", "price": 90,
     "effect": "Every frayed card you meet pays 1 more, held or lost. Once a day each, up to ten.",
     "line": "Ninety. It doesn't care if the blade is any good. It cares if you turn up."},
    {"id": "satchel", "name": "A bigger satchel", "price": 80,
     "effect": "Carries six provisions instead of four.",
     "line": "Eighty. Six pockets. Five and a half. I've counted the one with the hole."},
    {"id": "boots", "name": "Good boots, two pairs", "price": 80,
     "effect": "For the pair you send out. A badly packed trip goes as well as a fair one.",
     "line": "Eighty, both pairs. Feet are eleven parts of a road out of twelve."},
]

PROVISIONS: list[dict[str, Any]] = [
    {"id": "tea", "name": "A twist of tea", "price": 8, "use": "Rest by the fire",
     "effect": "Five minutes by the fire in the middle of a sitting. Your place and your streak wait, and the next crate or bundle pays %d more." % effects.REST_PAY,
     "line": "Eight. It's mostly tea."},
    {"id": "candle", "name": "A marked candle", "price": 10, "use": "Light it",
     "effect": "Burns down over 25 minutes of cards and pays %d when it goes out. Stop early, and the rest keeps for another day." % effects.CANDLE_PAY,
     "line": "Ten. One ring is five minutes. Blow it out and I still want the stub."},
    {"id": "sledge", "name": "A place on the sledge", "price": 12, "use": "Take it for today",
     "effect": "For one day, each crate and bundle brings %d more, up to %d of them. It pays for itself at sixty cards. Below that, it doesn't." % (effects.SLEDGE_PAY, effects.SLEDGE_MAX),
     "line": "Twelve for the day. Fill it or don't. I'm paid either way."},
    {"id": "shield", "name": "A round shield", "price": 10, "use": "",
     "effect": "For the kanji. The next reading you lose doesn't break a streak of five or more. The card is still lost. It's carried until it's needed.",
     "line": "Ten. It stops one. If you need it to stop two, buy two."},
    {"id": "order", "name": "A sealed order", "price": 8, "use": "Break the seal",
     "effect": "One task inside, unknown until you open it, and no time limit. It pays 18 to 26 when it's done, whatever your grades.",
     "line": "Eight. I know what's in it. That's why it's only eight."},
    {"id": "letter", "name": "A sheet and a pencil", "price": 5, "use": "Write it",
     "effect": "Write one line to yourself. It's handed to you the next day you come back: where to begin, what to be wary of.",
     "line": "Five. The pencil comes back. I'll know if it's shorter."},
]

COMFORT = {i["id"]: i for i in chest.ITEMS}
TOOL = {i["id"]: i for i in TOOLS}
PROVISION = {i["id"]: i for i in PROVISIONS}
LASTING = {**COMFORT, **TOOL}

# one more thing to do with a card on the shelf: elaboration and self-explanation, never graded
SLIPS = [
    "Why is this true? Say it in one breath before you go on.",
    "Explain it to someone who has never heard the word.",
    "Give a case: one person, one moment, where you'd see it.",
    "What would you mistake it for, and how would you tell them apart?",
    "What would have to be different for it to be false?",
    "What does it lead to? Name the next thing.",
    "Say it again without the word the card uses.",
    "Which other card of yours does it lean on?",
    "Who would argue with this, and what would they say?",
    "How would you say it to a client, kindly, in one sentence?",
    "What did you almost answer? What was right about that?",
    "Where have you met this outside the book?",
]

# ------------------------------------------------------------------ the pair on the road
THINGS = [  # what they can take, two at most
    {"id": "lantern", "name": "A lantern", "why": "for the dark"},
    {"id": "rope", "name": "A long rope", "why": "to keep hold of each other, or of a bank"},
    {"id": "blankets", "name": "Blankets", "why": "for the cold"},
    {"id": "snowshoes", "name": "Snowshoes", "why": "for deep snow"},
    {"id": "canvas", "name": "Tarred canvas", "why": "for the wet"},
]
THING_PRICE = 2
ROADS = [
    {"id": "woods", "name": "The woods", "price": 6, "nights": 1, "need": "lantern", "about": "Close by, and dark at noon."},
    {"id": "road", "name": "The old road", "price": 8, "nights": 1, "need": "rope", "about": "Both bridges are down. The banks are steep."},
    {"id": "ridge", "name": "The ridge", "price": 12, "nights": 2, "need": "blankets", "about": "Two nights out. Nothing up there stops the wind."},
]
SIGNS = {  # tonight's weather, as it looks from camp
    "snowshoes": ["The sky is low and yellow, and the smoke lies down.", "The first flakes are the size of thumbs."],
    "blankets": ["Every star is out. The bucket has a skin on it already.", "The snow squeaks underfoot. It'll be a hard one."],
    "rope": ["The low ground went white at noon and hasn't come back.", "You can hear the sentries. You can't see them."],
    "lantern": ["No moon tonight. Dagmar has checked twice.", "Thick cloud, no moon, and it's black by five."],
    "canvas": ["The canvas is dripping. By midnight every path will be water.", "It smells of rain, which it has no business doing."],
}

PATTER = {  # what she says over the counter
    "news": ["They're back. Look at that first. I want the counter clear."],
    "poor": ["You have %d. I've seen worse. Not today.", "%d. Look all you like. Looking is free until I think of a price."],
    "rich": ["%d. Sit down. Can I get you anything? That was a real question. It has prices.", "%d in hand, and you're reading the tags. Good."],
    "bare": ["You've had everything that lasts. What's left gets used up. So do most things."],
    "any": [
        "Everything on the counter is for sale. Everything under it is mine.",
        "One of these is marked down. I won't say why.",
        "Different goods tomorrow. Same prices. Same me.",
        "If you want it and can't pay, say so. I'll keep one thing back. One.",
        "You're letting the cold in. Buy something or be a door.",
        "I don't do bargains. I do arithmetic, and sometimes you win.",
        "Count it out. No, slower. I like the sound.",
    ],
}


def load_road(path: str) -> dict[str, Any]:
    """The pair's reports and what they can find. A missing or damaged file only means the road stays shut."""
    try:
        data = json.loads(read_sealed(path)) if os.path.exists(path) else {}
        return data if data.get("reports") and data.get("finds") else {}
    except (OSError, SealError, ValueError, AttributeError):
        return {}


def _rng(state: GameState, *what: Any) -> random.Random:
    return random.Random(":".join(str(w) for w in (int(state.data.get("created") or 0),) + what))


# ------------------------------------------------------------------ the stall
def _offer(rng: random.Random, item: dict[str, Any]) -> dict[str, Any]:
    return {"id": item["id"], "price": item["price"], "full": item["price"], "sold": False}


def _frayed_lately(state: GameState, today: int) -> int:
    return sum(int(d.get("st", {}).get("frayed", 0)) for k, d in state.data["days"].items() if today - 14 <= int(k) <= today)


def _lay_out(state: GameState, today: int, shuffled: int, keep: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The day's goods. keep: what was already sold today, which stays sold."""
    rng = _rng(state, "stall", today, shuffled)
    kit, aside, gone = state.data["kit"], state.data["stores"]["aside"], {o["id"] for o in keep}
    tools = [i for i in TOOLS if i["id"] not in kit and i["id"] not in gone and i["id"] != aside]
    comforts = [i for i in chest.ITEMS if i["id"] not in kit and i["id"] not in gone and i["id"] != aside]
    room = LASTING_OUT - sum(1 for o in keep if o["id"] in LASTING)
    lasting: list[dict[str, Any]] = []
    rng.shuffle(tools)
    rng.shuffle(comforts)
    while len(lasting) < room and (tools or comforts):  # something useful first, then either
        pool = tools if tools and (not lasting or not comforts or rng.random() < 0.6) else comforts
        lasting.append((pool or tools).pop())
    room = LASTING_OUT + PROVISIONS_OUT - len(keep) - len(lasting)
    goods = rng.sample([p for p in PROVISIONS if p["id"] not in gone], min(room, len(PROVISIONS) - sum(1 for g in gone if g in PROVISION)))
    offers = [_offer(rng, i) for i in lasting + goods]
    if offers and not any(o["price"] < o["full"] for o in keep):
        cheap = rng.choice(offers)
        cheap["price"] = max(1, round(cheap["full"] * MARKED_DOWN))
    offers += keep
    if aside and aside in LASTING and aside not in kit:
        offers.append(_offer(rng, LASTING[aside]))
    order = list(LASTING) + list(PROVISION)
    return sorted(offers, key=lambda o: (o["id"] in PROVISION, order.index(o["id"])))


def stall(state: GameState, today: int) -> dict[str, Any]:
    s = state.data["stores"]
    if not s["stall"] or s["stall"]["day"] != today:
        s["stall"] = {"day": today, "offers": _lay_out(state, today, 0, []), "shuffled": 0}
        state.save()
    return s["stall"]


def places(state: GameState) -> int:
    return PLACES_BIG if "satchel" in state.data["kit"] else PLACES


def carried(state: GameState) -> int:
    return sum(state.data["stores"]["satchel"].values())


def _pay(state: GameState, price: int) -> None:
    if price > state.data["supplies"]:
        raise ValueError("Not enough supplies.")
    state.data["supplies"] -= price


def buy(state: GameState, item: str, today: int) -> None:
    offer = next((o for o in stall(state, today)["offers"] if o["id"] == item), None)
    if offer is None:
        raise ValueError("Dagmar isn't selling that today.")
    if offer["sold"] or item in state.data["kit"]:
        raise ValueError("That one is sold.")
    provision = item in PROVISION
    if provision and carried(state) >= places(state):
        raise ValueError("Your satchel is full. Use something first.")
    _pay(state, offer["price"])
    offer["sold"] = True
    if provision:
        satchel = state.data["stores"]["satchel"]
        satchel[item] = satchel.get(item, 0) + 1
    else:
        state.data["kit"][item] = today
        if state.data["stores"]["aside"] == item:
            state.data["stores"]["aside"] = None
    state.save()


def set_aside(state: GameState, item: str, today: int) -> None:
    """She keeps one lasting thing back, at its price, until it is bought or let go."""
    s = state.data["stores"]
    offer = next((o for o in stall(state, today)["offers"] if o["id"] == item), None)
    if s["aside"] == item:
        s["aside"] = None
    elif offer is None or offer["sold"] or item not in LASTING:
        raise ValueError("She only keeps back things that last.")
    else:
        s["aside"] = item
    state.save()


def shuffle(state: GameState, today: int) -> None:
    s = stall(state, today)
    if s["shuffled"]:
        raise ValueError("She has shown you everything she's going to show you today.")
    _pay(state, SHUFFLE_PRICE)
    aside = state.data["stores"]["aside"]
    s["offers"] = _lay_out(state, today, 1, [o for o in s["offers"] if o["sold"] and o["id"] != aside])
    s["shuffled"] = 1
    state.save()


# ------------------------------------------------------------------ using what is carried
def use(state: GameState, item: str, today: int, text: str = "") -> None:
    s, day = state.data["stores"], state.day(today)
    st = day.setdefault("st", {})
    if s["satchel"].get(item, 0) < 1:
        raise ValueError("You aren't carrying that.")
    if item == "tea":
        s["rested"] = True
    elif item == "candle":
        if s["candle_ms"] is not None:
            raise ValueError("One is burning already.")
        s["candle_ms"] = effects.CANDLE_MS
    elif item == "sledge":
        if st.get("sledge"):
            raise ValueError("You have a place for today already.")
        st["sledge"] = True
    elif item == "order":
        if s["order"]:
            raise ValueError("Finish the order you have first.")
        kinds = [k for k in effects.ORDERS if k != "frayed" or _frayed_lately(state, today) >= 5]
        kind = _rng(state, "order", s["orders_done"], today).choice(kinds)
        s["order"] = effects.new_order(state.data, kind, today)
    elif item == "letter":
        text = " ".join(str(text or "").split())[:LETTER_LENGTH]
        if not text:
            raise ValueError("The sheet is empty.")
        if s["letter"] and s["letter"]["day"] == today:
            raise ValueError("One letter is on its way already.")
        s["letter"] = {"text": text, "day": today}
    else:
        raise ValueError("It takes the blow by itself, when there is one.")
    effects.take(state.data, item)
    state.save()


def letter_read(state: GameState) -> None:
    state.data["stores"]["letter"] = None
    state.save()


def toggle(state: GameState, item: str) -> None:
    if item not in TOOL or item not in state.data["kit"]:
        raise ValueError("You don't have that.")
    off = state.data["stores"]["off"]
    if item in off:
        off.remove(item)
    else:
        off.append(item)
    state.save()


def pin(state: GameState, cid: int, text: str) -> str:
    """The player's own note on a card. Kept here, never written to the collection."""
    pins, text = state.data["stores"]["pins"], str(text or "").strip()[:PIN_LENGTH]
    if text and not effects.has(state.data, "pins"):
        raise ValueError("You have no pins.")
    if text:
        pins[str(int(cid))] = text
    else:
        pins.pop(str(int(cid)), None)
    state.save()
    return text


def pin_of(state: GameState, cid: int) -> str:
    return state.data["stores"]["pins"].get(str(cid), "") if effects.has(state.data, "pins") else ""


# ------------------------------------------------------------------ the pair
def sign_of(state: GameState, today: int) -> dict[str, str]:
    rng = _rng(state, "sign", today)
    need = rng.choice(list(SIGNS))
    return {"need": need, "text": rng.choice(SIGNS[need])}


def send(state: GameState, road: str, things: list[str], today: int, script: dict[str, Any], march: bool) -> None:
    s, spec = state.data["stores"], next((r for r in ROADS if r["id"] == road), None)
    things = [t["id"] for t in THINGS if t["id"] in set(things or [])]
    why = _shut(state, today, script, march)
    if spec is None or why:
        raise ValueError(why or "There's no such road.")
    if len(things) > 2:
        raise ValueError("They can carry two things.")
    _pay(state, spec["price"] + THING_PRICE * len(things))
    s["road"] = {"road": road, "pack": things, "sign": sign_of(state, today)["need"], "day": today, "back": today + spec["nights"]}
    state.save()


def _shut(state: GameState, today: int, script: dict[str, Any], march: bool) -> str:
    if not script or not march:
        return "Nobody leaves camp yet."
    if state.data["stores"]["road"]:
        return "The pair is still out."
    day = state.data["days"].get(str(today), {})
    left = LEAVE_AFTER - effects._cards(day)
    return "They set out once you've done %d more card%s today, from either deck." % (left, "" if left == 1 else "s") if left > 0 else ""


def come_back(state: GameState, today: int, script: dict[str, Any]) -> None:
    """The pair always comes back. How well they were packed decides how much they bring."""
    s = state.data["stores"]
    out = s["road"]
    if not out or not script or today < out["back"] or s["news"]:
        return
    spec = next((r for r in ROADS if r["id"] == out["road"]), ROADS[0])
    needs = {spec["need"], out["sign"]}
    met = len(needs & set(out["pack"]))
    tier = "good" if met == len(needs) else "fair" if met else "poor"
    if tier == "poor" and "boots" in state.data["kit"]:
        tier = "fair"
    rng = _rng(state, "road", out["day"], out["road"])
    unfound = [f for f in script["finds"] if f["id"] not in s["finds"]]
    here = [f for f in unfound if f.get("road") == out["road"]] or unfound
    found, goods = None, []
    if here and (tier == "good" or (tier == "fair" and (not s["trips"] or rng.random() < 0.5))):
        found = rng.choice(here)["id"]
        s["finds"][found] = today
    if tier == "good" or not found:
        goods.append(rng.choice(["tea", "letter"] if tier == "poor" else ["tea", "candle", "order", "shield", "sledge"]))
    if tier == "good" and not found:
        goods.append(rng.choice(["candle", "order"]))
    for g in goods:  # what they bring is never left behind, even if the satchel is full
        s["satchel"][g] = s["satchel"].get(g, 0) + 1
    reports = [r["text"] for r in script["reports"] if r["road"] == out["road"] and r["tier"] == tier]
    s["trips"] += 1
    s["news"] = {"road": out["road"], "tier": tier, "text": rng.choice(reports) if reports else "", "find": found, "goods": goods,
                 "needs": sorted(needs), "pack": out["pack"], "day": today}
    s["road"] = None
    state.save()


def news_read(state: GameState) -> None:
    state.data["stores"]["news"] = None
    state.save()


# ------------------------------------------------------------------ what the page shows
def _patter(state: GameState, today: int, offers: list[dict[str, Any]]) -> str:
    rng, supplies = _rng(state, "patter", today, state.data["stores"]["stall"]["shuffled"]), int(state.data["supplies"])
    left = [o["price"] for o in offers if not o["sold"]]
    if state.data["stores"]["news"]:
        return PATTER["news"][0]
    if left and supplies < min(left):
        return rng.choice(PATTER["poor"]) % supplies
    if supplies >= 250:
        return rng.choice(PATTER["rich"]) % supplies
    if all(i in state.data["kit"] for i in LASTING) and rng.random() < 0.5:
        return PATTER["bare"][0]
    return rng.choice(PATTER["any"])


def payload(state: GameState, today: int, script: dict[str, Any], march: bool) -> dict[str, Any]:
    come_back(state, today, script)
    s, kit, supplies = state.data["stores"], state.data["kit"], int(state.data["supplies"])
    day_stall, room = stall(state, today), places(state) - carried(state)
    goods = []
    for o in day_stall["offers"]:
        item = PROVISION.get(o["id"]) or LASTING.get(o["id"])
        if not item:
            continue
        kind = "provision" if o["id"] in PROVISION else "tool" if o["id"] in TOOL else "comfort"
        goods.append({"id": o["id"], "name": item["name"], "kind": kind, "price": o["price"], "full": o["full"], "sold": o["sold"],
                      "effect": item["effect"], "line": item["line"], "aside": s["aside"] == o["id"], "afford": o["price"] <= supplies,
                      "full_bag": kind == "provision" and room <= 0, "have": s["satchel"].get(o["id"], 0)})
    finds = [dict(f, day=s["finds"][f["id"]]) for f in script.get("finds", []) if f["id"] in s["finds"]]
    news = dict(s["news"]) if s["news"] else None
    if news:
        news["find"] = next((f for f in script.get("finds", []) if f["id"] == news["find"]), None)
        news["goods"] = [{"id": g, "name": PROVISION[g]["name"]} for g in news["goods"]]
        news["wanted"] = [next(t["name"] for t in THINGS if t["id"] == n) for n in news.pop("needs")]
        news["place"] = next(r["name"] for r in ROADS if r["id"] == news["road"])
    out = s["road"]
    letter = s["letter"] if s["letter"] and s["letter"]["day"] < today else None
    return {
        "goods": goods,
        "patter": _patter(state, today, day_stall["offers"]),
        "shuffle": {"price": SHUFFLE_PRICE, "done": bool(day_stall["shuffled"]), "afford": SHUFFLE_PRICE <= supplies},
        "satchel": {"places": places(state), "used": carried(state),
                    "items": [{"id": p["id"], "name": p["name"], "effect": p["effect"], "use": p["use"], "n": s["satchel"][p["id"]]} for p in PROVISIONS if s["satchel"].get(p["id"])]},
        "yours": [{"id": i["id"], "name": i["name"], "effect": i["effect"], "tool": i["id"] in TOOL, "on": i["id"] not in s["off"]} for i in LASTING.values() if i["id"] in kit],
        "lasting": len(LASTING),
        "pack": effects.pack(state.data, today),
        "road": {
            "shut": _shut(state, today, script, march), "march": bool(script) and march,
            "roads": [{k: r[k] for k in ("id", "name", "price", "nights", "about")} for r in ROADS],
            "things": THINGS, "thing_price": THING_PRICE, "sign": sign_of(state, today)["text"],
            "out": {"place": next(r["name"] for r in ROADS if r["id"] == out["road"]), "days": max(1, out["back"] - today)} if out else None,
            "news": news, "trips": s["trips"],
        },
        "finds": finds, "finds_total": len(script.get("finds", [])),
        "letter": letter["text"] if letter else None,
        "slips": SLIPS if effects.has(state.data, "slips") else [],
        "pins": effects.has(state.data, "pins"), "board": effects.has(state.data, "board"), "index": effects.has(state.data, "index"),
    }
