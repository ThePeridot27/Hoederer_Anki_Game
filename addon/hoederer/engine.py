"""Scheduler bridge: everything the game does to the Anki collection.

Imports only `anki` (no GUI), so the test suite can drive it against a real
collection. The rules in the project bible apply here:

- Anki's FSRS scheduler decides when cards are due. The game only shows the
  queue and passes back Again or Good. With stars or topics chosen on the shelf
  it picks among what Anki has for today, inside Anki's limits (shelf.py).
- The only schedule change outside grading is the Siege reset (lost cards back
  to new, original position restored, tagged), done after a backup.
- Every collection change goes through Anki's undo system.
"""

from __future__ import annotations

import re
from typing import Any

from anki.collection import Collection, SearchNode  # import first: avoids a circular import
from anki.cards import Card
from anki.errors import FilteredDeckError, InvalidInput
from anki.scheduler.v3 import CardAnswer
from anki.utils import ids2str

from . import fields as fieldmap
from . import text
from .shelf import Shelf, active
from .state import GameState

SIEGE_TAG = "siege::lost"
CLOZE_RE = re.compile(r"\{\{c(\d+)::(.*?)(?:::(.*?))?\}\}", re.S)
TEMPLATE_REF_RE = re.compile(r"\{\{([^{}]+)\}\}")
SPECIAL_FIELDS = {"FrontSide", "Tags", "Type", "Deck", "Subdeck", "Card", "CardFlag", "CardID"}
MODEL_CLOZE = 1
SIEGE_UNDO_NAME = "Siege: ground lost"
HASTY_MS = 400  # nobody reads an answer and grades it this fast: a held or bouncing key (D73)
CARD_KINDS = {0: "new", 1: "learning", 2: "review", 3: "relearning"}

# Studies cards often put a topic and an importance rating on the front next to the
# question. These decide which front field is the question (big), which are labels
# (small, above it) and which are badges (stars). The player can override per note type.
STAR_RE = re.compile(r"^[\s★☆✪✭✮⭐✶✷✸✹*!·•+]+$|^\s*\d+\s*/\s*\d+\s*$|^\s*[1-5]\s*$")
LABEL_NAME_RE = re.compile(r"categ|kategor|tema|topic|chapter|poglav|sklop|section|lecture|predavan|^vir|source|subject|predmet|unit|modul|week|teden|deck|naslov|title|podro", re.I)
QUESTION_NAME_RE = re.compile(r"question|vpra|front|spredaj|prednj|prompt|^term|pojem|izraz|naloga", re.I)
NUMBERED_RE = re.compile(r"^\s*\d{1,3}(\.\d+)*[\s.)_:-]")


class GameError(Exception):
    pass


class Engine:
    def __init__(self, col: Collection, state: GameState) -> None:
        self.col = col
        self.state = state
        self._current: dict[str, Any] | None = None
        self._last_undo_step: int | None = None
        self._field_stats: dict[tuple[int, int], tuple[float, int]] = {}
        self._words: tuple[Any, list[dict[str, Any]]] | None = None
        self.shelf = Shelf(col, state)

    # deck ------------------------------------------------------------------

    def deck_name(self) -> str:
        name = self.state.settings.get("deck") or ""
        if name and self.col.decks.id_for_name(name):
            return name
        detected = self.detect_deck()
        if detected:
            self.state.settings["deck"] = detected
            self.state.save()
            return detected
        return self.col.decks.name(self.col.decks.get_current_id())

    def detect_deck(self) -> str | None:
        """Deck holding the most cards of a note type that matches a known profile."""
        best: tuple[int, str] | None = None
        for model in self.col.models.all_names_and_ids():
            nt = self.col.models.get(model.id)
            if not nt:
                continue
            profile, _ = fieldmap.detect([f["name"] for f in nt["flds"]])
            if profile == "guessed":
                continue
            rows = self.col.db.all(
                "select c.did, count() from cards c join notes n on c.nid = n.id where n.mid = ? group by c.did",
                model.id,
            )
            for did, count in rows:
                name = self.col.decks.name_if_exists(did)
                if name and (best is None or count > best[0]):
                    best = (count, name)
        return best[1] if best else None

    def deck_search(self) -> str:
        return self.col.build_search_string(SearchNode(deck=self.deck_name()))

    def select_deck(self, name: str | None = None) -> None:
        did = self.col.decks.id_for_name(name or self.deck_name())
        # selecting counts as a step in Anki's undo history even when nothing changes, which used to
        # make the game think the last answer was no longer the latest thing that happened
        if did and self.col.decks.get_current_id() != did:
            self.col.decks.select(did)

    def deck_names(self) -> list[str]:
        """Regular decks: the language deck must be one (the Siege and its tags need the cards' home deck)."""
        return sorted(d.name for d in self.col.decks.all_names_and_ids(include_filtered=False))

    def study_deck_names(self) -> list[str]:
        """Decks the medic's shelf can study: regular and filtered."""
        return sorted(d.name for d in self.col.decks.all_names_and_ids(include_filtered=True))

    def is_filtered(self, name: str) -> bool:
        did = self.col.decks.id_for_name(name)
        return bool(did) and bool(self.col.decks.get(did).get("dyn"))

    def today(self) -> int:
        return self.col.sched.today

    # mapping -----------------------------------------------------------------

    def mapping_for(self, note) -> tuple[str, dict[str, str]]:
        nt = note.note_type()
        names = [f["name"] for f in nt["flds"]]
        profile, mapping = fieldmap.detect(names)
        overrides = self.state.settings.get("field_overrides", {}).get(nt["name"], {})
        for role, field in overrides.items():
            if field in names:
                mapping[role] = field
        return profile, mapping

    # payloads ----------------------------------------------------------------

    def card_payload(self, card: Card, mode: str) -> dict[str, Any]:
        note = card.note()
        profile, mapping = self.mapping_for(note)

        def raw(role: str) -> str:
            field = mapping.get(role)
            return note[field] if field and field in note else ""

        word = text.plain(raw("word"))
        readings = text.split_readings(raw("reading"))
        alt = self.state.alt_readings(note.id)
        norm_word = text.normalize_reading(word)
        kana_only = bool(word) and any(norm_word == text.normalize_reading(r) for r in readings)
        memory = getattr(card, "memory_state", None)
        word_furigana = raw("word_furigana")
        return {
            "cid": card.id,
            "nid": note.id,
            "mode": mode,
            "kind": CARD_KINDS.get(card.type, "review"),
            "leech": note.has_tag("leech"),
            "lapses": card.lapses,
            "reps": card.reps,
            "interval": card.ivl,
            "difficulty": round(memory.difficulty, 2) if memory else None,
            "flag": card.user_flag(),
            "profile": profile,
            "word": word,
            "word_furigana": text.furigana_html(word_furigana) if word_furigana else "",
            "readings": readings,
            "alt_readings": alt,
            "kana_only": kana_only,
            "meaning": text.sanitize(raw("meaning")),
            "pos": text.plain(raw("pos")),
            "caution": text.plain(raw("caution")),
            "word_audio": text.sounds(raw("word_audio")),
            "sentence": text.furigana_base(raw("sentence")),
            "sentence_furigana": text.furigana_html(raw("sentence_furigana")),
            "sentence_english": text.sanitize(raw("sentence_english")),
            "sentence_clozed": text.furigana_html(raw("sentence_clozed")),
            "sentence_audio": text.sounds(raw("sentence_audio")),
        }

    def refresh_current(self) -> dict[str, Any] | None:
        if not self._current:
            return None
        card = self.col.get_card(self._current["cid"])
        card.timer_started = self._current["card"].timer_started
        self._current["card"] = card
        if self._current["mode"] == "studies":
            return self.studies_payload(card)
        return self.card_payload(card, self._current["mode"])

    # contract (normal reviewing) -------------------------------------------------

    def contract_counts(self) -> dict[str, int]:
        self.select_deck()
        qc = self.col.sched.get_queued_cards(fetch_limit=0)
        return {"new": qc.new_count, "learning": qc.learning_count, "review": qc.review_count}

    def learning_later_today(self) -> int:
        return len(self.col.find_cards(f"{self.deck_search()} is:learn -is:due"))

    def contract_next(self) -> dict[str, Any]:
        self.select_deck()
        qc = self.col.sched.get_queued_cards(fetch_limit=1)
        counts = {"new": qc.new_count, "learning": qc.learning_count, "review": qc.review_count}
        if not qc.cards:
            self._current = None
            return {"done": True, "counts": counts, "later": self.learning_later_today()}
        top = qc.cards[0]
        card = Card(self.col, backend_card=top.card)
        card.start_timer()
        self._current = {"cid": card.id, "card": card, "states": top.states, "mode": "contract"}
        return {"done": False, "counts": counts, "card": self.card_payload(card, "contract")}

    def contract_answer(self, cid: int, rating: str) -> dict[str, Any]:
        cur = self._require_current(cid, "contract")
        return self._grade(cur, rating)

    # story support ---------------------------------------------------------------

    def known_words(self, words) -> list[str]:
        """Which of these deck words the player knows: card in review with an interval of 3+ days."""
        wanted = {w for w in words if w}
        if not wanted:
            return []
        ids = self.col.find_cards(f"{self.deck_search()} -is:suspended prop:ivl>=3")
        if not ids:
            return []
        rows = self.col.db.all(
            f"select n.mid, n.flds from cards c join notes n on c.nid = n.id where c.id in {ids2str(ids)} and c.type = 2"
        )
        word_index: dict[int, int | None] = {}
        known: set[str] = set()
        for mid, flds in rows:
            if mid not in word_index:
                nt = self.col.models.get(mid)
                names = [f["name"] for f in nt["flds"]] if nt else []
                _, mapping = fieldmap.detect(names)
                overrides = self.state.settings.get("field_overrides", {}).get(nt["name"] if nt else "", {})
                field = overrides.get("word") or mapping.get("word")
                word_index[mid] = names.index(field) if field in names else None
            idx = word_index[mid]
            if idx is None:
                continue
            parts = flds.split("\x1f")
            if idx < len(parts):
                word = text.plain(parts[idx]).strip()
                if word in wanted:
                    known.add(word)
        return sorted(known)

    # the stall's two reading aids (D86): looked at, never written ------------------

    def _word_index(self) -> list[dict[str, Any]]:
        """Every word of the language deck once: {nid, word, readings, meaning, days}. Read once a day."""
        key = (self.deck_name(), self.today())
        if self._words and self._words[0] == key:
            return self._words[1]
        ids = self.col.find_cards(f"{self.deck_search()} -is:suspended")
        rows = self.col.db.all(
            f"select n.id, n.mid, n.flds, max(case when c.type = 2 then c.ivl else 0 end) from cards c join notes n on c.nid = n.id where c.id in {ids2str(ids)} group by n.id"
        ) if ids else []
        where: dict[int, tuple[int | None, ...]] = {}
        out = []
        for nid, mid, flds, days in rows:
            if mid not in where:
                nt = self.col.models.get(mid)
                names = [f["name"] for f in nt["flds"]] if nt else []
                _, mapping = fieldmap.detect(names)
                mapping.update({r: f for r, f in self.state.settings.get("field_overrides", {}).get(nt["name"] if nt else "", {}).items() if f in names})
                where[mid] = tuple(names.index(mapping[r]) if mapping.get(r) in names else None for r in ("word", "reading", "meaning"))
            parts = flds.split("\x1f")
            word, reading, meaning = (parts[i] if i is not None and i < len(parts) else "" for i in where[mid])
            if text.plain(word):
                out.append({"nid": nid, "word": text.plain(word), "readings": text.split_readings(reading), "meaning": text.plain(meaning), "days": int(days or 0)})
        self._words = (key, out)
        return out

    def kin(self, cid: int, typed: str) -> dict[str, Any]:
        """For a lost word: the words of this deck read the way the player typed it, and words they know that share a kanji."""
        nid = self.col.db.scalar("select nid from cards where id = ?", cid)
        words = self._word_index()
        this = next((w for w in words if w["nid"] == nid), None)
        if this is None:
            return {"mixed": [], "family": []}
        said = text.normalize_reading(typed)
        mixed = [w for w in words if said and w["nid"] != nid and w["word"] != this["word"] and any(text.normalize_reading(r) == said for r in w["readings"])]
        mixed.sort(key=lambda w: (-min(1, w["days"]), -sum(ch in this["word"] for ch in w["word"]), len(w["word"])))
        kanji = [ch for ch in this["word"] if "\u4e00" <= ch <= "\u9fff"]
        family = [w for w in words if w["days"] >= 1 and w["word"] != this["word"] and w not in mixed[:2] and any(ch in w["word"] for ch in kanji)]
        family.sort(key=lambda w: (-sum(ch in w["word"] for ch in kanji), -w["days"]))
        show = lambda w: {"word": w["word"], "reading": (w["readings"] or [""])[0], "meaning": w["meaning"][:60]}  # noqa: E731
        return {"mixed": [show(w) for w in mixed[:2]], "family": [show(w) for w in family[:3]]}

    def coming_back(self, days: int = 7) -> list[dict[str, int]]:
        """How many cards are due on each of the next days, from tomorrow, for both decks. Cards studied in a filtered deck
        count for the day they had before."""
        today = self.today()
        out = [{"in": d, "kanji": 0, "studies": 0} for d in range(1, days + 1)]
        for key, name in (("studies", self.studies_deck_name()), ("kanji", self.deck_name())):
            did = self.col.decks.id_for_name(name) if name else None
            if not did:
                continue
            ids = ids2str(self.col.decks.deck_and_child_ids(did))
            for due, n in self.col.db.all(
                f"select case when odid and odue then odue else due end d, count() from cards where (did in {ids} or odid in {ids}) and type in (2, 3) and queue != -1 group by d"
            ):
                if 1 <= due - today <= days:
                    out[due - today - 1][key] += n
        return out

    # the campaign pool (chapter gates) -------------------------------------------

    def campaign_pool(self) -> list[int]:
        """Every card lost in the Siege plus every new card, fixed the day the Siege breaks.

        Recorded once. A save upgraded after the break also takes in the cards introduced
        since that day, so nothing that was new at the break is missed.
        """
        camp = self.state.data.setdefault("campaign", {"pool": None, "pool_day": None})
        if camp.get("pool") is not None:
            return camp["pool"]
        broken = self.state.data["siege"].get("broken_day")
        if broken is None and self.state.data.get("phase") != "campaign":
            return []
        late = self.today() - broken if broken is not None else 0
        extra = f" OR introduced:{late}" if late > 0 else ""  # cards introduced since the break, if recorded late
        ids = self.col.find_cards(f"{self.deck_search()} (tag:{SIEGE_TAG} OR is:new{extra})")
        camp["pool"] = sorted(int(i) for i in ids)
        camp["pool_day"] = self.today()
        self.state.save()
        return camp["pool"]

    def campaign_progress(self) -> dict[str, Any]:
        """Share of the campaign pool secured: in review with an interval of at least 7 days."""
        pool = self.campaign_pool()
        if not pool:
            return {"pool": 0, "secured": 0, "share": 0.0}
        secured = self.col.db.scalar(f"select count() from cards where id in {ids2str(pool)} and type = 2 and ivl >= 7") or 0
        return {"pool": len(pool), "secured": int(secured), "share": secured / len(pool)}

    # Siege (backlog triage) ------------------------------------------------------

    def siege_search(self) -> str:
        """The deck the Siege is fought over. It is fixed when the Siege begins, so choosing another
        language deck later can neither end the Siege nor start counting different words (D75)."""
        siege = self.state.data["siege"]
        did = siege.get("deck_id")
        if siege["started"] and did:
            name = self.col.decks.name_if_exists(did)
            if name:
                return self.col.build_search_string(SearchNode(deck=name))
        return self.deck_search()

    def siege_pool(self) -> list[int]:
        """Due, non-new cards in the Siege's deck: learning first, then deck order."""
        ids = self.col.find_cards(f"{self.siege_search()} is:due -is:new -is:suspended -is:buried")
        if not ids:
            return []
        rows = self.col.db.all(
            f"select c.id, c.type, n.mid, n.flds from cards c join notes n on c.nid = n.id where c.id in {ids2str(ids)}"
        )
        order_index: dict[int, int | None] = {}

        def order_of(mid: int, flds: str) -> float:
            if mid not in order_index:
                nt = self.col.models.get(mid)
                names = [f["name"] for f in nt["flds"]] if nt else []
                _, mapping = fieldmap.detect(names)
                order_field = mapping.get("order")
                order_index[mid] = names.index(order_field) if order_field in names else None
            idx = order_index[mid]
            if idx is None:
                return float("inf")
            try:
                return float(text.plain(flds.split("\x1f")[idx]))
            except (IndexError, ValueError):
                return float("inf")

        rows.sort(key=lambda r: (0 if r[1] in (1, 3) else 1, order_of(r[2], r[3]), r[0]))
        return [r[0] for r in rows]

    def siege_status(self) -> dict[str, Any]:
        pool = self.siege_pool()
        day = self.state.day(self.today())
        done_today = day["siege_kept"] + day["siege_lost"]
        cap = int(self.state.settings["siege_daily_cap"])
        siege = self.state.data["siege"]
        return {
            "remaining": len(pool),
            "today": done_today,
            "cap": cap,
            "kept": siege["kept"],
            "lost": siege["lost"],
            "initial": siege["initial_pool"],
            "started": siege["started"],
            "backup_done": siege["backup_done"],
            "broken": siege["broken_day"] is not None,
            "days_left": -(-len(pool) // cap) if pool else 0,
        }

    def siege_begin(self, backup) -> dict[str, Any]:
        """Start the Siege. `backup` is a callable that makes a full Anki backup."""
        siege = self.state.data["siege"]
        pool = self.siege_pool()
        if not siege["started"] and not pool:
            raise GameError(f"Nothing is overdue in “{self.deck_name()}”. Check the language deck in Settings first.")
        if not siege["backup_done"]:
            backup()
            siege["backup_done"] = True
        if not siege["started"]:
            siege["started"] = True
            siege["initial_pool"] = len(pool)
            siege["deck_id"] = self.col.decks.id_for_name(self.deck_name())
        self.state.data["phase"] = "siege"
        self.state.save()
        return self.siege_status()

    def siege_next(self) -> dict[str, Any]:
        siege = self.state.data["siege"]
        if not siege["started"]:
            raise GameError("The Siege has not begun.")
        if siege.get("deck_id") is None and self.siege_pool():
            siege["deck_id"] = self.col.decks.id_for_name(self.deck_name())  # a Siege begun before v0.14
            self.state.save()
        status = self.siege_status()
        if status["remaining"] == 0:
            self._current = None
            waiting = self._siege_unfinished(siege)
            if waiting:
                return {"done": True, "broken": False, "status": status, "waiting": waiting}
            bonus = self.state.break_siege(self.today())
            return {"done": True, "broken": True, "status": status, "siege_bonus": bonus}
        if status["today"] >= status["cap"]:
            self._current = None
            return {"done": True, "broken": False, "status": status}
        # Anki may still hold the queue it built to count the shelf's cards, and refuses any answer that isn't at the top of
        # it: the first word held in a sitting failed (until v0.19). Selecting the Siege's own deck lets that queue go.
        self.select_deck(self.col.decks.name_if_exists(siege["deck_id"]) if siege.get("deck_id") else None)
        cid = self.siege_pool()[0]
        card = self.col.get_card(cid)
        card.start_timer()
        states = self.col._backend.get_scheduling_states(cid)
        self._current = {"cid": cid, "card": card, "states": states, "mode": "siege"}
        return {"done": False, "status": status, "card": self.card_payload(card, "siege")}

    def _siege_unfinished(self, siege: dict[str, Any]) -> str | None:
        """Why an empty count is not a finished one yet: words only buried until tomorrow, or nothing counted at all."""
        if siege["broken_day"] is not None:
            return None
        # Anki's searches leave buried cards out of what is due, so look at the cards themselves
        ids = self.col.find_cards(f"{self.siege_search()} is:buried -is:new")
        buried = self.col.db.scalar(
            f"select count() from cards where id in {ids2str(ids)} and (type in (1, 3) or (case when odid then odue else due end) <= ?)", self.today()
        ) or 0
        if buried:
            return f"{buried} buried word{'' if buried == 1 else 's'} come{'s' if buried == 1 else ''} back tomorrow."
        if not siege.get("deck_id") and siege["kept"] + siege["lost"] < (siege["initial_pool"] or 0):
            # a Siege begun before v0.14, looking at a deck with nothing overdue: probably the wrong one
            return "Nothing is overdue in this deck, but your count isn't finished. Check the language deck in Settings."
        return None

    def siege_answer(self, cid: int, outcome: str) -> dict[str, Any]:
        cur = self._require_current(cid, "siege")
        card: Card = cur["card"]
        if outcome == "keep":
            result = self._grade(cur, "good")
        elif outcome == "lost":
            if card.type in (1, 3):
                # still being learned: a normal Again, no reset
                result = self._grade(cur, "again")
            else:
                pos = self.col.add_custom_undo_entry(SIEGE_UNDO_NAME)
                self.col.sched.schedule_cards_as_new([cid], restore_position=True, reset_counts=False)
                self.col.tags.bulk_add([card.nid], SIEGE_TAG)
                self.col.merge_undo_entries(pos)
                self._current = None
                self._mark_undo()
                result = {"leech": False, "reset": True}
        else:
            raise GameError(f"Unknown outcome {outcome!r}")
        return result

    # studies (non-Japanese decks) ------------------------------------------------

    def studies_deck_name(self) -> str | None:
        name = self.state.settings.get("studies_deck") or ""
        return name if name and self.col.decks.id_for_name(name) else None

    def studies_counts(self) -> dict[str, int] | None:
        name = self.studies_deck_name()
        if not name:
            return None
        picked = self._picked(name)
        if picked:
            return self.shelf.counts(*picked)
        self.select_deck(name)
        qc = self.col.sched.get_queued_cards(fetch_limit=0)
        return {"new": qc.new_count, "learning": qc.learning_count, "review": qc.review_count}

    # what comes up on the shelf (D118): see shelf.py ---------------------------------

    def _picked(self, name: str) -> tuple[int, dict[str, Any]] | None:
        """The deck and the player's choice of stars and topics, if there is one. A filtered deck has Anki's search instead."""
        if self.is_filtered(name):
            return None
        did = self.col.decks.id_for_name(name)
        choice = self.shelf.choice(did)
        return (did, choice) if active(choice) else None

    def studies_filter(self) -> dict[str, Any] | None:
        """For Plan today: the stars and topics of the deck, what is chosen, and what an old filtered deck keeps away."""
        name = self.studies_deck_name()
        if not name:
            return None
        did = self.col.decks.id_for_name(name)
        if self.is_filtered(name):
            home = self.shelf.home_of(did)
            return {"filtered": True, "home": self.col.decks.name(home) if home else None}
        return {"filtered": False, **self.shelf.info(did), "away": self.shelf.away(did)}

    def studies_place(self, day: dict[str, Any], counts: dict[str, int], later: int = 0) -> dict[str, Any]:
        """How far today has come, 0 to 1, and with which topics: the place one studies in shows it (js/shelf_page.js, D120).

        The day decides, not the sitting: cards answered today against the goal set for today, or against all there is today.
        If the shelf holds less than the goal, the shelf is the measure. A card still in its steps counts half until it has
        left them, so the measure never goes back while one answers. Once the day's goal is reached, it stays reached."""
        name = self.studies_deck_name()
        did = self.col.decks.id_for_name(name)
        done, goal = day["studies_cards"], int(self.state.settings.get("studies_goal", 0))
        left = counts["new"] + counts["review"] + (counts["learning"] + later) / 2
        far = 1.0 if day["studies_completed"] else max(done / goal if goal else 0.0, done / (done + left) if done else 0.0)
        return {"day": self.today(), "p": round(min(1.0, far), 4), "topics": self.shelf.topics(did, self.shelf.choice(did), day["paid_cards"])}

    def set_studies_filter(self, stars: Any = None, topics: Any = None, first: Any = None) -> None:
        name = self.studies_deck_name()
        if not name or self.is_filtered(name):
            raise GameError("Choose a regular deck for the shelf first.")
        self.state.set_studies_filter(self.col.decks.id_for_name(name), stars=stars, topics=topics, first=first)

    def studies_home(self) -> dict[str, Any]:
        """Leave filtered decks behind: their cards go home (Anki's Empty) and the shelf looks at the deck itself."""
        name = self.studies_deck_name()
        if not name:
            raise GameError("Choose a deck for your studies in Settings first.")
        did = self.col.decks.id_for_name(name)
        if self.is_filtered(name):
            home = self.shelf.home_of(did)
            if not home or self.col.decks.name(home) == self.deck_name():
                raise GameError("Can't tell which deck these cards come from. Choose it in the list above.")
            count = self.shelf.bring_home([did])
            self.state.set_setting("studies_deck", self.col.decks.name(home))
        else:
            count = self.shelf.bring_home([d["did"] for d in self.shelf.away(did)])
        self._current = None
        self._last_undo_step = None  # the game's undo must not reach past this change
        return {"deck": self.studies_deck_name(), "count": count}

    def _release_queue(self, did: int) -> None:
        """Make Anki drop the queue it built for this deck. It refuses a card that isn't at the top of one, and a refusal
        also throws its undo history away. Choosing another deck and coming back is enough."""
        other = next((d.id for d in self.col.decks.all_names_and_ids() if d.id != did), None)
        if other:
            self.col.decks.select(other)
        self.col.decks.select(did)

    def _studies_picked(self, name: str, did: int, choice: dict[str, Any]) -> dict[str, Any]:
        found = self.shelf.next(did, choice)
        if found["cid"] is None:
            self._current = None
            search = self.col.build_search_string(SearchNode(deck=name))
            return {"done": True, "counts": found["counts"], "later": len(self.col.find_cards(f"{search} is:learn -is:due")), "left": found["left"]}
        card = self.col.get_card(found["cid"])
        card.start_timer()
        self._current = {"cid": card.id, "card": card, "states": self.col._backend.get_scheduling_states(card.id), "mode": "studies", "picked": did}
        return {"done": False, "counts": found["counts"], "card": dict(self.studies_payload(card), outside=found["outside"])}

    def studies_next(self) -> dict[str, Any]:
        name = self.studies_deck_name()
        if not name:
            raise GameError("Choose a deck for your studies in Settings first.")
        picked = self._picked(name)
        if picked:
            return self._studies_picked(name, *picked)
        self.select_deck(name)
        qc = self.col.sched.get_queued_cards(fetch_limit=1)
        counts = {"new": qc.new_count, "learning": qc.learning_count, "review": qc.review_count}
        if not qc.cards:
            self._current = None
            search = self.col.build_search_string(SearchNode(deck=name))
            later = len(self.col.find_cards(f"{search} is:learn -is:due"))
            return {"done": True, "counts": counts, "later": later}
        top = qc.cards[0]
        card = Card(self.col, backend_card=top.card)
        card.start_timer()
        self._current = {"cid": card.id, "card": card, "states": top.states, "mode": "studies"}
        return {"done": False, "counts": counts, "card": self.studies_payload(card)}

    def rebuild_studies(self) -> int:
        """Gather a filtered shelf deck again (Anki's own Rebuild, undoable there). Returns how many cards it holds."""
        name = self.studies_deck_name()
        if not name or not self.is_filtered(name):
            raise GameError("Only a filtered deck can be rebuilt.")
        did = self.col.decks.id_for_name(name)
        try:
            count = self.col.sched.rebuild_filtered_deck(did).count
        except FilteredDeckError as err:
            raise GameError("No cards match this deck's search right now, so it was left as it is.") from err
        self._current = None
        self._last_undo_step = None  # the game's undo must not reach past this change
        return int(count)

    # grades from a held key ---------------------------------------------------------

    def hasty_grades(self, since_ms: int) -> list[int]:
        """Cards graded Good within HASTY_MS of being shown, since the game was first played: before v0.14,
        holding Space or Enter graded card after card. Read only; the player decides what to do with them."""
        rows = self.col.db.list(
            "select distinct r.cid from revlog r join cards c on c.id = r.cid where r.id > ? and r.ease = 3 and r.time < ? and r.type in (0, 1, 2, 3)",
            since_ms, HASTY_MS,
        )
        return [int(c) for c in rows]

    # today's limits (Anki's own "Today only" deck limits) ---------------------------

    def deck_limits(self, name: str) -> dict[str, Any]:
        did = self.col.decks.id_for_name(name)
        if not did:
            raise GameError("That deck no longer exists.")
        deck = self.col.decks.get(did)
        if deck.get("dyn"):
            # a filtered deck has no daily limits: it shows what its search gathered
            return {"filtered": True, "new_today": None, "review_today": None, "new_usual": None, "review_usual": None, "preset": ""}
        conf = self.col.decks.config_dict_for_deck_id(did)
        today = self.col.sched.today

        def today_only(key: str) -> int | None:
            value = deck.get(key)
            return value["limit"] if isinstance(value, dict) and value.get("today") == today else None

        return {
            "new_today": today_only("newLimitToday"),
            "review_today": today_only("reviewLimitToday"),
            "new_usual": deck.get("newLimit") if deck.get("newLimit") is not None else conf["new"]["perDay"],
            "review_usual": deck.get("reviewLimit") if deck.get("reviewLimit") is not None else conf["rev"]["perDay"],
            "preset": conf.get("name", ""),
            "filtered": False,
        }

    def set_today_limits(self, name: str, new: Any = None, review: Any = None) -> dict[str, Any]:
        """Set or clear Anki's "Today only" limits for a deck (the same setting as Deck options >
        Daily limits > Today only). An int sets it, "usual" clears it, None leaves it. Undoable
        in Anki as "Update Deck"; tomorrow the deck's usual limits apply again by themselves."""
        did = self.col.decks.id_for_name(name)
        if not did:
            raise GameError("That deck no longer exists.")
        deck = self.col.decks.get(did)
        if deck.get("dyn") and (new is not None or review is not None):
            raise GameError("A filtered deck has no daily limits. Change its search or limit in Anki (Rebuild) instead.")
        today = self.col.sched.today
        changed = False
        for key, value in (("newLimitToday", new), ("reviewLimitToday", review)):
            if value is None:
                continue
            if value == "usual":
                deck[key] = None
            else:
                try:
                    limit = int(value)
                except (TypeError, ValueError) as err:
                    raise GameError("Limits must be whole numbers.") from err
                deck[key] = {"limit": max(0, min(9999, limit)), "today": today}
            changed = True
        if changed:
            self.col.decks.update_dict(deck)
            self._last_undo_step = None  # the game's undo must not reach past this change
        return self.deck_limits(name)

    # studies: which front field is what -------------------------------------------

    def _distinct_ratio(self, mid: int, index: int) -> tuple[float, int]:
        """Share of distinct values in a field across this note type (topics repeat; questions don't)."""
        key = (mid, index)
        if key not in self._field_stats:
            values = []
            for flds in self.col.db.list("select flds from notes where mid = ? limit 3000", mid):
                parts = flds.split("\x1f")
                if index < len(parts):
                    value = text.plain(parts[index]).strip()
                    if value:
                        values.append(value)
            self._field_stats[key] = (len(set(values)) / len(values) if values else 1.0, len(values))
        return self._field_stats[key]

    def prompt_parts(self, nt: dict, field_html: dict[str, str]) -> list[dict[str, Any]]:
        """Front fields in template order, each with a role: question, label, badge or hide."""
        names = [f["name"] for f in nt["flds"]]
        overrides = self.state.settings.get("studies_layout", {}).get(nt["name"], {})
        parts = []
        for name, raw in field_html.items():
            plain = text.plain(raw).strip()
            has_media = "<img" in raw.lower()
            if not plain and not has_media:
                continue
            role = overrides.get(name)
            auto = None
            if role is None:
                if STAR_RE.match(plain):
                    auto = "badge"
                elif name in names:
                    ratio, count = self._distinct_ratio(nt["id"], names.index(name))
                    if count >= 8 and ratio < 0.35 and not has_media:
                        auto = "label"
                if auto is None and QUESTION_NAME_RE.search(name):
                    auto = "question"
                elif auto is None and LABEL_NAME_RE.search(name):
                    auto = "label"
            parts.append({"field": name, "raw": raw, "plain": plain, "role": role or auto, "auto": role is None, "media": has_media})
        if parts and not any(p["role"] == "question" for p in parts):
            pool = [p for p in parts if p["role"] is None] or [p for p in parts if p["auto"] and p["role"] == "label"]
            if pool:
                best = max(pool, key=lambda p: ("?" in p["plain"], p["media"], not NUMBERED_RE.match(p["plain"]), len(p["plain"])))
                best["role"] = "question"
        for p in parts:
            if p["role"] is None:
                p["role"] = "label" if len(p["plain"]) <= 140 and not p["media"] else "question"
        return [{"field": p["field"], "role": p["role"], "auto": p["auto"], "html": p["raw"]} for p in parts]

    def studies_answer(self, cid: int, rating: str) -> dict[str, Any]:
        cur = self._require_current(cid, "studies")
        if not cur.get("picked"):
            return self._grade(cur, rating)
        pos = self.col.add_custom_undo_entry("Answer Card")  # one step in Anki's history, however it was done
        self._release_queue(cur["picked"])
        result = self._grade(cur, rating)
        self.col.merge_undo_entries(pos)
        self._mark_undo()
        return result

    @staticmethod
    def template_fields(template: str) -> list[str]:
        """Field names a card template shows, in order (filters and sections skipped)."""
        out: list[str] = []
        for ref in TEMPLATE_REF_RE.findall(template or ""):
            ref = ref.strip()
            if not ref or ref[0] in "#^/!":
                continue
            name = ref.split(":")[-1].strip()
            if name and name not in SPECIAL_FIELDS and name not in out:
                out.append(name)
        return out

    def studies_payload(self, card: Card) -> dict[str, Any]:
        note = card.note()
        nt = note.note_type()
        names = [f["name"] for f in nt["flds"]]
        fields = {n: note[n] for n in names}
        sounds_q: list[str] = []
        sounds_a: list[str] = []
        if nt.get("type") == MODEL_CLOZE:
            tmpl = nt["tmpls"][0]
            q_fields = [f for f in self.template_fields(tmpl["qfmt"]) if f in fields]
            text_field = next((f for f in q_fields if CLOZE_RE.search(fields[f])), names[0])
            a_fields = [f for f in self.template_fields(tmpl["afmt"]) if f in fields and f not in q_fields]
            number = card.ord + 1
            source = text.sanitize_rich(fields[text_field])
            answers = [m.group(2) for m in CLOZE_RE.finditer(source) if int(m.group(1)) == number]

            def gap(m: re.Match) -> str:
                if int(m.group(1)) != number:
                    return m.group(2)
                return f'<span class="cloze-gap">[{m.group(3) or "…"}]</span>'

            def reveal(m: re.Match) -> str:
                return f'<span class="cloze-ans">{m.group(2)}</span>' if int(m.group(1)) == number else m.group(2)

            prompt = CLOZE_RE.sub(gap, source)
            answer = CLOZE_RE.sub(reveal, source)
            front = {f: (prompt if f == text_field else text.sanitize_rich(fields[f])) for f in q_fields}
            front.setdefault(text_field, prompt)
            parts = self.prompt_parts(nt, front)
            for part in parts:
                if part["field"] == text_field:
                    part["role"] = "question"  # the cloze sentence is always the question
            extra_fields = [f for f in a_fields if f != text_field]
            extra = "<br>".join(text.sanitize_rich(fields[f]) for f in extra_fields if fields[f].strip())
            sounds_q = text.sounds(fields[text_field])
            sounds_a = [s for f in a_fields for s in text.sounds(fields[f])]
            plain_answers = [text.plain(a) for a in answers]
            kind_of_card = "cloze"
        else:
            templates = nt["tmpls"]
            tmpl = templates[card.ord] if card.ord < len(templates) else templates[0]
            q_fields = [f for f in self.template_fields(tmpl["qfmt"]) if f in fields] or names[:1]
            a_fields = [f for f in self.template_fields(tmpl["afmt"]) if f in fields and f not in q_fields]
            if not a_fields:
                a_fields = [n for n in names if n not in q_fields][:1]
            parts = self.prompt_parts(nt, {f: text.sanitize_rich(fields[f]) for f in q_fields})
            prompt = "<br>".join(p["html"] for p in parts if p["role"] != "hide")
            main = a_fields[0] if a_fields else ""
            answer = text.sanitize_rich(fields.get(main, ""))
            extra_fields = a_fields[1:]
            extra = "<br>".join(text.sanitize_rich(fields[f]) for f in extra_fields if fields[f].strip())
            sounds_q = [s for f in q_fields for s in text.sounds(fields[f])]
            sounds_a = [s for f in a_fields for s in text.sounds(fields[f])]
            plain_answers = [text.plain(fields.get(main, ""))]
            kind_of_card = "basic"
        short = len(plain_answers) == 1 and text.is_short_answer(plain_answers[0])
        shelf = self.studies_deck_name()
        stars, topic = self.shelf.about(self.col.decks.id_for_name(shelf), note.id) if shelf else (0, "")
        return {
            "cid": card.id,
            "nid": note.id,
            "mode": "studies",
            "stars": stars,
            "stars_field": self.shelf.stars_field(nt),
            "topic": topic,
            "kind": CARD_KINDS.get(card.type, "review"),
            "leech": note.has_tag("leech"),
            "lapses": card.lapses,
            "flag": card.user_flag(),
            "card_type": kind_of_card,
            "check": "typed" if short else "self",
            "prompt": prompt,
            "prompt_parts": parts,
            "note_type": nt["name"],
            "answer": answer,
            "extra": extra,
            "extra_parts": [{"field": f, "html": text.sanitize_rich(fields[f])} for f in extra_fields if fields[f].strip()],
            "answers": text.split_alternatives(plain_answers[0]) if short else [],
            "alt_answers": self.state.alt_readings(card.id),
            "prompt_audio": sounds_q,
            "answer_audio": sounds_a,
            "deck": self.col.decks.name(card.did),
        }

    # shared ------------------------------------------------------------------

    def current_info(self, cid: int) -> dict[str, Any]:
        """The card in front of the player as it was before grading: its kind decides its pay."""
        cur = self._current
        if not cur or cur["cid"] != cid:
            return {"kind": "review", "leech": False}
        card: Card = cur["card"]
        return {"kind": CARD_KINDS.get(card.type, "review"), "leech": card.note().has_tag("leech")}

    def _require_current(self, cid: int, mode: str) -> dict[str, Any]:
        cur = self._current
        if not cur or cur["cid"] != cid or cur["mode"] != mode:
            raise GameError("That card is no longer in front of you.")
        return cur

    def _grade(self, cur: dict[str, Any], rating: str) -> dict[str, Any]:
        value = CardAnswer.AGAIN if rating == "again" else CardAnswer.GOOD
        states = cur["states"]
        new_state = states.again if value == CardAnswer.AGAIN else states.good
        leech = value == CardAnswer.AGAIN and self.col.sched.state_is_leech(new_state)
        answer = self.col.sched.build_answer(card=cur["card"], states=states, rating=value)
        try:
            self.col.sched.answer_card(answer)
        except InvalidInput:
            # a queue built since the card was shown (by Anki's own window, say). The refusal changed nothing and dropped it.
            self.col.sched.answer_card(answer)
        self._current = None
        self._mark_undo()
        return {"leech": leech, "reset": False}

    def _mark_undo(self) -> None:
        status = self.col.undo_status()
        self._last_undo_step, self._last_undo_label = status.last_step, status.undo

    def can_undo(self) -> bool:
        """True while the game's last answer is still what Anki's Undo would take back. Steps that Anki counts but
        that can't be undone (showing the next card) may come after it; any undoable change in between can't."""
        status = self.col.undo_status()
        if not status.undo or self._last_undo_step is None:
            return False
        if status.last_step == self._last_undo_step:
            return True
        return status.last_step > self._last_undo_step and status.undo == getattr(self, "_last_undo_label", None)

    def undo(self) -> str:
        if not self.can_undo():
            raise GameError("Nothing of yours to undo.")
        changes = self.col.undo()
        self._current = None
        self._last_undo_step = None
        return getattr(changes, "operation", "") or "Undo"

    def bury(self, cid: int) -> None:
        # not undoable from inside the game (Anki's Edit > Undo still works)
        self.col.sched.bury_cards([cid], manual=True)
        self._current = None
        self._last_undo_step = None

    def suspend(self, cid: int) -> None:
        self.col.sched.suspend_cards([cid])
        self._current = None
        self._last_undo_step = None

    def toggle_flag(self, cid: int) -> int:
        card = self.col.get_card(cid)
        new_flag = 0 if card.user_flag() == 1 else 1
        self.col.set_user_flag_for_cards(new_flag, [cid])
        self._last_undo_step = None
        if self._current and self._current["cid"] == cid:
            self._current["card"].set_user_flag(new_flag)
        return new_flag

    def day_dates(self, days: int = 30) -> list[dict[str, Any]]:
        """The calendar dates of the last `days` Anki days (oldest first, today last), for the ledgers' charts."""
        import datetime

        cutoff = int(self.col.sched.day_cutoff)
        out = []
        for ago in range(days - 1, -1, -1):
            start = datetime.datetime.fromtimestamp(cutoff - (ago + 1) * 86400 + 3600)
            out.append({"ago": ago, "date": start.strftime("%Y-%m-%d"), "label": start.strftime("%a %d %b").replace(" 0", " ")})
        return out
