"""The medic's chest (D76): the shelf's own thing that grows.

Two halves, and they never mix:

- What is traded for. Dagmar parts with one thing a day for supplies. Each one is a lasting
  comfort that is seen or heard at the shelf. None of them buys Trust, Respect, Bond, story,
  speed or a better grade, nothing touches Anki, and nothing is ever lost again.
- What comes from showing up. Ilse argues with her textbook in its margins. Every MARGIN_DAYS
  days with at least a crate's worth of shelf cards, she leaves one more page open. Grades and
  amounts don't matter, and missed days take nothing away.
"""

from __future__ import annotations

import json
import os
from typing import Any

from .seal import SealError, read_sealed
from .state import MARGIN_DAYS, GameState

ITEMS: list[dict[str, Any]] = [
    {"id": "ribbon", "name": "A red ribbon", "price": 40,
     "effect": "Marks your place. It runs down the edge of each page and lengthens as the next crate comes closer.",
     "line": "Forty, for a ribbon. It's silk. You want string, string is free."},
    {"id": "herbs", "name": "Drying herbs", "price": 50,
     "effect": "Strung up over the medic's shelf, where you can see them from the war table.",
     "line": "Fifty. Yarrow, sage, and one Ilse won't name. Hang it. Don't smoke it."},
    {"id": "lamp", "name": "A second lamp", "price": 60,
     "effect": "Warmer light on the casebook's pages.",
     "line": "Sixty. It was a ship's lamp. The ship doesn't need it."},
    {"id": "bell", "name": "A brass bell", "price": 70,
     "effect": "Rings once when a crate comes in.",
     "line": "Seventy. It came off a goat. The goat was cheaper."},
    {"id": "glass", "name": "A sandglass", "price": 80,
     "effect": "Stands beside your page and runs with the day's half hour.",
     "line": "Eighty. It runs half an hour, near enough. Near enough is why it's eighty."},
    {"id": "kettle", "name": "A kettle with a lid", "price": 90,
     "effect": "Simmers by the fire while you read.",
     "line": "Ninety, and the lid fits. Find me another one in this camp whose lid fits."},
    {"id": "wax", "name": "Red sealing wax", "price": 110,
     "effect": "Every day's work you finish gets a seal in the ledger and the casebook, past days too.",
     "line": "A hundred and ten. Wax and a blank stamp. What you close with it is your business."},
]


def load_margins(path: str) -> list[dict[str, str]]:
    """Ilse's notes: [{id, title, book, note}]. A missing or damaged file just means no notes."""
    if not os.path.exists(path):
        return []
    try:
        return list(json.loads(read_sealed(path))["margins"])
    except (OSError, SealError, ValueError, KeyError, TypeError):
        return []


def _open_notes(state: GameState, margins: list[dict[str, str]]) -> int:
    return min(len(margins), state.shelf_days() // MARGIN_DAYS)


def payload(state: GameState, today: int, margins: list[dict[str, str]]) -> dict[str, Any]:
    kit, supplies = state.data["kit"], int(state.data["supplies"])
    read = set(state.data["margins_read"])
    days, opened = state.shelf_days(), _open_notes(state, margins)
    notes = [dict(m, read=m["id"] in read) for m in margins[:opened]]
    return {
        "items": [dict(i, owned=i["id"] in kit, afford=i["price"] <= supplies) for i in ITEMS],
        "traded_today": state.data.get("last_trade_day") == today,
        "notes": notes,
        "unread": sum(1 for n in notes if not n["read"]),
        "total": len(margins),
        "days": days,
        "next_in": MARGIN_DAYS - days % MARGIN_DAYS if opened < len(margins) else 0,
    }


def trade(state: GameState, item_id: str, today: int) -> None:
    item = next((i for i in ITEMS if i["id"] == item_id), None)
    if item is None:
        raise ValueError("Dagmar doesn't have that.")
    state.buy(item["id"], item["price"], today)


def mark_read(state: GameState, note_id: str, margins: list[dict[str, str]]) -> None:
    if note_id not in {m["id"] for m in margins[: _open_notes(state, margins)]}:
        raise ValueError("That page isn't open yet.")
    if note_id not in state.data["margins_read"]:
        state.data["margins_read"].append(note_id)
        state.save()
