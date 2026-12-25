"""Where the camp stands, and how it is today: everything the page needs to show it (js/camp.js, js/place.js).

Nothing is decided here that the player could win or lose: it only reads what the save already knows. The ground comes from
the story by itself: an episode that ends somewhere else carries the tag  # camp: <ground> , and every episode after it
is there too, until another one says otherwise. A new chapter needs no line of code.
"""
from __future__ import annotations

import math
from typing import Any

from . import effects, stores
from .state import GameState

FIRST = "toll"  # where the story begins
CARDS = 40.0  # after so many cards the fire is a good deal bigger; it never quite stops growing until the day's work is done
SNOWED = (0.0, 0.0, 0.25, 0.5, 0.75, 1.0)  # by whole days missed: one costs nothing


def ground(scenes: list[dict[str, Any]], seen: Any) -> str:
    """The last place an episode moved the camp to, of those the player has seen."""
    at = FIRST
    for scene in scenes:
        if scene["id"] in seen and scene.get("camp"):
            at = str(scene["camp"])
    return at


def grounds(scenes: list[dict[str, Any]]) -> dict[str, str]:
    """Where each episode plays: where the camp stood when it began. For replays from the Journal."""
    at, out = FIRST, {}
    for scene in scenes:
        out[scene["id"]] = at
        at = str(scene.get("camp") or at)
    return out


def studied(day: dict[str, Any], done: bool) -> float:
    """How big the fire is: 0 before the first card, 1 when the day's work is done. Which grade a card got doesn't matter."""
    return 1.0 if done else round(0.95 * (1 - math.exp(-effects._cards(day) / CARDS)), 3)


def away(today: int, last: int | None) -> float:
    """How far the camp is snowed in after days without a card. One session digs it out."""
    missed = today - last - 1 if last is not None and last < today else 0
    return SNOWED[max(0, min(missed, len(SNOWED) - 1))]


def payload(state: GameState, today: int, scenes: list[dict[str, Any]], done: bool) -> dict[str, Any]:
    seen, data = state.data["story"].get("seen", {}), state.data
    return {
        "ground": ground(scenes, seen),
        "study": studied((data.get("days") or {}).get(str(today)) or {}, done),
        "away": away(today, data.get("last_day_played")),
        "sign": stores.sign_of(state, today)["need"],
        "things": today + sum(1 for s in scenes if s["id"] in seen),  # what lies about: another day, another episode
        "out": bool((data.get("stores") or {}).get("road")),
    }
