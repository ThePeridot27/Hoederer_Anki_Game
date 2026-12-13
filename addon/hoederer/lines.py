"""Hoederer's lines outside the story scenes.

lines_m1.json holds the short lines for briefings, debriefs and other moments.
camp_lines.json holds the camp pool (D62): many lines, each with conditions (phase,
time of day, story progress, stage, mood), one picked at random from those that fit.
Picks avoid repeating recent choices.
"""

from __future__ import annotations

import json
import os
import random

from .state import GameState


PARTS_OF_DAY = (("night", 0, 4), ("dawn", 4, 8), ("day", 8, 17), ("evening", 17, 21), ("night", 21, 24))


def part_of_day(hour: int) -> str:
    for name, start, end in PARTS_OF_DAY:
        if start <= hour < end:
            return name
    return "day"


class Lines:
    def __init__(self, path: str, state: GameState, camp_path: str | None = None) -> None:
        with open(path, encoding="utf-8") as f:
            self.lines: dict[str, list[str]] = json.load(f)
        self.state = state
        self.camp_pool: list[dict] = []
        if camp_path and os.path.exists(camp_path):
            with open(camp_path, encoding="utf-8") as f:
                self.camp_pool = json.load(f).get("camp", [])

    @staticmethod
    def fits(entry: dict, ctx: dict) -> bool:
        """Whether a camp line fits now. ctx: phase (siege|march), when, time, stage,
        seen (set of scene ids), legs (set of legs begun)."""
        if entry.get("when", "fresh") != ctx["when"]:
            return False
        if entry.get("phase") and entry["phase"] != ctx["phase"]:
            return False
        if entry.get("time") and ctx["time"] not in entry["time"]:
            return False
        if entry.get("after") and entry["after"] not in ctx["seen"]:
            return False
        if entry.get("before") and entry["before"] in ctx["seen"]:
            return False
        if "after_leg" in entry and int(entry["after_leg"]) not in ctx["legs"]:
            return False
        if "before_leg" in entry and int(entry["before_leg"]) in ctx["legs"]:
            return False
        if int(entry.get("stage", 1)) > ctx["stage"] or int(entry.get("stage_max", 9)) < ctx["stage"]:
            return False
        return True

    def camp(self, ctx: dict) -> dict:
        """A random camp line that fits; returns {text, kind: speech|narr|jp, tr}."""
        pool = [i for i, e in enumerate(self.camp_pool) if self.fits(e, ctx)]
        if not pool and ctx["when"] in ("done", "back", "back_long"):
            pool = [i for i, e in enumerate(self.camp_pool) if self.fits(e, dict(ctx, when="fresh"))]
        if not pool:
            return {"text": "", "kind": "narr", "tr": ""}
        recent: list[int] = self.state.data["lines_recent"].setdefault("camp", [])
        fresh = [i for i in pool if i not in recent] or pool
        choice = random.choice(fresh)
        recent.append(choice)
        del recent[: max(0, len(recent) - 40)]
        e = self.camp_pool[choice]
        if e.get("jp"):
            return {"text": e["jp"], "kind": "jp", "tr": e.get("tr", "")}
        return {"text": e.get("t", ""), "kind": "narr" if e.get("narr") else "speech", "tr": ""}

    def pick(self, key: str, **values) -> str:
        options = self.lines.get(key) or [""]
        recent: list[int] = self.state.data["lines_recent"].setdefault(key, [])
        fresh = [i for i in range(len(options)) if i not in recent] or list(range(len(options)))
        choice = random.choice(fresh)
        recent.append(choice)
        del recent[: max(0, len(recent) - max(1, len(options) // 2))]
        line = options[choice]
        try:
            return line.format(**values)
        except (KeyError, IndexError):
            return line

    def sequence(self, key: str) -> list[str]:
        return list(self.lines.get(key, []))


def portrait_file(user_files: str) -> str | None:
    folder = os.path.join(user_files, "portraits")
    if not os.path.isdir(folder):
        return None
    for name in sorted(os.listdir(folder)):
        stem, ext = os.path.splitext(name)
        if stem.lower() == "hoederer" and ext.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
            return name
    return None
