"""What the things from Dagmar's stall do while the player studies (D86).

Everything here only adds supplies, and only for showing up: cards met, minutes spent, days come back to. A grade never
changes what a card pays, no effect changes a grade or a schedule, and an answer taken back takes its effect back too.
Works on the save's plain data, so state.py can use it without knowing the stall.
"""

from __future__ import annotations

import copy
from typing import Any

CANDLE_MS = 25 * 60_000  # a marked candle: minutes of answered cards
CANDLE_PAY = 16
SLEDGE_PAY = 2  # a place on the sledge: more on each crate and bundle of the day...
SLEDGE_MAX = 10  # ...up to this many
REST_PAY = 3  # the first crate or bundle after tea by the fire
BASKETS_PAY = 8  # ten cards from each deck in one day
BASKETS_CARDS = 10
WHETSTONE_MAX = 10  # frayed cards a day that pay one more
SITTING_GAP = 30 * 60  # seconds without an answer that end a sitting
APART = 2 * 3600  # "two sittings": this far apart

# what a sealed order can ask. Each can be done by anyone who turns up, whatever the grades.
ORDERS: dict[str, dict[str, Any]] = {
    "two": {"text": "Two sittings in one day, at least two hours apart. Ten cards each.", "need": 2, "pay": 22, "unit": "sittings"},
    "both": {"text": "Ten cards from each deck in one day.", "need": 20, "pay": 20, "unit": "cards"},
    "new": {"text": "Fifteen new cards, as slowly as you like.", "need": 15, "pay": 18, "unit": "new cards"},
    "old": {"text": "Forty cards you have met before.", "need": 40, "pay": 18, "unit": "cards"},
    "hour": {"text": "An hour of cards, in as many sittings as it takes.", "need": 60, "pay": 24, "unit": "minutes"},
    "three": {"text": "Ten cards a day, three days running.", "need": 3, "pay": 26, "unit": "days"},
    "frayed": {"text": "Meet five frayed cards. Holding them isn't required.", "need": 5, "pay": 20, "unit": "frayed cards"},
}

# what an answer can change, and so what taking it back restores
_UNDOABLE = ("satchel", "candle_ms", "rested", "order", "orders_done")


def has(data: dict, thing: str) -> bool:
    """Owned, and not put away."""
    return thing in data["kit"] and thing not in data["stores"]["off"]


def take(data: dict, thing: str) -> bool:
    """One provision out of the satchel."""
    satchel = data["stores"]["satchel"]
    if satchel.get(thing, 0) < 1:
        return False
    satchel[thing] -= 1
    if not satchel[thing]:
        del satchel[thing]
    return True


# ------------------------------------------------------------------ the sealed order
def _cards(day: dict) -> int:
    return int(day.get("lang_cards", 0)) + int(day.get("studies_cards", 0))


def _count(kind: str, day: dict) -> int:
    new = int(day.get("lang_new", 0)) + int(day.get("studies_new", 0))
    if kind == "new":
        return new
    if kind == "old":
        return max(0, _cards(day) - new)
    if kind == "hour":
        return int(day.get("time_ms", 0))
    return int(day.get("st", {}).get("frayed", 0))


def _two_sittings(day: dict) -> int:
    sits = day.get("st", {}).get("sittings", [])
    best, before = 0, 0
    for i, sit in enumerate(sits):
        before += sit[2]
        if before >= BASKETS_CARDS:
            best = max(best, 1)
            for j in range(i + 1, len(sits)):
                if sits[j][0] - sit[1] >= APART and sum(s[2] for s in sits[j:]) >= BASKETS_CARDS:
                    return 2
    return best


def new_order(data: dict, kind: str, today: int) -> dict[str, Any]:
    day = data["days"].get(str(today), {})
    base = _count(kind, day) if kind in ("new", "old", "hour", "frayed") else 0
    return {"kind": kind, "day": today, "base": base}


def order_progress(data: dict, order: dict, today: int) -> int:
    kind, need = order["kind"], ORDERS[order["kind"]]["need"]
    days = {int(k): d for k, d in data["days"].items() if order["day"] <= int(k) <= today}
    if kind in ("new", "old", "hour", "frayed"):
        total = max(0, sum(_count(kind, d) for d in days.values()) - order["base"])
        return min(need, total // 60_000 if kind == "hour" else total)
    if kind == "both":
        d = days.get(today, {})
        return min(10, int(d.get("lang_cards", 0))) + min(10, int(d.get("studies_cards", 0)))
    if kind == "two":
        return _two_sittings(days.get(today, {}))
    run, at = 0, today if _cards(days.get(today, {})) >= 10 else today - 1  # today may still come
    while _cards(days.get(at, {})) >= 10:
        run, at = run + 1, at - 1
    return min(need, run)


# ------------------------------------------------------------------ one answer
def snapshot(data: dict, day: dict) -> dict[str, Any]:
    keep = {k: copy.deepcopy(data["stores"][k]) for k in _UNDOABLE}
    return {"stores": keep, "day": copy.deepcopy(day.get("st", {}))}


def restore(data: dict, day: dict, before: dict[str, Any] | None) -> None:
    if before:
        data["stores"].update(copy.deepcopy(before["stores"]))
        day["st"] = copy.deepcopy(before["day"])


def before_answer(day: dict, today: int, last_played: int | None) -> None:
    """Remembered on the day's first answer: was the player away before today?"""
    day.setdefault("st", {}).setdefault("away", bool(last_played is not None and today - last_played > 1))


def after_answer(data: dict, day: dict, today: int, now: float, *, first: bool, unit: bool, paid: int, leech: bool,
                 time_ms: int, shield: bool = False) -> list[dict[str, Any]]:
    """What one counted answer brings on top of its crate or bundle: [{k: what, n: supplies}]."""
    stores, st, out = data["stores"], day.setdefault("st", {}), []
    sits = st.setdefault("sittings", [])
    if sits and now - sits[-1][1] <= SITTING_GAP:
        sits[-1][1] = int(now)
        sits[-1][2] += int(first)
    else:
        sits.append([int(now), int(now), int(first)])
    if shield:
        take(data, "shield")
    if leech and first:
        st["frayed"] = st.get("frayed", 0) + 1
        if has(data, "whetstone") and st["frayed"] <= WHETSTONE_MAX:
            out.append({"k": "whetstone", "n": 1})
    if unit:
        if st.get("sledge") and st.get("sledge_units", 0) < SLEDGE_MAX:
            st["sledge_units"] = st.get("sledge_units", 0) + 1
            out.append({"k": "sledge", "n": SLEDGE_PAY})
        if stores["rested"]:
            stores["rested"] = False
            out.append({"k": "tea", "n": REST_PAY})
        if has(data, "pot") and st.get("away") and not st.get("pot") and paid:
            st["pot"] = True
            out.append({"k": "pot", "n": paid})
    if has(data, "baskets") and not st.get("baskets") and min(day.get("lang_cards", 0), day.get("studies_cards", 0)) >= BASKETS_CARDS:
        st["baskets"] = True
        out.append({"k": "baskets", "n": BASKETS_PAY})
    if stores["candle_ms"] is not None:
        stores["candle_ms"] -= max(0, int(time_ms))
        if stores["candle_ms"] <= 0:
            stores["candle_ms"] = None
            out.append({"k": "candle", "n": CANDLE_PAY})
    order = stores["order"]
    if order and order_progress(data, order, today) >= ORDERS[order["kind"]]["need"]:
        stores["order"] = None
        stores["orders_done"] += 1
        out.append({"k": "order", "n": ORDERS[order["kind"]]["pay"]})
    return out


def pack(data: dict, today: int) -> dict[str, Any]:
    """What is carried and what is at work, for the strip by the supplies."""
    stores, st = data["stores"], data["days"].get(str(today), {}).get("st", {})
    order = stores["order"]
    spec = ORDERS[order["kind"]] if order else None
    return {
        "satchel": dict(stores["satchel"]),
        "candle": None if stores["candle_ms"] is None else {"left": max(1, -(-stores["candle_ms"] // 60_000)), "of": CANDLE_MS // 60_000, "pay": CANDLE_PAY},
        "sledge": {"units": st.get("sledge_units", 0), "of": SLEDGE_MAX, "pay": SLEDGE_PAY} if st.get("sledge") else None,
        "rested": REST_PAY if stores["rested"] else 0,
        "order": {"text": spec["text"], "unit": spec["unit"], "done": order_progress(data, order, today), "need": spec["need"], "pay": spec["pay"]} if order else None,
    }
