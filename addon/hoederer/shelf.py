"""What comes up on the medic's shelf (D118): stars and topics, without a filtered deck.

A filtered deck in Anki takes its cards out of their own deck and sends each one home as soon as it is done. The next day
the filtered deck is empty, the cards are due somewhere else, and a shelf that looks at the filtered deck never shows them
again. So the shelf keeps looking at the deck itself and only chooses among the cards Anki has for today:

1. what is being learned and is due this minute, as in Anki;
2. cards due today that fit the choice;
3. new cards that fit it, within Anki's own daily limits;
4. the rest of what is due today. The choice is about new cards: something already studied is never hidden, it comes last.

No card is moved, and each is graded by Anki in its own deck, so it returns on the day Anki gives it. This module only reads
the collection (bringing cards home from old filtered decks is the one exception, and only when the player asks).
"""

from __future__ import annotations

import re
import time
from collections import Counter
from typing import Any

from . import text

STARS_ONLY = re.compile(r"^[\s★☆✪✭✮⭐✶✷✸✹*\ufe0f]+$")
STAR_ON = re.compile(r"[★✪✭✮⭐✶✷✸✹*]")
OUT_OF = re.compile(r"^\s*(\d)\s*/\s*\d\s*$")
DIGIT = re.compile(r"^\s*([1-5])\s*$")
PRIORITY_NAME = re.compile(r"pomemb|priorit|import|zvezd|star|rating|ocena", re.I)
TOPIC_NAME = re.compile(r"^tema|topic|categ|kategor|chapter|poglav|sklop|section|lecture|predavan|subject|predmet|unit|modul|week|teden|podro", re.I)
PRIORITY_TAG = re.compile(r"^(?:p|prio|priority)[-_]?([123])$", re.I)
WORD_TAGS = {"jedro": 3, "podrobnost": 1}  # the player's older decks: core cards and details
MAX_STARS = 5


def ids2str(ids) -> str:
    return "(" + ",".join(str(int(i)) for i in ids) + ")"


def rate(plain: str, named: bool) -> int | None:
    """How many stars a field says, or None if it isn't a rating. A bare number counts only in a field named like one."""
    if not plain.strip():
        return None
    if STARS_ONLY.match(plain):
        return min(MAX_STARS, len(STAR_ON.findall(plain)))
    m = OUT_OF.match(plain) or (DIGIT.match(plain) if named else None)
    return min(MAX_STARS, int(m.group(1))) if m else None


def rate_tags(tags: str) -> int:
    """P1 is the most important tag, so it is three stars."""
    best = 0
    for tag in tags.split():
        leaf = tag.split("::")[-1]
        m = PRIORITY_TAG.match(leaf)
        best = max(best, 4 - int(m.group(1)) if m else WORD_TAGS.get(leaf.lower(), 0))
    return best


def natural(value: str) -> list[Any]:
    return [(0, int(p), "") if p.isdigit() else (1, 0, p.lower()) for p in re.split(r"(\d+)", value) if p]


def clean(choice: Any) -> dict[str, Any]:
    """A choice as it is stored: empty lists mean everything."""
    choice = choice if isinstance(choice, dict) else {}
    stars = sorted({int(s) for s in choice.get("stars") or [] if str(s).isdigit() and 0 <= int(s) <= MAX_STARS}, reverse=True)
    topics = list(dict.fromkeys(str(t) for t in choice.get("topics") or []))
    return {"stars": stars, "topics": topics, "first": bool(choice.get("first"))}


def active(choice: dict[str, Any]) -> bool:
    return bool(choice["stars"] or choice["topics"] or choice["first"])


class Shelf:
    """The studies deck, seen through the player's choice. Made afresh for each question; notes are read once and kept."""

    def __init__(self, col, state) -> None:
        self.col, self.state = col, state
        self._notes: dict[int, tuple[int, int, str]] = {}  # note -> (when it was changed, stars, topic)
        self._fields: dict[tuple[int, str], tuple[int | None, bool, int | None]] = {}

    # the choice ------------------------------------------------------------------
    def choice(self, did: int) -> dict[str, Any]:
        return clean(self.state.settings.get("studies_filter", {}).get(str(did)))

    # what a card says about itself ---------------------------------------------------
    def _where(self, mid: int) -> tuple[int | None, bool, int | None]:
        """Which fields of a note type hold the stars and the topic: what the player said in Layout, else names and contents."""
        nt = self.col.models.get(mid)
        layout = self.state.settings.get("studies_layout", {}).get(nt["name"], {})
        key = (mid, repr(sorted(layout.items())) + str(nt["mod"]))
        if key in self._fields:
            return self._fields[key]
        names = [f["name"] for f in nt["flds"]]
        rows = [r.split("\x1f") for r in self.col.db.list("select flds from notes where mid = ? limit 400", mid)]
        stars = topic = None
        named = False
        best = 0.0
        for i, name in enumerate(names):
            values = [v for v in (text.plain(r[i]).strip() for r in rows if i < len(r)) if v]
            if not values:
                continue
            is_named = bool(PRIORITY_NAME.search(name)) or layout.get(name) == "badge"
            share = sum(1 for v in values if rate(v, is_named) is not None) / len(values)
            if share >= 0.6 and share + is_named > best:
                stars, named, best = i, is_named, share + is_named
            if topic is None and layout.get(name) != "question" and TOPIC_NAME.search(name) and 1 < len(set(values)) <= max(2, len(values) * 0.6):
                topic = i
        self._fields[key] = (stars, named, topic)
        return self._fields[key]

    def _read(self, ids: list[int], did: int) -> dict[int, tuple[int, str]]:
        """Every note of the deck: how many stars, which topic. Without a topic field its subdeck is the topic."""
        out: dict[int, tuple[int, str]] = {}
        base = self.col.decks.name(did) + "::"
        rows = self.col.db.all(f"select id, mod, did from (select n.id, n.mod, case when c.odid then c.odid else c.did end did from cards c join notes n on n.id = c.nid where c.did in {ids2str(ids)} or c.odid in {ids2str(ids)}) group by id")
        old = [nid for nid, mod, _ in rows if self._notes.get(nid, (None,))[0] != mod]
        if old:
            for nid, mid, mod, flds, tags in self.col.db.all(f"select id, mid, mod, flds, tags from notes where id in {ids2str(old)}"):
                stars, named, topic = self._where(mid)
                parts = flds.split("\x1f")
                rated = rate(text.plain(parts[stars]).strip(), named) if stars is not None else None
                self._notes[nid] = (mod, rate_tags(tags) if rated is None else rated, text.plain(parts[topic]).strip() if topic is not None else "")
        for nid, _mod, home in rows:
            _m, stars, topic = self._notes[nid]
            if not topic:
                name = self.col.decks.name(home)
                topic = name[len(base):].split("::")[0] if name.startswith(base) else ""
            out[nid] = (stars, topic)
        return out

    def about(self, did: int, nid: int) -> tuple[int, str]:
        """One card's stars (0: none given) and its topic ("" if the deck has none)."""
        ids = list(self.col.decks.deck_and_child_ids(did))
        return self._read(ids, did).get(nid, (0, ""))

    def stars_field(self, nt: dict[str, Any]) -> str:
        """The field that holds the stars, if they stand in one: the card shows them once, so the page leaves this one out."""
        i = self._where(nt["id"])[0]
        return nt["flds"][i]["name"] if i is not None else ""

    def topics(self, did: int, choice: dict[str, Any], answered: list[int]) -> list[dict[str, Any]]:
        """The topics on the shelf, for the place one studies in (D120): how many cards each has, how many of them are learned
        (past their learning steps, none of a note's cards still in them), and how many were answered today."""
        ids = list(self.col.decks.deck_and_child_ids(did))
        notes, want, where = self._read(ids, did), set(choice["topics"]), f"did in {ids2str(ids)} or odid in {ids2str(ids)}"
        learned = set(self.col.db.list(f"select nid from cards where {where} group by nid having min(type) = 2 and max(type) = 2"))
        today = Counter(self.col.db.list(f"select nid from cards where id in {ids2str(answered)}")) if answered else Counter()
        out: dict[str, dict[str, Any]] = {}
        for nid, (_stars, name) in notes.items():
            if want and name not in want:
                continue
            t = out.setdefault(name, {"name": name, "all": 0, "have": 0, "today": 0})
            t["all"] += 1
            t["have"] += nid in learned
            t["today"] += today.get(nid, 0)
        return [out[name] for name in sorted(out, key=natural)]

    def forget(self) -> None:
        """After Layout changes, a field may mean something else."""
        self._notes.clear()
        self._fields.clear()

    # Anki's daily limits -----------------------------------------------------------
    def _left(self, did: int, kind: str) -> int:
        """How many more new cards (or reviews) one deck may show today."""
        deck, today = self.col.decks.get(did), self.col.sched.today
        name = "newLimit" if kind == "new" else "reviewLimit"
        only = deck.get(name + "Today")
        limit = only["limit"] if isinstance(only, dict) and only.get("today") == today else deck.get(name)
        if limit is None:
            limit = self.col.decks.config_dict_for_deck_id(did)[kind]["perDay"]
        done = deck.get(kind + "Today") or [0, 0]
        return max(0, int(limit) - (int(done[1]) if done[0] == today else 0))

    def _allowed(self, did: int, ids: list[int], kind: str) -> dict[int, int]:
        """For each deck of the shelf, how many cards may still come from it today: its own limit and those above it."""
        own = {d: self._left(d, kind) for d in ids}
        out = {}
        for d in ids:
            left, name = own[d], self.col.decks.name(d)
            for up in ids:
                if name.startswith(self.col.decks.name(up) + "::"):
                    left = min(left, own[up])
            out[d] = left
        return out

    # today's cards -------------------------------------------------------------------
    def _today(self, did: int, choice: dict[str, Any]) -> dict[str, Any]:
        ids = list(self.col.decks.deck_and_child_ids(did))
        ids.sort(key=lambda d: natural(self.col.decks.name(d)))
        place, notes = {d: i for i, d in enumerate(ids)}, self._read(ids, did)
        today, now = self.col.sched.today, int(time.time())
        ahead = now + int(self.col.get_config("collapseTime", 1200))
        want, topics, first = set(choice["stars"]), set(choice["topics"]), choice["first"]

        def fits(nid: int) -> bool:
            s, t = notes[nid]
            return (not want or s in want) and (not topics or t in topics)

        def rank(nid: int) -> int:
            return -notes[nid][0] if first else 0

        learning, due, new = [], [], []
        for cid, nid, home, queue, d, ord_ in self.col.db.all(f"select id, nid, did, queue, due, ord from cards where did in {ids2str(ids)} and queue in (0, 1, 2, 3)"):
            if queue == 1:
                if d <= ahead:
                    learning.append((d, cid))
            elif queue == 0:
                new.append((rank(nid), place[home], d, ord_, cid, nid, home))
            elif d <= today:
                # the same order all day, but not the order the cards were made in
                due.append((not fits(nid), rank(nid), d, (cid * 2654435761 + today) % 2**32, cid, queue, home))
        room, reviews = self._allowed(did, ids, "new"), self._allowed(did, ids, "rev")
        due.sort()
        kept, used = [], dict.fromkeys(ids, 0)
        for row in due:
            if row[5] == 2:
                if used[row[6]] >= reviews[row[6]] or sum(used.values()) >= reviews[did]:
                    continue
                used[row[6]] += 1
            kept.append(row)
        learning.sort()
        new.sort()
        most = room[did]
        if not self.col.get_config("newCardsIgnoreReviewLimit", False):
            most = min(most, max(0, reviews[did] - sum(used.values())))  # Anki's own rule: reviews and new cards share the review limit
        chosen, taken = [], dict.fromkeys(ids, 0)
        for row in new:
            home = row[6]
            if fits(row[5]) and taken[home] < room[home] and len(chosen) < most:
                taken[home] += 1
                chosen.append(row)
        return {"now": now, "learning": learning, "due": kept, "new": chosen, "all_new": new, "notes": notes, "fits": fits}

    def counts(self, did: int, choice: dict[str, Any], day: dict[str, Any] | None = None) -> dict[str, int]:
        day = day or self._today(did, choice)
        steps = sum(1 for r in day["due"] if r[5] == 3)
        return {"new": len(day["new"]), "learning": len(day["learning"]) + steps, "review": len(day["due"]) - steps}

    def next(self, did: int, choice: dict[str, Any]) -> dict[str, Any]:
        """The next card, and whether it is only here because it is due (it lies outside the choice)."""
        day = self._today(did, choice)
        cid, outside = None, False
        if day["learning"] and day["learning"][0][0] <= day["now"]:
            cid = day["learning"][0][1]
        elif day["due"] and not day["due"][0][0]:
            cid = day["due"][0][4]
        elif day["new"]:
            cid = day["new"][0][4]
        elif day["due"]:
            cid, outside = day["due"][0][4], True
        elif day["learning"]:
            cid = day["learning"][0][1]
        return {"cid": cid, "outside": outside, "counts": self.counts(did, choice, day), "left": self._left_out(day)}

    @staticmethod
    def _left_out(day: dict[str, Any]) -> list[dict[str, int]]:
        """New cards the choice leaves for another day, by stars."""
        out: dict[int, int] = {}
        for row in day["all_new"]:
            if not day["fits"](row[5]):
                out[day["notes"][row[5]][0]] = out.get(day["notes"][row[5]][0], 0) + 1
        return [{"stars": s, "new": out[s]} for s in sorted(out, reverse=True)]

    def info(self, did: int) -> dict[str, Any]:
        """What Plan today offers. The stars count what the chosen topics hold, the topics what the chosen stars hold."""
        choice = self.choice(did)
        day = self._today(did, choice)
        notes, want, topics = day["notes"], set(choice["stars"]), set(choice["topics"])
        fresh: dict[int, int] = {}
        for row in day["all_new"]:
            fresh[row[5]] = fresh.get(row[5], 0) + 1
        stars: dict[int, list[int]] = {}
        names: dict[str, list[int]] = {}
        for nid, (s, t) in notes.items():
            a, b = stars.setdefault(s, [0, 0]), names.setdefault(t, [0, 0])
            if not topics or t in topics:
                a[0] += fresh.get(nid, 0)
                a[1] += 1
            if not want or s in want:
                b[0] += fresh.get(nid, 0)
                b[1] += 1
        return {
            **choice,
            "active": active(choice),
            "ranks": [{"stars": s, "new": stars[s][0], "all": stars[s][1]} for s in sorted(stars, reverse=True)] if set(stars) - {0} else [],
            "names": [{"name": t, "new": names[t][0], "all": names[t][1]} for t in sorted(names, key=natural)] if len(names) > 1 else [],
            "outside": sum(1 for r in day["due"] if r[0]),
            "left": self._left_out(day),
        }

    # filtered decks made in Anki --------------------------------------------------------
    def away(self, did: int) -> list[dict[str, Any]]:
        """Cards of this deck that sit in a filtered deck, where the shelf can't see them."""
        ids = ids2str(self.col.decks.deck_and_child_ids(did))
        return [{"did": d, "name": self.col.decks.name(d), "cards": n} for d, n in self.col.db.all(f"select did, count() from cards where odid in {ids} group by did")]

    def home_of(self, did: int) -> int | None:
        """The deck a filtered deck draws from: the one its search names, or else the nearest one above every card it holds or
        would find. Never just the chapter its last cards happen to come from, or the other chapters would be out of sight."""
        homes = set(self.col.db.list("select distinct odid from cards where did = ? and odid", did))
        named = []
        for term in self.col.decks.get(did).get("terms") or []:
            search = term[0] if term else ""
            m = re.search(r'(?<![-\w])"?deck:"?([^"()]+?)"?(?=\s|\)|"|$)', search)
            quoted = re.search(r'"deck:([^"]+)"|deck:"([^"]+)"', search)
            if m or quoted:
                named.append(next(g for g in (quoted.groups() if quoted else m.groups()) if g))
            try:
                found = self.col.find_cards(search) if search.strip() else []
            except Exception:  # a search Anki no longer understands: go by the cards that are there
                found = []
            homes |= set(self.col.db.list(f"select distinct case when odid then odid else did end from cards where id in {ids2str(found)}"))
        names = [n for n in (self.col.decks.name_if_exists(h) for h in homes) if n]
        above = lambda deck: all(n == deck or n.startswith(deck + "::") for n in names)  # noqa: E731
        for name in named:
            target = name.strip().rstrip("*").rstrip(":")
            known = [d for d in self.col.decks.all_names_and_ids(include_filtered=False) if d.name.lower() == target.lower() or ("*" in name and d.name.lower().startswith(target.lower()))]
            for d in sorted(known, key=lambda d: len(d.name)):
                if above(d.name):
                    return d.id
        shared = []
        for parts in zip(*(n.split("::") for n in names)):
            if len(set(parts)) > 1:
                break
            shared.append(parts[0])
        return self.col.decks.id_for_name("::".join(shared)) if shared else None

    def bring_home(self, dids: list[int]) -> int:
        """Anki's own Empty, for each filtered deck: its cards go back to their deck as they are, and can be undone in Anki."""
        n = 0
        for did in dids:
            n += self.col.db.scalar("select count() from cards where did = ?", did) or 0
            self.col.sched.empty_filtered_deck(did)
        return n
