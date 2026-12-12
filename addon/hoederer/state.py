"""The game's own save file: settings, ledger, Siege progress, flags.

Kept separate from Anki's collection. Removing the add-on leaves cards untouched.
Writes are atomic (temp file + replace) and a rolling daily copy is kept.
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import time
from typing import Any

SCHEMA_VERSION = 1
BACKUPS_KEPT = 10

DEFAULT_SETTINGS: dict[str, Any] = {
    "deck": "",  # empty = auto-detect
    "siege_daily_cap": 150,
    "context_on_prompt": True,
    "autoplay_word_audio": True,
    "autoplay_sentence_audio": False,
    "sfx_volume": 0.5,
    "quick_mode": False,
    "reduce_motion": False,
    "field_overrides": {},  # note type name -> {role: field}
    "portrait_zoom": 1.0,
    "portrait_focus_y": 15,
    "portrait_backdrop": "dark",  # dark | parchment
    "horror_effects": "full",  # full | reduced | off
    "studies_deck": "",  # a non-Japanese deck (or parent deck) for the studies mode
    "studies_commit": "type",  # type | think: how long answers are committed before the reveal
    "portraits": {},  # slot -> {"zoom", "x", "y", "backdrop"}: framing for each portrait image
    "text_size": "m",  # s | m | l: story and speech text
    "text_speed": "normal",  # slow | normal | fast | instant: how story lines appear
    "furigana_woven": "hover",  # hover | always: furigana on known words woven into English lines
}

PORTRAIT_FRAME_DEFAULT = {"zoom": 1.0, "x": 50, "y": 15, "backdrop": "dark"}

DEFAULT_STATE: dict[str, Any] = {
    "version": SCHEMA_VERSION,
    "created": None,
    "settings": DEFAULT_SETTINGS,
    "phase": "unset",  # unset -> siege -> campaign
    "stage": 1,
    "player": {"name": "Luke", "name_jp": "ルーク"},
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
    },
    "story": {
        "seen": {},  # scene id -> anki day it was first played
        "vars": {},  # the story's saved variables (choices and flags)
        "met": [],  # characters met, for the Customize screen
        "last_paced_day": None,
    },
    "alt_readings": {},  # note id (str) -> [extra accepted readings]
    "lines_recent": {},  # line key -> recently used indexes
}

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
    "studies_completed": False,
}


def _merge(defaults: dict, loaded: dict) -> dict:
    out = copy.deepcopy(defaults)
    for key, value in loaded.items():
        if key in out and isinstance(out[key], dict) and isinstance(value, dict) and key not in ("days", "alt_readings", "lines_recent", "field_overrides", "portraits", "seen", "vars"):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


class GameState:
    def __init__(self, folder: str) -> None:
        self.folder = folder
        self.path = os.path.join(folder, "save.json")
        self.backup_dir = os.path.join(folder, "save_backups")
        os.makedirs(self.folder, exist_ok=True)
        self.data = self._load()
        self._migrate()
        self._undo_stack: list[dict] = []

    # persistence -----------------------------------------------------------

    def _load(self) -> dict:
        if os.path.exists(self.path):
            try:
                with open(self.path, encoding="utf-8") as f:
                    loaded = json.load(f)
                return _merge(DEFAULT_STATE, loaded)
            except (OSError, ValueError):
                # keep the broken file for inspection, start from the newest backup
                shutil.copy(self.path, self.path + f".broken-{int(time.time())}")
                restored = self._newest_backup()
                if restored is not None:
                    return _merge(DEFAULT_STATE, restored)
        data = copy.deepcopy(DEFAULT_STATE)
        data["created"] = int(time.time())
        return data

    def _migrate(self) -> None:
        """Older saves kept one portrait framing in flat settings; move it to the hoederer slot."""
        st = self.data["settings"]
        if "hoederer" not in st["portraits"] and (
            st.get("portrait_zoom", 1.0) != 1.0 or st.get("portrait_focus_y", 15) != 15 or st.get("portrait_backdrop", "dark") != "dark"
        ):
            st["portraits"]["hoederer"] = {
                "zoom": float(st.get("portrait_zoom", 1.0)),
                "x": 50,
                "y": int(st.get("portrait_focus_y", 15)),
                "backdrop": st.get("portrait_backdrop", "dark"),
            }

    def _newest_backup(self) -> dict | None:
        if not os.path.isdir(self.backup_dir):
            return None
        files = sorted(f for f in os.listdir(self.backup_dir) if f.endswith(".json"))
        for name in reversed(files):
            try:
                with open(os.path.join(self.backup_dir, name), encoding="utf-8") as f:
                    return json.load(f)
            except (OSError, ValueError):
                continue
        return None

    def save(self) -> None:
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)
        self._rolling_backup()

    def _rolling_backup(self) -> None:
        os.makedirs(self.backup_dir, exist_ok=True)
        name = time.strftime("save-%Y%m%d.json")
        shutil.copy(self.path, os.path.join(self.backup_dir, name))
        files = sorted(f for f in os.listdir(self.backup_dir) if f.endswith(".json"))
        for old in files[:-BACKUPS_KEPT]:
            try:
                os.remove(os.path.join(self.backup_dir, old))
            except OSError:
                pass

    # accessors -------------------------------------------------------------

    @property
    def settings(self) -> dict:
        return self.data["settings"]

    def day(self, day_number: int) -> dict:
        days = self.data["days"]
        key = str(day_number)
        if key not in days:
            days[key] = copy.deepcopy(EMPTY_DAY)
        else:
            for k, v in EMPTY_DAY.items():
                days[key].setdefault(k, v)
        return days[key]

    def set_setting(self, key: str, value: Any) -> None:
        if key not in DEFAULT_SETTINGS:
            raise KeyError(key)
        if key == "siege_daily_cap":
            value = max(100, min(250, int(value)))
        if key == "sfx_volume":
            value = max(0.0, min(1.0, float(value)))
        if key == "portrait_zoom":
            value = round(max(1.0, min(3.0, float(value))), 2)
        if key == "portrait_focus_y":
            value = max(0, min(100, int(float(value))))
        if key == "portrait_backdrop" and value not in ("dark", "parchment"):
            raise ValueError("Unknown backdrop")
        if key == "horror_effects" and value not in ("full", "reduced", "off"):
            raise ValueError("Unknown horror setting")
        if key == "studies_commit" and value not in ("type", "think"):
            raise ValueError("Unknown commit style")
        if key == "text_size" and value not in ("s", "m", "l"):
            raise ValueError("Unknown text size")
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
    ) -> dict:
        """Write one answer into the ledger; returns the delta so it can be undone."""
        day = self.day(day_number)
        totals = self.data["totals"]
        delta = {
            "day": day_number,
            "answered": 1,
            "readings_right": int(reading_right),
            "typos_accepted": int(typo),
            "overrides": int(override),
            "time_ms": max(0, min(int(time_ms), 120_000)),
            "again": int(rating == "again"),
            "good": int(rating == "good"),
            "siege_kept": int(siege_outcome == "keep"),
            "siege_lost": int(siege_outcome == "lost"),
            "studies_answered": int(track == "studies"),
            # language answers pay per card; studies pay once, when the session is finished
            "supplies": 0 if track == "studies" else 1,
        }
        for key in ("answered", "readings_right", "typos_accepted", "overrides", "time_ms", "again", "good", "siege_kept", "siege_lost", "studies_answered"):
            day[key] += delta[key]
        for key in ("answered", "readings_right", "typos_accepted", "overrides", "time_ms", "studies_answered"):
            totals[key] = totals.get(key, 0) + delta[key]
        day["supplies_earned"] += delta["supplies"]
        self.data["supplies"] += delta["supplies"]
        if siege_outcome:
            self.data["siege"]["kept" if siege_outcome == "keep" else "lost"] += 1
        day["best_momentum"] = max(day["best_momentum"], momentum)
        totals["best_momentum"] = max(totals["best_momentum"], momentum)
        if self.data.get("last_day_played") != day_number:
            self.data["prev_day_played"] = self.data.get("last_day_played")
        self.data["last_day_played"] = day_number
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
        for key in ("answered", "readings_right", "typos_accepted", "overrides", "time_ms", "again", "good", "siege_kept", "siege_lost", "studies_answered"):
            day[key] = max(0, day[key] - delta.get(key, 0))
        for key in ("answered", "readings_right", "typos_accepted", "overrides", "time_ms", "studies_answered"):
            totals[key] = max(0, totals.get(key, 0) - delta.get(key, 0))
        day["supplies_earned"] = max(0, day["supplies_earned"] - delta["supplies"])
        self.data["supplies"] = max(0, self.data["supplies"] - delta["supplies"])
        if delta["siege_kept"]:
            self.data["siege"]["kept"] = max(0, self.data["siege"]["kept"] - 1)
        if delta["siege_lost"]:
            self.data["siege"]["lost"] = max(0, self.data["siege"]["lost"] - 1)
        self.save()

    def add_bonus(self, day_number: int, amount: int) -> None:
        day = self.day(day_number)
        day["supplies_earned"] += amount
        self.data["supplies"] += amount
        self.save()

    def clarity(self, today: int, share_done: bool = False) -> dict:
        """Luke's clarity (0-100) from how regularly the player studies.

        Drops 15 per missed day; a finished day's work brings it back to 92 or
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
            if share_done or day["contract_completed"] or day.get("studies_completed"):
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

    def add_alt_reading(self, note_id: int, reading: str) -> None:
        bucket = self.data["alt_readings"].setdefault(str(note_id), [])
        if reading and reading not in bucket:
            bucket.append(reading)
        self.save()

    def alt_readings(self, note_id: int) -> list[str]:
        return list(self.data["alt_readings"].get(str(note_id), []))
