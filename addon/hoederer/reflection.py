"""Reflection (D98): every word of the language deck and every card of the medic's shelf as a lamp in a place.

Reads the collection and never writes to it. What it keeps in the save is only where each place lies on the water, so that
a place the player has learned to find never moves.

A word belongs to the rarest part of its kanji that at least four kanji of the deck share and that a learner would know by
sight; words without kanji go by the sound they begin with. A shelf card belongs to its topic: the topic field on its
front, else its subdeck, else a tag. The page works out the light from Anki's own numbers (js/reflection.js).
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
SMALLEST, LARGEST = 4, 70  # cards in a topic's place
TOPIC_ROOM = 1.9  # a topic's name lies in front of its lights
QUESTION_CHARS = 110

# parts a learner knows by sight although they are not words themselves
KNOWN = set("宀广疒艹艸竹罒网彳亻言糸金門雨頁食車貝辶廴尸戸刀力又攵女子寸巾弓心手日月木止歩水火牛犬王玉田目石示禾穴立米羊耳肉自舌色虫血行衣見角足身里阜隹青非音馬魚鳥口土大夕小山川工己干")
ROWS = {"あ": "あいうえおぁぃぅぇぉ", "か": "かきくけこがぎぐげご", "さ": "さしすせそざじずぜぞ", "た": "たちつてとだぢづでどっ", "な": "なにぬねの",
        "は": "はひふへほばびぶべぼぱぴぷぺぽ", "ま": "まみむめも", "や": "やゆよゃゅょ", "ら": "らりるれろ", "わ": "わをんゔ"}
ROW_OF = {k: row for row, kana in ROWS.items() for k in kana}
REST = "他"  # words that share no part with others
KINDS = ["hall", "office", "hall", "station", "office", "hall", "station", "hall", "office"]
QUIET_TAGS = re.compile(r"^(leech|marked|siege(::|$))", re.I)
CLOZE_RE = re.compile(r"\{\{c(\d+)::(.*?)(?:::(.*?))?\}\}", re.S)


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


def lay_out(sizes: dict[str, int], kept: dict[str, Any], seed: int, room: float = 0.10) -> dict[str, dict[str, Any]]:
    """A spot on the water for every place. Known places stay where they are, unless one has grown into a larger one; new
    ones are packed around them, the largest near the middle but never in rows. room: what is left free between two."""
    rand = random.Random(seed)
    span = 2 * max((radius(n) for n in sizes.values()), default=1.0) + room  # nothing farther apart than this can touch
    taken: dict[tuple[int, int], list[tuple[float, float, float]]] = {}

    def fits(x: float, z: float, r: float, slack: float = 1.0) -> bool:
        cx, cz = math.floor(x / span), math.floor(z / span)
        return all((x - tx) ** 2 + (z - tz) ** 2 > ((r + tr + room) * slack) ** 2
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
    """Field text for a door: no tags, formulas as they are written, a picture named as one."""
    value = re.sub(r"(?i)<(br|/p|/div|/li)[^>]*>", " ", raw or "")
    return text.plain(value) or ("a picture" if "<img" in (raw or "").lower() else "")


class Reflection:
    def __init__(self, engine) -> None:
        self.engine, self.col, self.state = engine, engine.col, engine.state
        self._parts: dict[str, tuple[int, str]] | None = None
        self._cache: dict[str, tuple[Any, Any]] = {}

    # what is remembered --------------------------------------------------------

    def _memo(self) -> dict[str, Any]:
        memo = self.state.data.setdefault("reflection", {})
        memo.setdefault("spots", {})
        memo.setdefault("shelf_decks", {})
        return memo

    def _settle(self, region: str, sizes: dict[str, int], kinds: dict[str, str] | None, seed: int) -> dict[str, dict[str, Any]]:
        """Positions for a region's places, remembered once given."""
        memo = self._memo()
        kept = memo["spots"].setdefault(region, {})
        spots = lay_out(sizes, kept, seed, 0.10 if region == "words" else TOPIC_ROOM)
        changed = False
        for key, spot in spots.items():
            old = kept.get(key)
            if old and (old["x"], old["z"]) == (spot["x"], spot["z"]):
                continue
            if kinds:
                spot["kind"] = (old or {}).get("kind") or kinds[key]
            kept[key], changed = spot, True
        if changed:
            self.state.save()
        return kept

    # decks -----------------------------------------------------------------------

    def _ids(self, name: str | None) -> list[int]:
        did = self.col.decks.id_for_name(name) if name else None
        return list(self.col.decks.deck_and_child_ids(did)) if did else []

    def shelf_decks(self) -> list[int]:
        """The decks the medic's shelf draws from. A filtered deck only borrows cards, so its cards' own decks are
        remembered; otherwise a topic would leave the water whenever none of it is gathered."""
        name = self.engine.studies_deck_name()
        if not name:
            return []
        words = set(self._ids(self.engine.deck_name()))
        if not self.engine.is_filtered(name):
            return [d for d in self._ids(name) if d not in words]
        memo = self._memo()
        did = self.col.decks.id_for_name(name)
        homes = set(self.col.db.list("select distinct odid from cards where did = ? and odid != 0", did)) - words
        known = {int(d) for d in memo["shelf_decks"].get(str(did), []) if self.col.decks.name_if_exists(int(d))}
        if homes - known:
            memo["shelf_decks"][str(did)] = sorted(known | homes)
            self.state.save()
        return sorted((known | homes) - words)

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
        """(nid, mid, flds, tags, ord, did, queue, light columns...) of every card in these decks."""
        if not dids:
            return []
        where = ",".join(str(int(d)) for d in dids)
        return self.col.db.all(
            "select n.id, n.mid, c.ord, case when c.odid then c.odid else c.did end, c.queue, n.tags,"
            " c.id, c.type, c.due, c.odue, c.odid, c.ivl, c.data"
            f" from cards c join notes n on n.id = c.nid where c.did in ({where}) or c.odid in ({where}) order by n.id, c.ord")

    def _stamp(self, dids: list[int], *more: Any) -> tuple:
        """Changes when a note of these decks is added, removed or edited."""
        where = ",".join(str(int(d)) for d in dids) or "0"
        return (tuple(dids), *more, *self.col.db.first(
            f"select count(), coalesce(max(n.mod), 0), coalesce(sum(n.id % 9973), 0) from notes n where n.id in (select nid from cards where did in ({where}) or odid in ({where}))"))

    def _fields(self, nids: list[int]) -> dict[int, str]:
        from anki.utils import ids2str
        return dict(self.col.db.all(f"select id, flds from notes where id in {ids2str(nids)}")) if nids else {}

    # the words ------------------------------------------------------------------------

    def _words(self, dids: list[int]) -> dict[int, dict[str, Any]]:
        """Every note of the language deck: its word, and the place it belongs to."""
        overrides = self.state.settings.get("field_overrides", {})
        stamp = self._stamp(dids, json.dumps(overrides, sort_keys=True))
        if self._cache.get("words", (None,))[0] == stamp:
            return self._cache["words"][1]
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
        self._cache["words"] = (stamp, out)
        return out

    def _word_region(self, at: Moment) -> dict[str, Any] | None:
        dids = self._ids(self.engine.deck_name())
        words = self._words(dids)
        if not words:
            return None
        sizes = collections.Counter(w["place"] for w in words.values())
        # the order of first appearance decides ties, so sort by the first word of each place
        first: dict[str, int] = {}
        for w in words.values():
            first[w["place"]] = min(first.get(w["place"], 1 << 30), w["at"])
        ranked = sorted(sizes, key=lambda k: (-sizes[k], first[k]))
        kinds = {k: "station" if k.startswith("~") else KINDS[j % len(KINDS)] for j, k in enumerate(ranked)}
        spots = self._settle("words", {k: sizes[k] for k in ranked}, kinds, 11)
        last = self._last_answers(dids)
        lamps: dict[str, list] = {k: [] for k in ranked}
        best: dict[int, list] = {}
        for nid, _mid, _ord, _did, queue, tags, *row in self._rows(dids):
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
        return {"key": "words", "deck": self.engine.deck_name(), "places": places} if places else None

    # the medic's shelf ------------------------------------------------------------------

    def _roles(self, mid: int, ordinal: int, notes: list[str]) -> tuple[str | None, str | None]:
        """(question field, topic field) of a note type, by the same rules the shelf itself uses (engine.prompt_parts)."""
        nt = self.col.models.get(mid)
        if not nt:
            return None, None
        names = [f["name"] for f in nt["flds"]]
        tmpls = nt["tmpls"]
        tmpl = tmpls[ordinal] if nt.get("type") != 1 and ordinal < len(tmpls) else tmpls[0]
        shown = [f for f in self.engine.template_fields(tmpl["qfmt"]) if f in names]
        shown = shown or names[:1]
        asked: collections.Counter = collections.Counter()
        labels: collections.Counter = collections.Counter()
        for flds in notes[:7]:
            values = dict(zip(names, flds.split("\x1f")))
            if nt.get("type") == 1:
                cloze = next((f for f in shown if CLOZE_RE.search(values.get(f, ""))), None)
                if cloze:
                    asked[cloze] += 2
            for part in self.engine.prompt_parts(nt, {f: values.get(f, "") for f in shown}):
                if part["role"] == "question":
                    asked[part["field"]] += 1
                elif part["role"] == "label":
                    labels[part["field"]] += 1
        question = asked.most_common(1)[0][0] if asked else shown[0]
        for field, _ in sorted(labels.items(), key=lambda fc: shown.index(fc[0])):
            ratio, count = self.engine._distinct_ratio(mid, names.index(field))
            if field != question and count >= 8 and ratio < 0.35:
                return question, field
        return question, None

    def _topics(self, dids: list[int]) -> dict[int, dict[str, Any]]:
        """Every card of the shelf: its question, and the place its topic has."""
        layout = self.state.settings.get("studies_layout", {})
        stamp = self._stamp(dids, json.dumps(layout, sort_keys=True), self.engine.studies_deck_name())
        if self._cache.get("shelf", (None,))[0] == stamp:
            return self._cache["shelf"][1]
        rows = self._rows(dids)
        flds = self._fields(sorted({r[0] for r in rows}))
        by_type: dict[tuple[int, int], list[str]] = {}
        for nid, mid, ordinal, *_ in rows:
            by_type.setdefault((mid, ordinal), []).append(flds[nid])
        roles, names = {}, {}
        for (mid, ordinal), notes in by_type.items():
            roles[mid, ordinal] = self._roles(mid, ordinal, notes)
            names[mid] = [f["name"] for f in (self.col.models.get(mid) or {"flds": []})["flds"]]
        decks = {d: (self.col.decks.name_if_exists(d) or "").split("::")[-1] for d in dids}
        tag_count = collections.Counter(t for _, _, _, _, _, tags, *_ in rows for t in tags.split() if not QUIET_TAGS.match(t))
        useful = {t for t, n in tag_count.items() if SMALLEST <= n <= 0.7 * len(rows)}
        many_decks = len({r[3] for r in rows}) > 1
        cards = []
        for nid, mid, ordinal, did, _queue, tags, cid, *_ in rows:
            values = dict(zip(names[mid], flds[nid].split("\x1f")))
            question, topic = roles[mid, ordinal]
            raw = values.get(question or "", "")
            raw = CLOZE_RE.sub(lambda m: f"[{m.group(3) or '…'}]" if int(m.group(1)) == ordinal + 1 else m.group(2), raw)  # noqa: B023
            title = readable(values.get(topic, "")) if topic else ""
            if not title and many_decks:
                title = decks.get(did, "")
            if not title:
                own = [t for t in tags.split() if t in useful]
                title = max(own, key=lambda t: (t.count("::"), tag_count[t])).split("::")[-1].replace("_", " ") if own else ""
            cards.append((cid, short(readable(raw), QUESTION_CHARS), short(title or decks.get(did, "") or "The shelf", 60)))
        groups: dict[str, list[int]] = {}
        for i, (_cid, _q, title) in enumerate(cards):
            groups.setdefault(title.casefold(), []).append(i)
        rest = [k for k, m in groups.items() if len(m) < SMALLEST]
        if len(rest) > 1 or (rest and len(groups) > 1):
            loose = sorted(i for k in rest for i in groups.pop(k))
            groups["~rest"] = loose
        out = {}
        for key, members in groups.items():
            title = "Everything else" if key == "~rest" else cards[members[0]][2]
            pieces = math.ceil(len(members) / LARGEST)
            for n in range(pieces):
                chunk = members[n * LARGEST:(n + 1) * LARGEST]
                name = f"{title} {n + 1}" if pieces > 1 else title
                for i in chunk:
                    out[cards[i][0]] = {"place": key if n == 0 else f"{key}#{n + 1}", "title": name, "topic": title, "question": cards[i][1]}
        self._cache["shelf"] = (stamp, out)
        return out

    def _shelf_region(self, at: Moment) -> dict[str, Any] | None:
        dids, at = self.shelf_decks(), at._replace(counting=False)
        cards = self._topics(dids) if dids else {}
        if not cards:
            return None
        sizes = collections.Counter(c["place"] for c in cards.values())
        ranked = sorted(sizes, key=lambda k: (-sizes[k], k))
        spots = self._settle("shelf", {k: sizes[k] for k in ranked}, None, 23)
        last = self._last_answers(dids)
        lamps: dict[str, list] = {}
        titles = {}
        for _nid, _mid, _ord, _did, queue, tags, *row in self._rows(dids):
            card = cards.get(row[0])
            if not card or queue == -1:
                continue
            titles[card["place"]] = card["title"]
            lamps.setdefault(card["place"], []).append([row[0], card["question"], "", "", *self._light(tuple(row), tags, at, last)])
        places = [{"key": k, "title": titles[k], "kana": False, "r": round(radius(sizes[k]), 2), "x": spots[k]["x"], "z": spots[k]["z"], "kind": "library", "words": lamps[k]}
                  for k in ranked if k in lamps]
        return {"key": "shelf", "deck": self.engine.studies_deck_name(), "places": places} if places else None

    # what the page asks for ------------------------------------------------------------

    def payload(self) -> dict[str, Any]:
        at = self._moment()
        regions = [r for r in (self._word_region(at), self._shelf_region(at)) if r]
        return {"regions": regions, "day": self.engine.today()}

    def light(self, cid: int) -> dict[str, Any] | None:
        """The light of a card's lamp as it is now: sent along with every answer, so it changes without asking again."""
        home = self.col.db.first("select nid, did, odid from cards where id = ?", cid)
        if not home:
            return None
        nid, did, odid = home
        words = set(self._ids(self.engine.deck_name()))
        shelf = not (did in words or odid in words)
        rows = self.col.db.all("select n.tags, c.queue, c.did, c.id, c.type, c.due, c.odue, c.odid, c.ivl, c.data from cards c join notes n on n.id = c.nid where c.nid = ?", nid)
        at, best = self._moment()._replace(**({"counting": False} if shelf else {})), None
        for tags, queue, own, *row in rows:  # a word with several cards has one lamp
            if row[0] != cid and (shelf or queue == -1 or not (own in words or row[4] in words)):
                continue
            last = {}
            if not self.col.get_config("fsrs"):
                when = self.col.db.scalar("select max(id) from revlog where cid = ? and ease > 0", row[0])
                last = {row[0]: when / 1000} if when else {}
            light = self._light(tuple(row), tags, at, last)
            if best is None or worse(light, best):
                best = light
        return {"region": "shelf" if shelf else "words", "id": cid if shelf else nid, "light": best}

    def lit(self) -> dict[str, int]:
        """How many words of the language deck have their lamp on, for the bowl on the war table."""
        dids = self._ids(self.engine.deck_name())
        at, last, best = self._moment(), self._last_answers(dids), {}
        for nid, _mid, _ord, _did, queue, tags, *row in self._rows(dids):
            if queue != -1:
                light = self._light(tuple(row), tags, at, last)
                if nid not in best or worse(light, best[nid]):
                    best[nid] = light
        met = [b for b in best.values() if b[0] != "n"]
        return {"lit": sum(b[0] == "h" and recall(*b[1:]) > STEADY for b in met), "met": len(met), "day": self.engine.today()}

    def card(self, cid: int) -> dict[str, Any]:
        """The whole question and answer of a shelf card, for the player standing at its door."""
        try:
            card = self.col.get_card(cid)
        except Exception:  # deleted since the water was drawn
            return {"question": "", "answer": ""}
        payload = self.engine.studies_payload(card)
        question = "<br>".join(p["html"] for p in payload["prompt_parts"] if p["role"] == "question") or payload["prompt"]
        return {"question": question, "answer": payload["answer"]}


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
