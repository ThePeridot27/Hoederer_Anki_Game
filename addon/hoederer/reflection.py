"""Reflection (D98, D100): every word of the kanji deck as a lamp in a place.

Reads the collection and never writes to it. What it keeps in the save is only where each place lies on the water, so that
a place the player has learned to find never moves.

A word belongs to the rarest part of its kanji that at least four kanji of the deck share and that a learner would know by
sight; words without kanji go by the sound they begin with. The page works out the light from Anki's own numbers
(js/reflection.js).
"""

from __future__ import annotations

import collections
import json
import math
import os
import random
import re
import time
from typing import Any, NamedTuple

from . import text

CONTENT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "content")
SIEGE_TAG = "siege::lost"
FORGETTING = 0.9  # an interval is the time until this chance of recall: Anki's definition of stability
PLAIN_DECAY = 0.5  # the curve for cards without FSRS numbers
STEADY = 0.8235  # recall above which a lamp counts as lit (js/reflection.js: strength over .3)
SHARED_BY = 4  # kanji that must share a part for it to name a place
SMALLEST = 4  # words in a place
ROOM = 0.10  # what is left free between two places

# parts a learner knows by sight although they are not words themselves
KNOWN = set("宀广疒艹艸竹罒网彳亻言糸金門雨頁食車貝辶廴尸戸刀力又攵女子寸巾弓心手日月木止歩水火牛犬王玉田目石示禾穴立米羊耳肉自舌色虫血行衣見角足身里阜隹青非音馬魚鳥口土大夕小山川工己干")
ROWS = {"あ": "あいうえおぁぃぅぇぉ", "か": "かきくけこがぎぐげご", "さ": "さしすせそざじずぜぞ", "た": "たちつてとだぢづでどっ", "な": "なにぬねの",
        "は": "はひふへほばびぶべぼぱぴぷぺぽ", "ま": "まみむめも", "や": "やゆよゃゅょ", "ら": "らりるれろ", "わ": "わをんゔ"}
ROW_OF = {k: row for row, kana in ROWS.items() for k in kana}
REST = "他"  # words that share no part with others
KINDS = ["hall", "office", "hall", "station", "office", "hall", "station", "hall", "office"]


def is_kanji(c: str) -> bool:
    return "\u4e00" <= c <= "\u9fff"


def load_parts() -> dict[str, tuple[int, str]]:
    """kanji -> (strokes, parts), from KanjiVG (tools/kanji_parts.py)."""
    out = {}
    with open(os.path.join(CONTENT, "kanji_parts.tsv"), encoding="utf-8") as f:
        for line in f:
            if not line.startswith("#"):
                c, strokes, parts = line.rstrip("\n").split("\t")
                out[c] = (int(strokes), parts)
    return out


def row_of(reading: str) -> str:
    first = reading[:1]
    if "ァ" <= first <= "ヴ":
        first = chr(ord(first) - 0x60)
    return ROW_OF.get(first, "わ")


def families(words: list[tuple[str, str]], parts: dict[str, tuple[int, str]]) -> dict[str, list[int]]:
    """Sorts (word, reading) pairs into families: part or "~row" or REST -> indexes, in the order given."""
    kanji = sorted({c for w, _ in words for c in w if is_kanji(c)})
    known = KNOWN | set(kanji)
    made_of = {c: {c} | {p for p in parts.get(c, (0, ""))[1] if p in known} for c in kanji}
    count = collections.Counter(p for c in kanji for p in made_of[c])
    strokes = {c: parts[c][0] for c in kanji if c in parts}
    best = {}
    for c in kanji:
        shared = [p for p in made_of[c] if count[p] >= SHARED_BY]
        best[c] = min(shared, key=lambda p: (count[p], -strokes.get(p, 0), p)) if shared else None
    out: dict[str, list[int]] = {}
    for i, (word, reading) in enumerate(words):
        own = [c for c in word if is_kanji(c)]
        if not own:
            key = "~" + row_of(reading or word)
        else:
            shared = [best[c] for c in own if best[c]]
            key = min(shared, key=lambda p: (count[p], p)) if shared else REST
        out.setdefault(key, []).append(i)
    for key in list(out):
        if len(out[key]) < SMALLEST and not key.startswith("~") and key != REST:
            out.setdefault(REST, []).extend(out.pop(key))
    for members in out.values():
        members.sort()
    return out


def radius(count: int) -> float:
    return 0.40 * math.sqrt(count) + 0.55


def lay_out(sizes: dict[str, int], kept: dict[str, Any], seed: int) -> dict[str, dict[str, Any]]:
    """A spot on the water for every place. Known places stay where they are, unless one has grown into a larger one; new
    ones are packed around them, the largest near the middle but never in rows."""
    rand = random.Random(seed)
    span = 2 * max((radius(n) for n in sizes.values()), default=1.0) + ROOM  # nothing farther apart than this can touch
    taken: dict[tuple[int, int], list[tuple[float, float, float]]] = {}

    def fits(x: float, z: float, r: float, slack: float = 1.0) -> bool:
        cx, cz = math.floor(x / span), math.floor(z / span)
        return all((x - tx) ** 2 + (z - tz) ** 2 > ((r + tr + ROOM) * slack) ** 2
                   for gx in (cx - 1, cx, cx + 1) for gz in (cz - 1, cz, cz + 1) for tx, tz, tr in taken.get((gx, gz), ()))

    def put(x: float, z: float, r: float) -> None:
        taken.setdefault((math.floor(x / span), math.floor(z / span)), []).append((x, z, r))

    spots = {}
    for key in sorted((k for k in sizes if k in kept), key=lambda k: -sizes[k]):
        if fits(kept[key]["x"], kept[key]["z"], radius(sizes[key]), 0.88):
            spots[key] = dict(kept[key])
            put(spots[key]["x"], spots[key]["z"], radius(sizes[key]))
    for key, r in sorted(((k, radius(n)) for k, n in sizes.items() if k not in spots), key=lambda kr: -kr[1] + rand.uniform(-0.9, 0.9)):
        angle, dist = rand.uniform(0, 6.28), 0.0
        while not fits(1.50 * dist * math.cos(angle), dist * math.sin(angle), r):
            angle += 0.31
            dist += 0.035
        spots[key] = {"x": round(1.50 * dist * math.cos(angle), 2), "z": round(dist * math.sin(angle), 2)}
        put(spots[key]["x"], spots[key]["z"], r)
    return spots


class Moment(NamedTuple):
    """What the light of every card is measured against."""
    now: float
    counting: bool  # the Siege still has words to count
    since: float  # when the game began: what was due before that and never answered since is "not counted yet"
    slipped: frozenset  # cards whose last answer, within a day, was Again


def short(value: str, limit: int) -> str:
    value = value.strip()
    if len(value) <= limit:
        return value
    cut = value[:limit].rstrip()
    space = cut.rfind(" ")
    return (cut[:space] if space > limit * 0.6 else cut).rstrip(" ,;:.") + "…"


def readable(raw: str) -> str:
    """Field text for a panel: no tags, formulas as they are written, a picture named as one."""
    value = re.sub(r"(?i)<(br|/p|/div|/li)[^>]*>", " ", raw or "")
    return text.plain(value) or ("a picture" if "<img" in (raw or "").lower() else "")


class Reflection:
    def __init__(self, engine) -> None:
        self.engine, self.col, self.state = engine, engine.col, engine.state
        self._parts: dict[str, tuple[int, str]] | None = None
        self._cache: tuple[Any, dict[int, dict[str, Any]]] = (None, {})  # (what the deck was like, its words)

    # what is remembered --------------------------------------------------------

    def _settle(self, sizes: dict[str, int], kinds: dict[str, str]) -> dict[str, dict[str, Any]]:
        """Where every place lies and what kind it is, remembered once given."""
        kept = self.state.data.setdefault("reflection", {}).setdefault("spots", {}).setdefault("words", {})
        spots = lay_out(sizes, kept, 11)
        changed = False
        for key, spot in spots.items():
            old = kept.get(key)
            if old and (old["x"], old["z"]) == (spot["x"], spot["z"]):
                continue
            spot["kind"] = (old or {}).get("kind") or kinds[key]
            kept[key], changed = spot, True
        if changed:
            self.state.save()
        return kept

    def _deck_ids(self) -> list[int]:
        name = self.engine.deck_name()
        did = self.col.decks.id_for_name(name) if name else None
        return list(self.col.decks.deck_and_child_ids(did)) if did else []

    # the light of one card ----------------------------------------------------------

    def _light(self, row: tuple, tags: str, at: Moment, last: dict[int, float] | None = None) -> list:
        """[state, stability, days since the last answer, decay] of a card.
        n not met, l lost in the Siege, u waiting to be counted, c being learned (a candle), h held."""
        cid, ctype, due, odue, odid, ivl, data = row
        if ctype == 0:
            return ["l" if f" {SIEGE_TAG} " in tags else "n", 0, 0, 0]
        try:
            info = json.loads(data) if data else {}
        except ValueError:
            info = {}
        today = self.engine.today()
        when = info.get("lrt") or (last or {}).get(cid)
        if odid and odue:
            due = odue
        if when:
            ago = max(0.0, (at.now - float(when)) / 86400)
        else:
            ago = float(max(0, today - (due - ivl))) if ctype == 2 else 0.0
        s = info.get("s")
        stab, decay = (float(s), float(info.get("decay") or 0.5)) if s else (float(max(1, ivl)), PLAIN_DECAY)
        if ctype != 2 or cid in at.slipped:  # without relearning steps a missed card stays a review card, but it was missed
            state = "c"
        elif at.counting and due <= today and at.now - ago * 86400 < at.since:
            state = "u"
        else:
            state = "h"
        return [state, round(max(0.05, stab), 2), round(ago, 2), round(decay, 4)]

    def _moment(self) -> Moment:
        now, siege = time.time(), self.state.data["siege"]
        counting = self.state.data.get("phase") == "siege" and siege.get("broken_day") is None
        newest = dict(self.col.db.all("select cid, ease from revlog where id > ? and ease > 0 order by id", int((now - 86400) * 1000)))
        return Moment(now, counting, float(self.state.data.get("created") or 0), frozenset(c for c, ease in newest.items() if ease == 1))

    def _last_answers(self, dids: list[int]) -> dict[int, float]:
        """When each card was last answered (FSRS keeps this on the card; without it, the review log knows)."""
        if not dids or self.col.get_config("fsrs"):
            return {}
        where = ",".join(str(int(d)) for d in dids)
        return {c: t / 1000 for c, t in self.col.db.all(
            f"select r.cid, max(r.id) from revlog r join cards c on c.id = r.cid where (c.did in ({where}) or c.odid in ({where})) and r.ease > 0 group by r.cid")}

    def _rows(self, dids: list[int]) -> list[tuple]:
        """(nid, queue, tags, light columns...) of every card in these decks."""
        if not dids:
            return []
        where = ",".join(str(int(d)) for d in dids)
        return self.col.db.all(
            "select n.id, c.queue, n.tags, c.id, c.type, c.due, c.odue, c.odid, c.ivl, c.data"
            f" from cards c join notes n on n.id = c.nid where c.did in ({where}) or c.odid in ({where}) order by n.id, c.ord")

    def _stamp(self, dids: list[int], *more: Any) -> tuple:
        """Changes when a note of these decks is added, removed or edited."""
        where = ",".join(str(int(d)) for d in dids) or "0"
        return (tuple(dids), *more, *self.col.db.first(
            f"select count(), coalesce(max(n.mod), 0), coalesce(sum(n.id % 9973), 0) from notes n where n.id in (select nid from cards where did in ({where}) or odid in ({where}))"))

    # the words ------------------------------------------------------------------------

    def _words(self, dids: list[int]) -> dict[int, dict[str, Any]]:
        """Every note of the language deck: its word, and the place it belongs to."""
        overrides = self.state.settings.get("field_overrides", {})
        stamp = self._stamp(dids, json.dumps(overrides, sort_keys=True))
        if self._cache[0] == stamp:
            return self._cache[1]
        from . import fields as fieldmap
        where: dict[int, dict[str, int]] = {}
        notes = self.col.db.all(
            "select n.id, n.mid, n.flds from notes n where n.id in (select nid from cards where did in ({0}) or odid in ({0})) order by n.id".format(
                ",".join(str(int(d)) for d in dids) or "0"))
        found = []
        for nid, mid, flds in notes:
            if mid not in where:
                nt = self.col.models.get(mid)
                names = [f["name"] for f in nt["flds"]] if nt else []
                _, mapping = fieldmap.detect(names)
                mapping.update({r: f for r, f in overrides.get(nt["name"] if nt else "", {}).items() if f in names})
                where[mid] = {r: names.index(f) for r, f in mapping.items() if f in names}
            values, at = flds.split("\x1f"), where[mid]
            get = lambda role: values[at[role]] if role in at and at[role] < len(values) else ""  # noqa: E731,B023
            word = text.plain(get("word"))
            if not word:
                continue
            readings = text.split_readings(get("reading"))
            try:
                order = float(text.plain(get("order")))
            except ValueError:
                order = float("inf")
            found.append((order, nid, word, readings[0] if readings else "", short(readable(get("meaning")), 80)))
        found.sort(key=lambda f: (f[0], f[1]))
        if self._parts is None:
            self._parts = load_parts()
        groups = families([(f[2], f[3]) for f in found], self._parts)
        out = {}
        for key, members in groups.items():
            for i in members:
                _, nid, word, reading, meaning = found[i]
                out[nid] = {"place": key, "at": i, "word": word, "reading": reading, "meaning": meaning}
        self._cache = (stamp, out)
        return out

    def _places(self, at: Moment) -> list[dict[str, Any]]:
        dids = self._deck_ids()
        words = self._words(dids)
        sizes = collections.Counter(w["place"] for w in words.values())
        # the order of first appearance decides ties, so sort by the first word of each place
        first: dict[str, int] = {}
        for w in words.values():
            first[w["place"]] = min(first.get(w["place"], 1 << 30), w["at"])
        ranked = sorted(sizes, key=lambda k: (-sizes[k], first[k]))
        kinds = {k: "station" if k.startswith("~") else KINDS[j % len(KINDS)] for j, k in enumerate(ranked)}
        spots = self._settle({k: sizes[k] for k in ranked}, kinds)
        last = self._last_answers(dids)
        lamps: dict[str, list] = {k: [] for k in ranked}
        best: dict[int, list] = {}
        for nid, queue, tags, *row in self._rows(dids):
            if nid not in words or queue == -1:
                continue
            light = self._light(tuple(row), tags, at, last)
            if nid not in best or worse(light, best[nid]):  # a word with several cards is as sure as its least sure card
                best[nid] = light
        for nid in sorted(best, key=lambda n: words[n]["at"]):
            w = words[nid]
            lamps[w["place"]].append([nid, w["word"], w["reading"], w["meaning"], *best[nid]])
        places = []
        for key in ranked:
            if lamps[key]:
                places.append({"key": key, "title": key.lstrip("~"), "kana": key.startswith("~"), "r": round(radius(sizes[key]), 2),
                               "x": spots[key]["x"], "z": spots[key]["z"], "kind": spots[key].get("kind", kinds[key]), "words": lamps[key]})
        return places

    # what the page asks for ------------------------------------------------------------

    def payload(self) -> dict[str, Any]:
        return {"places": self._places(self._moment()), "day": self.engine.today()}

    def light(self, cid: int) -> dict[str, Any] | None:
        """The light of a word's lamp as it is now: sent along with every answer, so it changes without asking again."""
        home = self.col.db.first("select nid, did, odid from cards where id = ?", cid)
        if not home:
            return None
        nid, did, odid = home
        words = set(self._deck_ids())
        if did not in words and odid not in words:  # a Siege can go on over another deck
            return None
        rows = self.col.db.all("select n.tags, c.queue, c.did, c.id, c.type, c.due, c.odue, c.odid, c.ivl, c.data from cards c join notes n on n.id = c.nid where c.nid = ?", nid)
        at, best = self._moment(), None
        for tags, queue, own, *row in rows:  # a word with several cards has one lamp
            if row[0] != cid and (queue == -1 or not (own in words or row[4] in words)):
                continue
            last = {}
            if not self.col.get_config("fsrs"):
                when = self.col.db.scalar("select max(id) from revlog where cid = ? and ease > 0", row[0])
                last = {row[0]: when / 1000} if when else {}
            light = self._light(tuple(row), tags, at, last)
            if best is None or worse(light, best):
                best = light
        return {"id": nid, "light": best}

    def lit(self) -> dict[str, int]:
        """How many words of the kanji deck have their lamp on, for the bowl on the war table."""
        dids = self._deck_ids()
        at, last, best = self._moment(), self._last_answers(dids), {}
        for nid, queue, tags, *row in self._rows(dids):
            if queue != -1:
                light = self._light(tuple(row), tags, at, last)
                if nid not in best or worse(light, best[nid]):
                    best[nid] = light
        met = [b for b in best.values() if b[0] != "n"]
        return {"lit": sum(b[0] == "h" and recall(*b[1:]) > STEADY for b in met), "met": len(met), "day": self.engine.today()}

def recall(stability: float, ago: float, decay: float) -> float:
    """Anki's forgetting curve: the chance a card is still there after `ago` days."""
    factor = FORGETTING ** (-1 / decay) - 1
    return (1 + factor * ago / stability) ** -decay


def worse(a: list, b: list) -> bool:
    """Whether light a says less than light b. An unmet card says nothing about a word that is met through another."""
    rank = {"l": 0, "u": 1, "c": 2, "h": 3, "n": 9}
    if a[0] != b[0] or a[0] != "h":
        return rank[a[0]] < rank[b[0]]
    return recall(*a[1:]) < recall(*b[1:])
