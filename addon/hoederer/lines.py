"""Hoederer's interim lines for M1 (stage 1, common tongue).

These are placeholders in his voice until the Ink story scenes arrive in M2/M3.
Picks avoid repeating the last few choices for each key.
"""

from __future__ import annotations

import json
import os
import random

from .state import GameState


class Lines:
    def __init__(self, path: str, state: GameState) -> None:
        with open(path, encoding="utf-8") as f:
            self.lines: dict[str, list[str]] = json.load(f)
        self.state = state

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
