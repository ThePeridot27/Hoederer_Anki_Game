"""Story scenes: the campaign map, which episodes are unlocked, and the story's saved variables.

The compiled Ink story ships sealed in addon/story/story.sealed together with a
scene index (id, title, part, leg, trigger, cost, rev). The whole story is one line
of episodes in index order. Triggers are tiny expressions such as
`siege_pct >= 0.4`, `siege_shares >= 1`, `siege_broken`, `campaign_secured >= 0.05`
or `first`; they are the learning gates and never cost anything.

The campaign map (D61, D67): an episode becomes open when every earlier episode has
been played, its trigger holds, and today's work is done (30 minutes of answers on any
deck, or the day's watch or Siege share). Opening it costs EPISODE_COST supplies, at
most one a day; a free episode (the prologue) opens by itself. An opened episode stays
ready until it is played, so leaving one never costs twice. Since D67 the story no longer
waits on the deck's progress: triggers are story order ("first"), and the Siege's story
can end before the backlog does (the rest is "the unfinished count").
"""

from __future__ import annotations

import json
import operator
import os
import re
from typing import Any

from .seal import SealError, read_sealed
from .state import EPISODE_COST, GameState

OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt, "==": operator.eq}
TRIGGER_RE = re.compile(r"^\s*([a-z_]+)\s*(?:(>=|<=|==|>|<)\s*(-?[\d.]+))?\s*$")
COMPUTED_VARS = {"pname", "pname_jp", "kept", "lost"}
LEGS_PLANNED = 12  # leg 0: Vell Toll (prologue and the Siege); legs 1-10: the chapters; 11: the finale
LEG_NAMES = {0: "Vell Toll"}  # names the player already knows; other legs show their chapter title once opened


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

    def mark_seen(self, scene_id: str, today: int, variables: dict[str, Any] | None, met: list[str] | None,
                  replay: bool = False) -> None:
        """Record a first play, or a replay of a revised scene (its new choices count; Bond
        earned in the first play is not earned twice)."""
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
            if key == "bond" and replay:
                continue
            if key not in COMPUTED_VARS and isinstance(value, (str, int, float, bool)):
                prog["vars"][key] = value
        for who in met or []:
            if isinstance(who, str) and who and who not in prog["met"]:
                prog["met"].append(who)
        if scene.get("stage"):
            # a scene can move Hoederer to a new stage when it is first seen (tag: stage)
            self.state.data["stage"] = max(int(self.state.data.get("stage", 1)), int(scene["stage"]))
        self.state.save()

    # the campaign map ---------------------------------------------------------------

    def context(self, today: int, siege: dict[str, Any], extra: dict[str, Any] | None = None) -> dict[str, Any]:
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
        ctx = {
            "siege_started": int(bool(siege.get("started"))),
            "siege_pct": (triaged / initial) if initial else (1.0 if broken else 0.0),
            "siege_shares": shares,
            "siege_broken": int(broken),
            "stage": int(data.get("stage", 1)),
            "phase_campaign": int(data.get("phase") == "campaign"),
            "campaign_secured": 0.0,
        }
        ctx.update(extra or {})
        return ctx

    @staticmethod
    def leg_of(scene: dict[str, Any]) -> int:
        try:
            return int(scene.get("leg", 0))
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def cost_of(scene: dict[str, Any]) -> int:
        """Free only when the knot says `# cost: 0` (the prologue); the story's first knot is free too."""
        if str(scene.get("cost", "")).strip() == "0" or scene.get("order", -1) == 0:
            return 0
        return EPISODE_COST

    def ordered(self) -> list[dict[str, Any]]:
        return sorted(self.scenes, key=lambda s: s.get("order", 0))

    def unlocked(self, scene_id: str) -> bool:
        return scene_id in self.progress.setdefault("unlocked", {}) or self.seen(scene_id)

    def leg_started(self, leg: int) -> int | None:
        """The day the first episode of a leg was opened, if it has been."""
        days = [self.progress["unlocked"][s["id"]] for s in self.scenes
                if self.leg_of(s) == leg and s["id"] in self.progress.setdefault("unlocked", {})]
        days += [self.progress["seen"][s["id"]] for s in self.scenes if self.leg_of(s) == leg and self.seen(s["id"])]
        return min(days) if days else None

    def _gate(self, scene: dict[str, Any], ctx: dict[str, Any], today: int) -> tuple[bool, str]:
        """Whether a scene's learning gate holds, and if not, what it waits for (spoiler-free)."""
        reasons = []
        for clause in str(scene.get("trigger", "")).split("&&"):
            if not evaluate(clause, ctx):
                reasons.append(describe(clause, ctx))
        return (not reasons, " and ".join(r for r in reasons if r))

    def walk(self, today: int, siege: dict[str, Any], extra: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Every scene in story order with its status on the map:
        seen, ready (opened, not yet played), open (can be opened now), short (not enough
        supplies), tomorrow (today's episode already opened), study (today's 30 minutes not
        yet done), locked (a story gate), queued (an earlier episode is still to be played)
        and hidden (further on)."""
        ctx = self.context(today, siege, extra)
        prog = self.progress
        used_today = prog.get("last_unlock_day") == today
        supplies = int(self.state.data.get("supplies", 0))
        out: list[dict[str, Any]] = []
        found_next = False
        pending_ready = False
        for scene in self.ordered():
            sid = scene["id"]
            node = {"id": sid, "title": scene["title"], "part": scene.get("part", ""), "leg": self.leg_of(scene),
                    "cost": self.cost_of(scene), "reason": ""}
            if self.seen(sid):
                node["status"] = "seen"
            elif sid in prog.setdefault("unlocked", {}):
                node["status"] = "ready"
                pending_ready = True
            elif found_next:
                node["status"] = "hidden"
            else:
                found_next = True
                ok, why = self._gate(scene, ctx, today)
                if not ok:
                    node["status"], node["reason"] = "locked", "Opens " + why
                elif pending_ready:
                    node["status"], node["reason"] = "queued", "Play the episode before it first"
                elif node["cost"] and used_today:
                    node["status"], node["reason"] = "tomorrow", "One episode a day: this one opens tomorrow"
                elif node["cost"] and not ctx.get("studied_today", True):
                    node["status"], node["reason"] = "study", "Opens after %d minutes of study today (%d so far, any deck)" % (
                        ctx.get("study_needed", 30), ctx.get("study_minutes", 0))
                elif node["cost"] > supplies:
                    node["status"], node["reason"] = "short", "Needs %d supplies (you have %d)" % (node["cost"], supplies)
                else:
                    node["status"] = "open"
            out.append(node)
        return out

    def open_free(self, today: int, siege: dict[str, Any], extra: dict[str, Any] | None = None) -> None:
        """Free episodes (the prologue) open by themselves."""
        for node in self.walk(today, siege, extra):
            if node["status"] == "open" and node["cost"] == 0:
                self.progress["unlocked"][node["id"]] = today
                self.state.save()

    def unlock(self, scene_id: str, today: int, siege: dict[str, Any], extra: dict[str, Any] | None = None) -> dict[str, Any]:
        node = next((n for n in self.walk(today, siege, extra) if n["id"] == scene_id), None)
        if node is None:
            raise ValueError("No such episode.")
        if node["status"] in ("seen", "ready"):
            return node
        if node["status"] != "open":
            raise ValueError(node["reason"] or "That episode isn't open yet.")
        if node["cost"]:
            self.state.spend(node["cost"])
            self.progress["last_unlock_day"] = today
        self.progress["unlocked"][scene_id] = today
        self.state.save()
        node["status"] = "ready"
        return node

    def due(self, today: int, siege: dict[str, Any], extra: dict[str, Any] | None = None) -> list[str]:
        """Episodes opened and not yet played, in story order."""
        if not self.available:
            return []
        self.open_free(today, siege, extra)
        return [n["id"] for n in self.walk(today, siege, extra) if n["status"] == "ready"]

    def map(self, today: int, siege: dict[str, Any], extra: dict[str, Any] | None = None) -> dict[str, Any]:
        """The campaign map, spoiler-free: titles only for played, opened and next episodes;
        legs not yet reached show no title and no episodes."""
        nodes = self.walk(today, siege, extra) if self.available else []
        nxt = next((n for n in nodes if n["status"] not in ("seen", "ready", "hidden")), None)
        legs = []
        for leg in range(LEGS_PLANNED):
            own = [n for n in nodes if n["leg"] == leg]
            reached = any(n["status"] != "hidden" for n in own) and (leg == 0 or any(n["status"] in ("seen", "ready") for n in own) or (nxt and nxt["leg"] == leg and nxt["status"] != "locked"))
            shown = []
            for n in own if reached else []:
                visible = n["status"] in ("seen", "ready") or n is nxt
                shown.append({"id": n["id"], "status": n["status"], "title": n["title"] if visible else None,
                              "reason": n["reason"] if n is nxt else "", "cost": n["cost"]})
            title = LEG_NAMES.get(leg) if leg in LEG_NAMES else (own[0]["part"] if reached and own else None)
            done = bool(own) and all(n["status"] == "seen" for n in own)
            legs.append({"leg": leg, "title": title, "reached": bool(reached), "done": done, "nodes": shown})
        return {
            "legs": legs,
            "next": ({"id": nxt["id"], "status": nxt["status"], "reason": nxt["reason"], "cost": nxt["cost"], "leg": nxt["leg"],
                      "title": nxt["title"] if nxt["status"] != "locked" else None} if nxt else None),
            "cost": EPISODE_COST,
            "opened_today": self.progress.get("last_unlock_day") == today,
            "destination": "Kesselhall" if self.leg_started(1) is not None else None,
            "features": sorted({f.strip() for n in self.ordered() if self.seen(n["id"]) for f in str(n.get("map", "")).split(",") if f.strip()}),
            "count": next((int(n["count"]) for n in reversed(self.ordered()) if self.seen(n["id"]) and str(n.get("count", "")).isdigit()), None),
            "study": {"minutes": int((extra or {}).get("study_minutes", 0)), "needed": int((extra or {}).get("study_needed", 30)),
                      "done": bool((extra or {}).get("studied_today", True))},
            "seen": sum(1 for n in nodes if n["status"] == "seen"),
            "shown": int(self.progress.get("map_shown", 0)),
        }

    def journal(self) -> list[dict[str, Any]]:
        out = []
        for scene in self.ordered():
            if self.seen(scene["id"]):
                out.append({
                    "id": scene["id"],
                    "title": scene["title"],
                    "part": scene.get("part", ""),
                    "revised": self.revised(scene["id"]),
                })
        return out

    def payload(self, today: int, siege: dict[str, Any], extra: dict[str, Any] | None = None) -> dict[str, Any]:
        due = self.due(today, siege, extra)
        return {
            "available": self.available,
            "due": due,
            "journal": self.journal(),
            "vars": dict(self.progress["vars"]),
            "met": list(self.progress["met"]),
            "map": self.map(today, siege, extra),
        }


def describe(clause: str, ctx: dict[str, Any]) -> str:
    """A spoiler-free sentence for one unmet trigger clause."""
    m = TRIGGER_RE.match(clause)
    if not m:
        return "later in the story"
    name, _op, value = m.groups()
    v = float(value) if value is not None else None
    if name == "siege_shares":
        n = int(v or 1)
        return "after your first Siege share" if n <= 1 else "after %d Siege shares" % n
    if name == "siege_pct":
        return "at %d%% of the Siege counted (now %d%%)" % (round((v or 0) * 100), int(ctx.get("siege_pct", 0) * 100))
    if name == "siege_broken":
        return "when the Siege is broken"
    if name == "siege_started":
        return "when the Siege begins"
    if name == "campaign_secured":
        return "when %d%% of the campaign's words are secured (now %.1f%%)" % (round((v or 0) * 100), ctx.get("campaign_secured", 0) * 100)
    if name == "stage":
        return "when he trusts you further"
    if name in ("trust", "respect", "bond"):
        return "when he trusts you further"
    return "later in the story"
