"""Story scenes: which ones are due, what has been seen, and the story's saved variables.

The compiled Ink story ships sealed in addon/story/story.sealed together with a
scene index (id, title, part, trigger, pace). Scenes play in index order within
their part, each once. Triggers are tiny expressions such as
`siege_pct >= 0.4`, `siege_shares >= 1`, `siege_broken` or `first`.

Pacing: a scene tagged `pace: daily` plays at most one per day, so catching up
after a gap never dumps a whole act at once. Pacing is lifted once the Siege is
broken, so the rest of Act I can catch up before the breakout plays.
"""

from __future__ import annotations

import json
import operator
import os
import re
from typing import Any

from .seal import SealError, read_sealed
from .state import GameState

OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt, "==": operator.eq}
TRIGGER_RE = re.compile(r"^\s*([a-z_]+)\s*(?:(>=|<=|==|>|<)\s*(-?[\d.]+))?\s*$")
COMPUTED_VARS = {"pname", "pname_jp", "kept", "lost"}
PART_ORDER = ["Prologue", "The Siege"]


def evaluate(trigger: str, ctx: dict[str, Any]) -> bool:
    """All clauses (joined by '&&') must hold. Unknown names are false."""
    for clause in str(trigger).split("&&"):
        m = TRIGGER_RE.match(clause)
        if not m:
            return False
        name, op, value = m.groups()
        if name == "first":
            continue
        current = ctx.get(name, 0)
        if op is None:
            if not current:
                return False
        elif not OPS[op](float(current), float(value)):
            return False
    return True


class StoryBook:
    def __init__(self, path: str, state: GameState) -> None:
        self.state = state
        self.path = path
        self.data: dict[str, Any] | None = None
        self.error: str | None = None
        if os.path.exists(path):
            try:
                self.data = json.loads(read_sealed(path))
            except (OSError, SealError, ValueError) as err:
                self.error = str(err)

    @property
    def available(self) -> bool:
        return self.data is not None

    @property
    def scenes(self) -> list[dict[str, Any]]:
        return self.data["scenes"] if self.data else []

    def scene(self, scene_id: str) -> dict[str, Any] | None:
        return next((s for s in self.scenes if s["id"] == scene_id), None)

    def story_json(self) -> str:
        return self.data["story"] if self.data else ""

    def woven_words(self) -> dict[str, str]:
        return dict(self.data.get("woven", {})) if self.data else {}

    # saved progress ------------------------------------------------------------

    @property
    def progress(self) -> dict[str, Any]:
        return self.state.data["story"]

    def seen(self, scene_id: str) -> bool:
        return scene_id in self.progress["seen"]

    @staticmethod
    def rev_of(scene: dict[str, Any]) -> int:
        try:
            return int(scene.get("rev", 1))
        except (TypeError, ValueError):
            return 1

    def revised(self, scene_id: str) -> bool:
        """True when the player saw an older version of a scene that has since been rewritten."""
        scene = self.scene(scene_id)
        if scene is None or not self.seen(scene_id):
            return False
        played = int(self.progress.setdefault("seen_rev", {}).get(scene_id, 1))
        return self.rev_of(scene) > played

    def mark_seen(self, scene_id: str, today: int, variables: dict[str, Any] | None, met: list[str] | None) -> None:
        """Record a first play, or a replay of a revised scene (its new choices count)."""
        scene = self.scene(scene_id)
        if scene is None:
            return
        prog = self.progress
        prog.setdefault("seen_rev", {})[scene_id] = self.rev_of(scene)
        if scene_id not in prog["seen"]:
            prog["seen"][scene_id] = today
            if scene.get("pace") == "daily":
                prog["last_paced_day"] = today
        for key, value in (variables or {}).items():
            if key not in COMPUTED_VARS and isinstance(value, (str, int, float, bool)):
                prog["vars"][key] = value
        for who in met or []:
            if isinstance(who, str) and who and who not in prog["met"]:
                prog["met"].append(who)
        if scene.get("stage"):
            # a scene can move Hoederer to a new stage when it is first seen (tag: stage)
            self.state.data["stage"] = max(int(self.state.data.get("stage", 1)), int(scene["stage"]))
        self.state.save()

    # due scenes ------------------------------------------------------------------

    def context(self, today: int, siege: dict[str, Any]) -> dict[str, Any]:
        data = self.state.data
        initial = siege.get("initial") or 0
        triaged = siege.get("kept", 0) + siege.get("lost", 0)
        shares = 0
        for key, day in data["days"].items():
            if int(key) < today and day.get("siege_kept", 0) + day.get("siege_lost", 0) > 0:
                shares += 1
        if siege.get("started") and siege.get("today", 0) >= siege.get("cap", 1):
            shares += 1
        broken = bool(siege.get("broken"))
        if broken:
            shares = max(shares, 1)
        return {
            "siege_started": int(bool(siege.get("started"))),
            "siege_pct": (triaged / initial) if initial else (1.0 if broken else 0.0),
            "siege_shares": shares,
            "siege_broken": int(broken),
            "stage": int(data.get("stage", 1)),
            "phase_campaign": int(data.get("phase") == "campaign"),
        }

    def due(self, today: int, siege: dict[str, Any]) -> list[str]:
        if not self.available:
            return []
        ctx = self.context(today, siege)
        prog = self.progress
        paced_today = prog.get("last_paced_day") == today and not ctx["siege_broken"]
        out: list[str] = []
        blocked_parts: set[str] = set()
        for scene in sorted(self.scenes, key=lambda s: s.get("order", 0)):
            part = scene.get("part", "")
            if self.seen(scene["id"]):
                continue
            if part in blocked_parts or not self._earlier_parts_done(part):
                continue
            # scenes in a part play in order: the first unseen one blocks the rest
            blocked_parts.add(part)
            if not evaluate(scene["trigger"], ctx):
                continue
            if scene.get("pace") == "daily" and (paced_today or any(self.scene(o).get("pace") == "daily" for o in out)):
                continue
            out.append(scene["id"])
        return out

    def _earlier_parts_done(self, part: str) -> bool:
        if part not in PART_ORDER:
            return True
        for earlier in PART_ORDER[: PART_ORDER.index(part)]:
            if any(not self.seen(s["id"]) for s in self.scenes if s.get("part") == earlier):
                return False
        return True

    def journal(self) -> list[dict[str, Any]]:
        out = []
        for scene in sorted(self.scenes, key=lambda s: s.get("order", 0)):
            if self.seen(scene["id"]):
                out.append({
                    "id": scene["id"],
                    "title": scene["title"],
                    "part": scene.get("part", ""),
                    "revised": self.revised(scene["id"]),
                })
        return out

    def payload(self, today: int, siege: dict[str, Any]) -> dict[str, Any]:
        return {
            "available": self.available,
            "due": self.due(today, siege),
            "journal": self.journal(),
            "vars": dict(self.progress["vars"]),
            "met": list(self.progress["met"]),
        }
