"""The game's own save file: settings, ledger, Siege progress, story progress, flags.

Kept separate from Anki's collection. Removing the add-on leaves cards untouched.
Writes are atomic (temp file + replace) after every answer and every story choice.
Anki keeps an add-on's user_files folder through updates, so updates never touch the
save; a rolling daily copy is kept, and a mirror copy lives in the Anki profile folder
so even deleting and reinstalling the add-on loses nothing (D65). Export and import
move a save by hand. A save that can't be written at once (another program holding the
file) never interrupts play: it is kept in memory and written with the next one (D73).
"""

from __future__ import annotations

import copy
import json
import math
import os
import shutil
import time
from typing import Any

from . import effects, shelf

SCHEMA_VERSION = 1
BACKUPS_KEPT = 10
IMPORT_BACKUPS_KEPT = 5  # copies made before an import, kept apart from the daily ones
WRITE_TRIES = 6  # another program (antivirus, a sync tool) can hold a file for a moment on Windows
WRITE_WAIT = 0.04  # seconds before the first retry; doubles each time

DEFAULT_SETTINGS: dict[str, Any] = {
    "deck": "",  # empty = auto-detect
    "siege_daily_cap": 150,
    "context_on_prompt": True,
    "autoplay_word_audio": True,
    "autoplay_sentence_audio": False,
    "sfx_volume": 0.5,
    "ambience": True,  # the camp around you; empty halls (Siege, watch) or a fire (medic's shelf) under the cards
    "amb_volume": 0.35,  # how loud that is, apart from the game's own sounds (sfx_volume)
    "answer_theme": "lot",  # how right and wrong sound in the Siege and the watch: lot | one of ANSWER_THEMES | lamps (D115)
    "answers_last": [],  # the themes of the last two sessions
    "quick_mode": False,
    "reduce_motion": False,
    "field_overrides": {},  # note type name -> {role: field}
    "portrait_zoom": 1.0,
    "portrait_focus_y": 15,
    "portrait_backdrop": "dark",  # dark | parchment
    "horror_effects": "full",  # full | reduced | off
    "studies_deck": "",  # a non-Japanese deck (or parent deck) for the studies mode
    "studies_commit": "think",  # think: reveal everything | short: type short answers | type: also write long ones
    "studies_goal": 0,  # cards a day on the medic's shelf; 0 = clear today's shelf
    "studies_layout": {},  # note type name -> {field name: question | label | badge | hide}
    "studies_filter": {},  # deck id -> {"stars": [3, 2], "topics": [...], "first": bool}: what comes up on the shelf (D118)
    "shelf_theme": "lot",  # where one studies on the medic's shelf: lot (one a day) | one of SHELF_THEMES | plain (D120)
    "shelf_lines": "stay",  # a constellation whose cards are done: stay (a faint outline) | once (outline and name, for a moment) | none
    "portraits": {},  # slot -> {"zoom", "x", "y", "backdrop"}: framing for each portrait image
    "text_size": "m",  # s | m | l: story and speech text
    "ui_zoom": 100,  # percent: the size of the whole interface
    "text_speed": "normal",  # slow | normal | fast | instant: how story lines appear
    "furigana_woven": "hover",  # hover | always: furigana on known words woven into English lines
    "lamp_beside": True,  # the word's own door and lamp beside the card (Reflection, D98)
    "camp_home": "fire",  # fire | table: where the camp opens and where a session ends (D101)
    "camp_power": "full",  # full | low: how many pictures a second the camp's places are drawn with
    "lights_after": True,  # the lights of a session coming on when it ends
}

# Supplies (D59). Every card pays once a day, the first time it is answered, whatever
# the grade, so self-grading or failing on purpose never earns more. Values are in
# tenths of a supply and are paid out every 10 cards; a card that was new when first
# answered today is worth twice a card that only needed a review.
LANG_BUNDLE = 10  # kanji cards come in bundles of 10...
LANG_NEW_TENTHS = 4  # ...a bundle of new words pays 4 supplies
LANG_REVIEW_TENTHS = 2  # ...a bundle of reviews pays 2
STUDIES_CRATE = 10  # medic's shelf cards come in crates of 10...
STUDIES_NEW_TENTHS = 10  # ...a crate of new cards pays 10 supplies
STUDIES_REVIEW_TENTHS = 5  # ...a crate of reviews pays 5
STUDIES_CRATE_PAY = 10  # a crate of new cards (kept for the UI)
STUDIES_GOAL_BONUS = 10  # reaching the day's goal pays 10 more
WATCH_BONUS = 10  # finishing the day's watch (or the day's Siege share) pays 10
SIEGE_BROKEN_BONUS = 25  # breaking the Siege, once
EPISODE_COST = 30  # one story episode on the campaign map
STUDY_MINUTES = 30  # a day's work: 30 minutes of answers on any deck (D67)
FACED_DAYS = 3  # a frayed shelf card met on this many days earns Respect, whatever the grade (D74)
MARGIN_DAYS = 3  # shelf days for each of Ilse's margin notes (D76)
SHELF_DAY_CARDS = 10  # a shelf day: at least one crate's worth of cards
ANSWER_THEMES = ("door", "pool", "clock", "tape", "signal", "siren")  # answers.js; folders in web/sounds/answers
SHELF_THEMES = ("sky", "garden", "wagon", "records")  # js/shelf.js
UI_ZOOMS = (90, 100, 110, 125)
STUDIES_ROLES = ("question", "label", "badge", "hide")

PORTRAIT_FRAME_DEFAULT = {"zoom": 1.0, "x": 50, "y": 15, "backdrop": "dark"}

DEFAULT_STATE: dict[str, Any] = {
    "version": SCHEMA_VERSION,
    "created": None,
    "settings": DEFAULT_SETTINGS,
    "phase": "unset",  # unset -> siege -> campaign
    "stage": 1,
    "player": {"name": "Luke", "name_jp": "ルーク"},
    "halls": {"seen": {}},  # what was met behind the cards, and on which day (dread.js)
    "supplies": 0,
    "last_day_played": None,
    "prev_day_played": None,  # the play day before last_day_played (for clarity)
    "days": {},  # anki day number (str) -> day ledger
    "totals": {
        "answered": 0,
        "readings_right": 0,
        "typos_accepted": 0,
        "overrides": 0,
        "time_ms": 0,
        "contracts_completed": 0,
        "best_momentum": 0,
        "studies_answered": 0,
        "studies_sessions": 0,
    },
    "siege": {
        "started": False,
        "backup_done": False,
        "initial_pool": None,
        "kept": 0,
        "lost": 0,
        "broken_day": None,
        "intro_seen": False,
        "deck_id": None,  # the deck the Siege is fought over, fixed when it begins (D75)
    },
    "story": {
        "seen": {},  # scene id -> anki day it was first played
        "vars": {},  # the story's saved variables (choices and flags)
        "met": [],  # characters met, for the Customize screen
        "last_paced_day": None,
        "seen_rev": {},  # scene id -> revision of the scene the player last played
        "unlocked": {},  # scene id -> anki day it was unlocked on the campaign map
        "last_unlock_day": None,  # one episode a day
    },
    "campaign": {"pool": None, "pool_day": None},  # the campaign pool, fixed when the Siege breaks
    "alt_readings": {},  # note id (str) -> [extra accepted readings]
    "lines_recent": {},  # line key -> recently used indexes
    "last_track": None,  # the deck studied last: "language" or "studies" (it comes first at camp)
    "faced": {},  # frayed shelf cards: card id (str) -> days it was answered on, up to FACED_DAYS
    "kit": {},  # lasting things bought from Dagmar: id -> day (stores.py)
    "stores": {  # Dagmar's stall, the satchel and the pair on the road (D86)
        "stall": None,  # {"day", "offers": [{"id", "price", "full", "sold"}], "shuffled"}
        "aside": None,  # the one lasting thing she keeps back for the player
        "satchel": {},  # provisions carried: id -> how many
        "candle_ms": None,  # what is left of the lit candle, in answered time
        "rested": False,  # tea by the fire: the next crate or bundle pays more
        "order": None,  # the opened order: {"kind", "day", "base"}
        "orders_done": 0,
        "road": None,  # the pair that is out: {"road", "pack", "sign", "day", "back"}
        "news": None,  # what they came back with, until it is read
        "trips": 0,
        "finds": {},  # found things: id -> day
        "letter": None,  # a line the player wrote to themselves: {"text", "day"}
        "pins": {},  # the player's own notes: card id (str) -> text
        "off": [],  # lasting things put away for now
    },
    "reflection": {  # Reflection (D98): where each place lies on the water, so that none ever moves
        "spots": {"words": {}},  # place -> {"x", "z", "kind"}
    },
    "margins_read": [],  # ids of Ilse's margin notes the player has opened
    "hasty_seen": False,  # the one-time check for grades from a held key (D73)
}

TRACK_KEYS = ("answered", "readings_right", "typos_accepted", "overrides", "time_ms", "again", "good", "siege_kept", "siege_lost",
              "studies_answered", "lang_again", "lang_new", "lang_intro", "lang_time_ms", "studies_again", "studies_new", "studies_time_ms")

EMPTY_DAY: dict[str, Any] = {
    "answered": 0,
    "readings_right": 0,
    "typos_accepted": 0,
    "overrides": 0,
    "time_ms": 0,
    "again": 0,
    "good": 0,
    "siege_kept": 0,
    "siege_lost": 0,
    "best_momentum": 0,
    "supplies_earned": 0,
    "contract_completed": False,
    "studies_answered": 0,
    # per deck, frozen when you answer (D72): the ledgers read these, so moving cards or switching decks never
    # changes the past. "lang" is the kanji deck (Siege and watch), "studies" the medic's shelf.
    "tracked": False,  # False on days before D72: their per-deck split is derived (see track_day)
    # "lang_intro" is new words being introduced: graded Again in Anki, but neither held nor lost (D74)
    "lang_again": 0, "lang_new": 0, "lang_intro": 0, "lang_time_ms": 0,
    "studies_again": 0, "studies_new": 0, "studies_time_ms": 0,
    "studies_completed": False,  # today's studies goal reached
    "studies_crates": 0,  # crates of supplies paid today (one per STUDIES_CRATE cards)
    "paid_cards": [],  # card ids that have paid today (each card pays once a day)
    "lang_cards": 0,  # distinct language cards answered today
    "lang_tenths": 0,  # language value not yet paid out (tenths of a supply)
    "bundles": 0,  # bundles paid today
    "studies_cards": 0,  # distinct studies cards answered today
    "studies_tenths": 0,  # studies value not yet paid out
    "watch_done": False,  # today's watch or Siege share finished (Trust, Clarity)
    "watch_bonus": 0,  # the watch bonus paid today
    "beaten_cards": [],  # frayed cards that earned Respect today
    "st": {},  # what the stall's things did today (effects.py)
}


def _merge(defaults: dict, loaded: dict) -> dict:
    out = copy.deepcopy(defaults)
    for key, value in loaded.items():
        if key in out and isinstance(out[key], dict) and isinstance(value, dict) and key not in ("days", "alt_readings", "lines_recent", "field_overrides", "portraits", "seen", "vars", "studies_layout", "studies_filter", "unlocked", "faced", "kit"):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


class SaveError(Exception):
    pass


class GameState:
    def __init__(self, folder: str, mirror: str | None = None) -> None:
        self.folder = folder
        self.path = os.path.join(folder, "save.json")
        self.backup_dir = os.path.join(folder, "save_backups")
        self.mirror = mirror  # a second copy outside the add-on (the Anki profile folder)
        self.restored_from_mirror = False
        self.save_error: str | None = None
        os.makedirs(self.folder, exist_ok=True)
        self.data = self._load()
        self._migrate()
        self._undo_stack: list[dict] = []

    # persistence -----------------------------------------------------------

    @staticmethod
    def _read(path: str) -> dict | None:
        """A save file's contents, or None if it is missing, damaged or not a save."""
        try:
            with open(path, encoding="utf-8") as f:
                loaded = json.load(f)
        except (OSError, ValueError):
            return None
        return loaded if isinstance(loaded, dict) and isinstance(loaded.get("days", {}), dict) else None

    def _load(self) -> dict:
        mirror_path = os.path.join(self.mirror, "save.json") if self.mirror else None
        if os.path.exists(self.path):
            loaded = self._read(self.path)
            if loaded is not None:
                return _merge(DEFAULT_STATE, loaded)
            # keep the broken file for inspection, then take the newest good copy: a daily backup or the mirror
            try:
                shutil.copy(self.path, self.path + f".broken-{int(time.time())}")
            except OSError:
                pass
        copies = self._backup_paths()
        if mirror_path and os.path.exists(mirror_path):
            copies.append(mirror_path)
        for path in sorted(copies, key=os.path.getmtime, reverse=True):
            loaded = self._read(path)
            if loaded is not None:
                self.restored_from_mirror = path == mirror_path
                return _merge(DEFAULT_STATE, loaded)
        data = copy.deepcopy(DEFAULT_STATE)
        data["created"] = int(time.time())
        return data

    def _migrate(self) -> None:
        """One-time fixes for saves from older versions."""
        st = self.data["settings"]
        done = self.data.setdefault("migrations", [])
        if "studies_reveal_default" not in done:
            # v0.5: reveal-without-typing became the default on the medic's shelf (the player's request);
            # "type" was the old default, so move it over once. The player can pick it again in Plan today.
            if st.get("studies_commit") == "type":
                st["studies_commit"] = "think"
            done.append("studies_reveal_default")
        if "renamed_dagmar" not in done:
            # v0.6: the quartermaster was renamed (her old name clashed with an Arknights operator)
            if "olga" in st["portraits"] and "dagmar" not in st["portraits"]:
                st["portraits"]["dagmar"] = st["portraits"].pop("olga")
            met = self.data.get("story", {}).get("met", [])
            self.data.setdefault("story", {})["met"] = ["dagmar" if m == "olga" else m for m in met]
            done.append("renamed_dagmar")
        self.data.setdefault("story", {}).setdefault("seen_rev", {})
        if "campaign_map" not in done:
            # v0.7: episodes are unlocked on the campaign map. Scenes already seen count as
            # unlocked, and a scene paced today uses today's unlock.
            story = self.data["story"]
            for scene_id, day in story.get("seen", {}).items():
                story["unlocked"].setdefault(scene_id, day)
            if story.get("last_unlock_day") is None:
                story["last_unlock_day"] = story.get("last_paced_day")
            done.append("campaign_map")
        if "no_old_paid_cards" not in done:
            # v0.14: which cards have paid only matters on the day itself; older lists just grow the file
            newest = max((int(k) for k in self.data["days"]), default=0)
            for key, day in self.data["days"].items():
                if int(key) < newest:
                    day.pop("paid_cards", None)
            done.append("no_old_paid_cards")
        # v0.19.1: the medic's shelf left Reflection (D100); where the kanji's places lie stays as it is
        self.data["reflection"].pop("shelf_decks", None)
        self.data["reflection"]["spots"].pop("shelf", None)
        if self.data.get("last_track") is None and self.data["days"]:
            day = self.data["days"][max(self.data["days"], key=int)]
            studies = day.get("studies_answered", 0)
            self.data["last_track"] = "studies" if studies > day.get("answered", 0) - studies else "language"
        # older saves kept one portrait framing in flat settings; move it to the hoederer slot
        if "hoederer" not in st["portraits"] and (
            st.get("portrait_zoom", 1.0) != 1.0 or st.get("portrait_focus_y", 15) != 15 or st.get("portrait_backdrop", "dark") != "dark"
        ):
            st["portraits"]["hoederer"] = {
                "zoom": float(st.get("portrait_zoom", 1.0)),
                "x": 50,
                "y": int(st.get("portrait_focus_y", 15)),
                "backdrop": st.get("portrait_backdrop", "dark"),
            }

    def _backup_paths(self, prefix: str = "save-") -> list[str]:
        """Backups whose name starts with `prefix`, oldest first (the names carry the date)."""
        if not os.path.isdir(self.backup_dir):
            return []
        return [os.path.join(self.backup_dir, f) for f in sorted(os.listdir(self.backup_dir)) if f.startswith(prefix) and f.endswith(".json")]

    @staticmethod
    def _replace(src: str, dst: str) -> None:
        """os.replace, patient with a file another program is holding (common on Windows)."""
        for attempt in range(WRITE_TRIES):
            try:
                os.replace(src, dst)
                return
            except OSError:
                if attempt == WRITE_TRIES - 1:
                    raise
                time.sleep(WRITE_WAIT * 2 ** attempt)

    def save(self) -> bool:
        """Write the save. If the file can't be written now, play goes on: everything is still in memory and
        the next save writes it. Returns whether it worked; save_error says why not."""
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
            self._replace(tmp, self.path)
        except OSError as err:
            self.save_error = f"{type(err).__name__}: {err.strerror or err}"
            return False
        self.save_error = None
        try:
            self._rolling_backup()
        except OSError:
            pass  # tomorrow's backup, or the next answer's, will do
        self._mirror_copy()
        return True

    def _mirror_copy(self) -> None:
        if not self.mirror:
            return
        try:
            os.makedirs(self.mirror, exist_ok=True)
            tmp = os.path.join(self.mirror, "save.json.tmp")
            shutil.copy(self.path, tmp)
            os.replace(tmp, os.path.join(self.mirror, "save.json"))
        except OSError:
            pass  # the mirror is a convenience; the main save is already written

    # export and import ------------------------------------------------------

    def export_to(self, path: str) -> None:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)

    def import_from(self, path: str) -> None:
        """Replace the save with an exported one. The current save is kept in save_backups first."""
        try:
            with open(path, encoding="utf-8") as f:
                loaded = json.load(f)
        except (OSError, ValueError) as err:
            raise SaveError("That file isn't a readable save.") from err
        if not isinstance(loaded, dict) or not isinstance(loaded.get("version"), int) or not isinstance(loaded.get("days"), dict):
            raise SaveError("That file isn't a save from this game.")
        # what is in memory now, not the file: it may be newer
        os.makedirs(self.backup_dir, exist_ok=True)
        try:
            self.export_to(os.path.join(self.backup_dir, time.strftime("before-import-%Y%m%d-%H%M%S.json")))
        except OSError as err:
            raise SaveError("Your current save couldn't be backed up, so nothing was imported.") from err
        for old in self._backup_paths("before-import-")[:-IMPORT_BACKUPS_KEPT]:
            try:
                os.remove(old)
            except OSError:
                pass
        self.data = _merge(DEFAULT_STATE, loaded)
        self._migrate()
        self._undo_stack.clear()
        self.save()

    def _rolling_backup(self) -> None:
        os.makedirs(self.backup_dir, exist_ok=True)
        name = time.strftime("save-%Y%m%d.json")
        shutil.copy(self.path, os.path.join(self.backup_dir, name))
        for old in self._backup_paths()[:-BACKUPS_KEPT]:  # daily copies only: never the ones made before an import
            try:
                os.remove(old)
            except OSError:
                pass

    # accessors -------------------------------------------------------------

    @property
    def settings(self) -> dict:
        return self.data["settings"]

    @staticmethod
    def _seed_tracks(day: dict) -> None:
        """First answer on a day recorded before D72: split what that day already has, so today adds up."""
        split = GameState.track_day(day)
        for t, pre in (("language", "lang"), ("studies", "studies")):
            day[pre + "_again"] = split[t]["lost"] or 0
            day[pre + "_time_ms"] = int(split[t]["minutes"] * 60_000)
        day["tracked"] = True

    @staticmethod
    def track_day(day: dict) -> dict:
        """One day, per deck: answers, lost, new, minutes. Days recorded since D72 are exact. Older days had only
        totals: a day with one deck is still exact; a day with both splits minutes by answers (marked estimated)
        and doesn't know lost or new per deck (None)."""
        studies = day.get("studies_answered", 0)
        lang = max(0, day.get("answered", 0) - studies)
        if day.get("tracked"):
            return {t: {"answers": n, "intro": day.get(pre + "_intro", 0), "lost": max(0, day.get(pre + "_again", 0) - day.get(pre + "_intro", 0)),
                        "new": day.get(pre + "_new", 0), "minutes": day.get(pre + "_time_ms", 0) / 60_000, "estimated": False}
                    for t, pre, n in (("language", "lang", lang), ("studies", "studies", studies))}
        total = lang + studies
        mins = day.get("time_ms", 0) / 60_000
        out = {}
        for t, n, other in (("language", lang, studies), ("studies", studies, lang)):
            out[t] = {"answers": n, "intro": 0, "lost": day.get("again", 0) if n and not other else (0 if not n else None),
                      "new": None, "minutes": mins * n / total if total else 0.0, "estimated": bool(n and other)}
        return out

    def track_stats(self, track: str, today: int, days: int = 30) -> dict:
        """What the ledger (track "language") or the casebook ("studies") shows: the last `days` days, oldest first,
        and the figures above the chart. All from the frozen day records."""
        series = []
        for ago in range(days - 1, -1, -1):
            d = self.data["days"].get(str(today - ago))
            t = self.track_day(d)[track] if d else {"answers": 0, "intro": 0, "lost": 0, "new": 0, "minutes": 0.0, "estimated": False}
            series.append(dict(t, ago=ago, minutes=round(t["minutes"], 1), done=bool(d) and self._finished(d)))
        week = [x for x in series if x["ago"] < 7]
        studied = [x for x in series if x["answers"]]
        streak = 0
        for x in reversed(series):
            if x["answers"]:
                streak += 1
            elif x["ago"] == 0:
                continue  # today not started yet doesn't break the streak
            else:
                break
        best = max(series, key=lambda x: x["answers"]) if studied else None
        known = [x for x in week if x["answers"] and x["lost"] is not None]
        week_known = sum(x["answers"] - x["intro"] for x in known)
        total = sum(self.track_day(d)[track]["answers"] for d in self.data["days"].values())
        return {
            "series": series,
            "today": series[-1],
            "week": {"answers": sum(x["answers"] for x in week), "days": sum(1 for x in week if x["answers"]),
                     "minutes": round(sum(x["minutes"] for x in week)),
                     "held_pct": round(100 * (week_known - sum(x["lost"] for x in known)) / week_known) if week_known else None},
            "average": round(sum(x["answers"] for x in studied) / len(studied)) if studied else 0,
            "streak": streak,
            "best": {"answers": best["answers"], "ago": best["ago"]} if best else None,
            "total": total,
        }

    def day(self, day_number: int) -> dict:
        days = self.data["days"]
        key = str(day_number)
        if key not in days:
            days[key] = copy.deepcopy(EMPTY_DAY)
            for other, d in days.items():
                if int(other) < day_number:
                    d.pop("paid_cards", None)  # only today's matter
        else:
            for k, v in EMPTY_DAY.items():
                if k not in days[key]:
                    days[key][k] = copy.deepcopy(v)
        return days[key]

    def set_setting(self, key: str, value: Any) -> None:
        if key not in DEFAULT_SETTINGS:
            raise KeyError(key)
        if key == "siege_daily_cap":
            value = max(20, min(250, int(value)))
        if key in ("sfx_volume", "amb_volume"):
            value = max(0.0, min(1.0, float(value)))
        if key == "portrait_zoom":
            value = round(max(1.0, min(3.0, float(value))), 2)
        if key == "portrait_focus_y":
            value = max(0, min(100, int(float(value))))
        if key == "portrait_backdrop" and value not in ("dark", "parchment"):
            raise ValueError("Unknown backdrop")
        if key == "camp_home" and value not in ("fire", "table"):
            raise ValueError("Unknown place")
        if key == "camp_power" and value not in ("full", "low"):
            raise ValueError("Unknown way to draw the camp")
        if key == "horror_effects" and value not in ("full", "reduced", "off"):
            raise ValueError("Unknown horror setting")
        if key == "answer_theme" and value not in ("lot", "lamps", *ANSWER_THEMES):
            raise ValueError("Unknown sound theme")
        if key == "answers_last":
            value = [t for t in value if t in ANSWER_THEMES][-2:]
        if key == "studies_commit" and value not in ("think", "short", "type"):
            raise ValueError("Unknown answer style")
        if key == "shelf_theme" and value not in ("lot", "plain", *SHELF_THEMES):
            raise ValueError("Unknown place to study in")
        if key == "shelf_lines" and value not in ("stay", "once", "none"):
            raise ValueError("Unknown way to show a finished constellation")
        if key == "studies_goal":
            value = int(value)
            if not 0 <= value <= 1000:
                raise ValueError("The daily goal must be between 0 and 1000 cards")
        if key == "studies_layout":
            raise ValueError("Use set_studies_layout")
        if key == "studies_filter":
            raise ValueError("Use set_studies_filter")
        if key == "text_size" and value not in ("s", "m", "l"):
            raise ValueError("Unknown text size")
        if key == "ui_zoom":
            value = int(value)
            if value not in UI_ZOOMS:
                raise ValueError("Unknown interface size")
        if key == "text_speed" and value not in ("slow", "normal", "fast", "instant"):
            raise ValueError("Unknown text speed")
        if key == "furigana_woven" and value not in ("hover", "always"):
            raise ValueError("Unknown furigana setting")
        if key == "portraits":
            raise ValueError("Use set_portrait_frame")
        self.settings[key] = value
        self.save()

    # ledger ----------------------------------------------------------------

    def record_answer(
        self,
        day_number: int,
        *,
        rating: str,
        reading_right: bool,
        typo: bool,
        override: bool,
        time_ms: int,
        momentum: int,
        siege_outcome: str | None = None,
        track: str = "language",
        studies_goal: int = 0,
        cid: int = 0,
        kind: str = "review",
        leech: bool = False,
        intro: bool = False,
        shield: bool = False,
        now: float | None = None,
    ) -> dict:
        """Write one answer into the ledger; returns the delta so it can be undone.

        Supplies (D59): each card pays once a day, the first time it is answered today,
        Again or Good alike. Kanji cards pay by the bundle (10 cards: 4 supplies if new,
        2 if reviews); medic's shelf cards by the crate (10 cards: 10 if new, 5 if
        reviews). A numeric studies goal pays STUDIES_GOAL_BONUS once. Nothing is lost by
        stopping halfway: the day's progress is saved after every answer.
        cid 0 (tests, old callers) counts every answer as a new card for the day.
        Respect: a frayed card answered right in a typed check. A self-grade never earns it (D74); on the
        shelf, meeting the same frayed card on FACED_DAYS different days does, whatever the grade.
        intro: a new word being introduced (the dossier), which is neither held nor lost.
        shield: the round shield took this lost reading for the streak; it leaves the satchel.
        """
        day = self.day(day_number)
        if not day["tracked"]:
            self._seed_tracks(day)
        effects.before_answer(day, day_number, self.data.get("last_day_played"))
        before = effects.snapshot(self.data, day)
        totals = self.data["totals"]
        studies = track == "studies"
        first = not cid or cid not in day["paid_cards"]
        value = paid = 0
        unit = False
        if first:
            if cid:
                day["paid_cards"].append(cid)
            prefix = "studies" if studies else "lang"
            size = STUDIES_CRATE if studies else LANG_BUNDLE
            if studies:
                value = STUDIES_NEW_TENTHS if kind == "new" else STUDIES_REVIEW_TENTHS
            else:
                value = LANG_NEW_TENTHS if kind == "new" else LANG_REVIEW_TENTHS
            day[prefix + "_cards"] += 1
            day[prefix + "_tenths"] += value
            if day[prefix + "_cards"] % size == 0:
                unit = True
                paid = day[prefix + "_tenths"] // 10
                day[prefix + "_tenths"] -= paid * 10
        goal = studies and first and studies_goal > 0 and not day["studies_completed"] and day["studies_cards"] >= studies_goal
        beaten = bool(leech and rating == "good" and reading_right and cid and cid not in day["beaten_cards"])
        faced_before = None
        if leech and studies and cid and not beaten and cid not in day["beaten_cards"]:
            faced = self.data["faced"].get(str(cid), [])
            if day_number not in faced:
                faced_before = list(faced)
                if len(faced) + 1 >= FACED_DAYS:
                    beaten = True
                    self.data["faced"].pop(str(cid), None)
                else:
                    self.data["faced"][str(cid)] = faced + [day_number]
        if beaten:
            day["beaten_cards"].append(cid)
        delta = {
            "day": day_number,
            "cid": cid,
            "first": first,
            "value": value,
            "unit": int(unit),
            "paid": paid,
            "track": track,
            "beaten": int(beaten),
            "faced_before": faced_before,
            "prev_track": self.data.get("last_track"),
            "answered": 1,
            "readings_right": int(reading_right),
            "typos_accepted": int(typo),
            "overrides": int(override),
            "time_ms": max(0, min(int(time_ms), 120_000)),
            "again": int(rating == "again"),
            "good": int(rating == "good"),
            "siege_kept": int(siege_outcome == "keep"),
            "siege_lost": int(siege_outcome == "lost"),
            "studies_answered": int(studies),
            ("studies" if studies else "lang") + "_again": int(rating == "again"),
            ("studies" if studies else "lang") + "_new": int(kind == "new" and first),
            "lang_intro": int(bool(intro) and not studies and rating == "again"),
            ("studies" if studies else "lang") + "_time_ms": max(0, min(int(time_ms), 120_000)),
            "studies_crates": int(unit and studies),
            "bundles": int(unit and not studies),
            "studies_goal": int(goal),
            "supplies": paid + (STUDIES_GOAL_BONUS if goal else 0),
            "watch_bonus": 0,
        }
        for key in TRACK_KEYS:
            day[key] += delta.get(key, 0)
        for key in ("answered", "readings_right", "typos_accepted", "overrides", "time_ms", "studies_answered"):
            totals[key] = totals.get(key, 0) + delta[key]
        day["supplies_earned"] += delta["supplies"]
        self.data["supplies"] += delta["supplies"]
        day["studies_crates"] += delta["studies_crates"]
        day["bundles"] += delta["bundles"]
        if goal:
            day["studies_completed"] = True
            totals["studies_sessions"] = totals.get("studies_sessions", 0) + 1
        if siege_outcome:
            self.data["siege"]["kept" if siege_outcome == "keep" else "lost"] += 1
        day["best_momentum"] = max(day["best_momentum"], momentum)
        totals["best_momentum"] = max(totals["best_momentum"], momentum)
        if self.data.get("last_day_played") != day_number:
            self.data["prev_day_played"] = self.data.get("last_day_played")
        self.data["last_day_played"] = day_number
        self.data["last_track"] = track
        extras = effects.after_answer(self.data, day, day_number, time.time() if now is None else now, first=first, unit=unit,
                                      paid=paid, leech=bool(leech), time_ms=delta["time_ms"], shield=shield)
        more = sum(e["n"] for e in extras)
        delta.update(extras=extras, before=before, supplies=delta["supplies"] + more)
        day["supplies_earned"] += more
        self.data["supplies"] += more
        self._undo_stack.append(delta)
        del self._undo_stack[:-50]
        self.save()
        return delta

    def undo_last_answer(self) -> None:
        if not self._undo_stack:
            return
        delta = self._undo_stack.pop()
        day = self.day(delta["day"])
        totals = self.data["totals"]
        for key in TRACK_KEYS:
            day[key] = max(0, day[key] - delta.get(key, 0))
        for key in ("answered", "readings_right", "typos_accepted", "overrides", "time_ms", "studies_answered"):
            totals[key] = max(0, totals.get(key, 0) - delta.get(key, 0))
        day["supplies_earned"] = max(0, day["supplies_earned"] - delta["supplies"])
        self.data["supplies"] = max(0, self.data["supplies"] - delta["supplies"])
        day["studies_crates"] = max(0, day["studies_crates"] - delta.get("studies_crates", 0))
        day["bundles"] = max(0, day["bundles"] - delta.get("bundles", 0))
        if delta.get("first", True):
            prefix = "studies" if delta.get("track") == "studies" else "lang"
            day[prefix + "_cards"] = max(0, day[prefix + "_cards"] - 1)
            day[prefix + "_tenths"] = max(0, day[prefix + "_tenths"] + 10 * delta.get("paid", 0) - delta.get("value", 0))
            cid = delta.get("cid")
            if cid and cid in day["paid_cards"]:
                day["paid_cards"].remove(cid)
        if delta.get("beaten") and delta.get("cid") in day["beaten_cards"]:
            day["beaten_cards"].remove(delta["cid"])
        if delta.get("faced_before") is not None:
            if delta["faced_before"]:
                self.data["faced"][str(delta["cid"])] = delta["faced_before"]
            else:
                self.data["faced"].pop(str(delta["cid"]), None)
        if delta.get("prev_track"):
            self.data["last_track"] = delta["prev_track"]
        if delta.get("broke_siege"):
            self._mend_siege()
        if delta.get("studies_goal"):
            day["studies_completed"] = False
            totals["studies_sessions"] = max(0, totals.get("studies_sessions", 0) - 1)
        if delta.get("watch_bonus"):
            day["watch_done"] = False
            day["watch_bonus"] = 0
            day["contract_completed"] = False
            totals["contracts_completed"] = max(0, totals.get("contracts_completed", 0) - 1)
        if delta["siege_kept"]:
            self.data["siege"]["kept"] = max(0, self.data["siege"]["kept"] - 1)
        if delta["siege_lost"]:
            self.data["siege"]["lost"] = max(0, self.data["siege"]["lost"] - 1)
        effects.restore(self.data, day, delta.get("before"))
        self.save()

    def complete_studies_goal(self, day_number: int) -> int:
        """The shelf is clear for today. Pays the goal bonus once, and ties it to the last
        answer so undoing that answer takes the bonus back too. Returns the bonus paid."""
        day = self.day(day_number)
        if day["studies_completed"] or day["studies_answered"] == 0:
            return 0
        day["studies_completed"] = True
        day["supplies_earned"] += STUDIES_GOAL_BONUS
        self.data["supplies"] += STUDIES_GOAL_BONUS
        totals = self.data["totals"]
        totals["studies_sessions"] = totals.get("studies_sessions", 0) + 1
        last = self._undo_stack[-1] if self._undo_stack else None
        if last and last["day"] == day_number and last.get("studies_answered"):
            last["supplies"] += STUDIES_GOAL_BONUS
            last["studies_goal"] = 1
        self.save()
        return STUDIES_GOAL_BONUS

    def break_siege(self, day_number: int) -> int:
        """The last word is counted. Pays SIEGE_BROKEN_BONUS once and ties the break to the last answer,
        so taking that answer back takes the break back too. Returns the bonus paid."""
        siege = self.data["siege"]
        if siege["broken_day"] is not None:
            return 0
        siege["broken_day"] = day_number
        self.data["phase"] = "campaign"
        self.day(day_number)["supplies_earned"] += SIEGE_BROKEN_BONUS
        self.data["supplies"] += SIEGE_BROKEN_BONUS
        last = self._undo_stack[-1] if self._undo_stack else None
        if last and last["day"] == day_number and (last["siege_kept"] or last["siege_lost"]):
            last["supplies"] += SIEGE_BROKEN_BONUS
            last["broke_siege"] = True
        self.save()
        return SIEGE_BROKEN_BONUS

    def _mend_siege(self) -> None:
        self.data["siege"]["broken_day"] = None
        self.data["phase"] = "siege"
        self.data["campaign"] = {"pool": None, "pool_day": None}

    # the medic's chest (D76) ------------------------------------------------------

    def shelf_days(self) -> int:
        """Days with at least a crate's worth of shelf cards. Showing up is what counts, not the grades."""
        return sum(1 for d in self.data["days"].values()
                   if max(d.get("studies_cards", 0), 0 if d.get("tracked") else d.get("studies_answered", 0)) >= SHELF_DAY_CARDS)

    def studies_today(self, day_number: int) -> dict:
        day = self.day(day_number)
        answered = day["studies_cards"]
        return {
            "answered": answered,
            "crates": day["studies_crates"],
            "to_next_crate": STUDIES_CRATE - answered % STUDIES_CRATE,
            "crate_size": STUDIES_CRATE,
            "crate_pay": STUDIES_CRATE_PAY,
            "crate_pay_review": STUDIES_CRATE_PAY * STUDIES_REVIEW_TENTHS // STUDIES_NEW_TENTHS,
            "goal": int(self.settings.get("studies_goal", 0)),
            "goal_bonus": STUDIES_GOAL_BONUS,
            "completed": bool(day["studies_completed"]),
            "minutes": int(day["time_ms"] // 60_000),  # any deck: the day's half hour (D67)
            "needed": STUDY_MINUTES,
            "worked": self._finished(day),
        }

    def lang_today(self, day_number: int) -> dict:
        day = self.day(day_number)
        cards = day["lang_cards"]
        return {
            "cards": cards,
            "bundles": day["bundles"],
            "to_next_bundle": LANG_BUNDLE - cards % LANG_BUNDLE,
            "bundle_size": LANG_BUNDLE,
            "bundle_pay": LANG_NEW_TENTHS,
            "bundle_pay_review": LANG_REVIEW_TENTHS,
            "watch_bonus": WATCH_BONUS,
            "watch_done": bool(day["watch_done"]),
        }

    def complete_watch(self, day_number: int) -> int:
        """Today's watch (or Siege share) is finished. Pays WATCH_BONUS once a day and ties
        it to the last answer, so undoing that answer takes the bonus back. Returns the bonus."""
        day = self.day(day_number)
        if day["watch_done"] or day["answered"] - day["studies_answered"] <= 0:
            return 0
        day["watch_done"] = True
        day["watch_bonus"] = WATCH_BONUS
        day["contract_completed"] = True
        day["supplies_earned"] += WATCH_BONUS
        self.data["supplies"] += WATCH_BONUS
        self.data["totals"]["contracts_completed"] = self.data["totals"].get("contracts_completed", 0) + 1
        last = self._undo_stack[-1] if self._undo_stack else None
        if last and last["day"] == day_number and not last.get("studies_answered"):
            last["supplies"] += WATCH_BONUS
            last["watch_bonus"] = WATCH_BONUS
        self.save()
        return WATCH_BONUS

    def spend(self, amount: int) -> None:
        if amount > self.data["supplies"]:
            raise ValueError("Not enough supplies.")
        self.data["supplies"] -= amount
        self.save()

    def set_studies_layout(self, note_type: str, field: str, role: str | None) -> dict:
        if role not in STUDIES_ROLES and role not in (None, "auto"):
            raise ValueError("Unknown field role")
        layout = self.settings["studies_layout"].setdefault(str(note_type), {})
        if role in (None, "auto"):
            layout.pop(str(field), None)
        else:
            layout[str(field)] = role
        if not layout:
            self.settings["studies_layout"].pop(str(note_type), None)
        self.save()
        return dict(self.settings["studies_layout"].get(str(note_type), {}))

    def set_studies_filter(self, did: int, stars: Any = None, topics: Any = None, first: Any = None) -> dict:
        """What comes up on the shelf from one deck. None leaves a part as it is, an empty list means everything."""
        kept = self.settings["studies_filter"]
        new = shelf.clean({**kept.get(str(did), {}), **{k: v for k, v in (("stars", stars), ("topics", topics), ("first", first)) if v is not None}})
        kept.pop(str(did), None)
        if shelf.active(new):
            kept[str(did)] = new
        self.save()
        return new

    # Hoederer's meters (D60) -----------------------------------------------------

    @staticmethod
    def _finished(day: dict) -> bool:
        """A day's work (D67): 30 minutes of answers on any deck (each answer counts at most
        2 minutes), or the day's watch or Siege share finished. Days from before v0.7 count a
        Siege share of 100+."""
        return bool(
            day.get("time_ms", 0) >= STUDY_MINUTES * 60_000
            or day.get("watch_done") or day.get("contract_completed")
            or day.get("siege_kept", 0) + day.get("siege_lost", 0) >= 100
        )

    def study_today(self, day_number: int) -> dict:
        day = self.day(day_number)
        return {"minutes": int(day["time_ms"] // 60_000), "needed": STUDY_MINUTES, "done": self._finished(day)}

    def meters(self, today: int) -> dict:
        """Trust, Respect and Bond, recomputed from the ledger and the story every time.

        Trust: +1 for each day's work (D67: 30 minutes on any deck, or the watch or Siege
        share finished). After 3 or more
        missed days in a row it drops by one per day beyond the second, and the first
        finished day back counts double. Never below zero.
        Respect: 5 for breaking the Siege, +1 for each frayed word beaten in a typed check (once
        per card per day), +1 for a frayed shelf card met on three days. Never falls. Never from
        speed, card counts or self-grades.
        Bond: the story's own bond variable (time with him, replies, choices).
        """
        days = sorted(int(k) for k, d in self.data["days"].items() if int(k) <= today and self._finished(d))
        trust, prev = 0, None
        for d in days:
            if prev is not None and d - prev - 1 >= 3:
                trust = max(0, trust - (d - prev - 3)) + 1
            trust += 1
            prev = d
        if prev is not None and today - prev - 1 >= 3:
            trust = max(0, trust - (today - prev - 3))
        beaten = sum(len(d.get("beaten_cards", [])) for d in self.data["days"].values())
        respect = (5 if self.data["siege"].get("broken_day") is not None else 0) + beaten
        try:
            bond = int(self.data["story"]["vars"].get("bond", 0) or 0)
        except (TypeError, ValueError):
            bond = 0
        return {"trust": trust, "respect": respect, "bond": max(0, bond)}

    def add_bonus(self, day_number: int, amount: int) -> None:
        day = self.day(day_number)
        day["supplies_earned"] += amount
        self.data["supplies"] += amount
        self.save()

    def clarity(self, today: int, share_done: bool = False) -> dict:
        """Luke's clarity (0-100) from how regularly the player studies.

        Drops 15 per missed day; a finished day's work (D67, or the shelf's goal) brings it back to 92 or
        more, a solid partial session to 75 or more. Tier 0 = clear, 3 = worst.
        Volume does not matter, regularity does.
        """
        last = self.data.get("last_day_played")
        prev = self.data.get("prev_day_played")
        if last is None:
            return {"value": 100, "tier": 0, "missed": 0}
        if last == today:
            missed = today - prev - 1 if prev is not None else 0
        else:
            missed = today - last - 1
        missed = max(0, missed)
        value = 100 - 15 * missed
        if last == today:
            day = self.day(today)
            if share_done or self._finished(day) or day.get("studies_completed"):  # a day's work on any deck (D67)
                value = max(value, 92)
            elif day["answered"] >= 20:
                value = max(value, 75)
            else:
                value += 10
        value = max(0, min(100, value))
        tier = 0 if value >= 80 else 1 if value >= 55 else 2 if value >= 35 else 3
        return {"value": value, "tier": tier, "missed": missed}

    def portrait_frame(self, slot: str) -> dict:
        frame = dict(PORTRAIT_FRAME_DEFAULT)
        frame.update(self.settings["portraits"].get(slot, {}))
        return frame

    def set_portrait_frame(self, slot: str, frame: dict | None) -> dict:
        if frame is None:
            self.settings["portraits"].pop(slot, None)
            self.save()
            return self.portrait_frame(slot)
        backdrop = frame.get("backdrop", "dark")
        if backdrop not in ("dark", "parchment", "none"):
            raise ValueError("Unknown backdrop")
        clean = {
            "zoom": round(max(1.0, min(4.0, float(frame.get("zoom", 1.0)))), 3),
            "x": round(max(0.0, min(100.0, float(frame.get("x", 50)))), 2),
            "y": round(max(0.0, min(100.0, float(frame.get("y", 15)))), 2),
            "backdrop": backdrop,
        }
        self.settings["portraits"][slot] = clean
        self.save()
        return dict(clean)

    def set_player(self, name: str, name_jp: str) -> dict:
        name = " ".join(str(name or "").split())[:24]
        name_jp = "".join(str(name_jp or "").split())[:12]
        if not name:
            raise ValueError("Your name can't be empty.")
        if not name_jp or not all("\u3040" <= ch <= "\u30ff" for ch in name_jp):
            raise ValueError("Write the name in the tongue in kana (katakana or hiragana).")
        self.data["player"]["name"] = name
        self.data["player"]["name_jp"] = name_jp
        self.save()
        return dict(self.data["player"])

    def halls_seen(self, what: str, today: int) -> None:
        if not (0 < len(what) <= 16 and what.isalpha()):
            raise ValueError("Unknown name.")
        seen = self.data["halls"]["seen"]
        if what in seen or len(seen) < 90:
            seen[what] = int(today)
            self.save()

    def halls_deep(self, today: int, episodes: int) -> float:
        """How far in one is, 0 to 1: the days on which kanji were answered so far, and the episodes seen (D109). It only grows,
        slowly, and never goes by how the answers were."""
        days = sum(1 for k, d in self.data["days"].items() if int(k) <= today and self.track_day(d)["language"]["answers"] > 0)
        return round(0.55 * (1 - math.exp(-days / 14)) + 0.45 * min(1.0, episodes / 45), 3)

    def add_alt_reading(self, note_id: int, reading: str) -> None:
        bucket = self.data["alt_readings"].setdefault(str(note_id), [])
        if reading and reading not in bucket:
            bucket.append(reading)
        self.save()

    def alt_readings(self, note_id: int) -> list[str]:
        return list(self.data["alt_readings"].get(str(note_id), []))
