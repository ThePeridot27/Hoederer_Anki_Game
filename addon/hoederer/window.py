"""The game window: an AnkiWebView plus the bridge between the page and the engine."""

from __future__ import annotations

import json
import os
import time
import traceback
from typing import Any

import aqt
from aqt import mw as _mw
from aqt.qt import QDialog, QFileDialog, Qt, QVBoxLayout
from aqt.utils import tooltip
from aqt.webview import AnkiWebView

from . import portraits
from .engine import Engine, GameError
from .lines import Lines
from .state import GameState
from .story import StoryBook

ADDON_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER_FILES = os.path.join(ADDON_ROOT, "user_files")
WEB = os.path.join(ADDON_ROOT, "web")
VERSION = "0.6.0 (M0 + Act I, reviewed)"


def addon_dir_name() -> str:
    return os.path.basename(ADDON_ROOT)


class GameWindow(QDialog):
    instance: "GameWindow | None" = None

    def __init__(self, mw) -> None:
        super().__init__(None, Qt.WindowType.Window)
        self.mw = mw
        self.setWindowTitle("A Spared Life — Hoederer's camp")
        self.setMinimumSize(960, 680)
        self.resize(1280, 860)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.web = AnkiWebView(self, title="hoederer_camp")
        layout.addWidget(self.web)

        self.state = GameState(USER_FILES)
        self.engine = Engine(mw.col, self.state)
        self.lines = Lines(os.path.join(ADDON_ROOT, "content", "lines_m1.json"), self.state)
        self.story = StoryBook(os.path.join(ADDON_ROOT, "story", "story.sealed"), self.state)
        self._last_dir = os.path.expanduser("~")
        self._studies_session = 0  # cards answered in the current studies session
        if self.state.data["phase"] == "unset":
            self.state.data["phase"] = "siege" if self.engine.siege_pool() else "campaign"
            self.state.save()

        self.web.set_bridge_command(self._on_bridge, self)
        base = f"/_addons/{addon_dir_name()}/web/"
        with open(os.path.join(WEB, "body.html"), encoding="utf-8") as f:
            body = f.read()
        self.web.stdHtml(
            body,
            css=[base + "css/fonts.css", base + "css/game.css"],
            js=[
                base + "vendor/wanakana.min.js",
                base + "vendor/ink.js",
                base + "js/bridge.js",
                base + "js/checker.js",
                base + "js/sfx.js",
                base + "js/embers.js",
                base + "js/unease.js",
                base + "js/scene.js",
                base + "js/app.js",
            ],
            context=self,
            default_css=False,
        )
        # AnkiWebView queues eval() until the page reports domDone, then runs it.
        self.web.eval(f"Game.boot({json.dumps(self._boot_payload())})")

    # lifecycle -------------------------------------------------------------

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt name)
        try:
            self.state.save()
        finally:
            GameWindow.instance = None
            try:
                self.mw.reset()
            except Exception:
                self.mw.moveToState("deckBrowser")
        super().closeEvent(event)

    def reject(self) -> None:  # Esc is handled inside the page (pause menu)
        pass

    # bridge ----------------------------------------------------------------

    def _on_bridge(self, message: str) -> Any:
        if message in ("domDone", "close"):  # Anki's built-in Esc handler; the page owns Esc
            return None
        try:
            request = json.loads(message)
            handler = getattr(self, "cmd_" + request.pop("cmd").replace(".", "_"))
            return handler(**request)
        except GameError as err:
            return {"error": str(err)}
        except Exception as err:  # keep the window alive, log the details
            self._log_error(message)
            return {"error": f"Something went wrong ({type(err).__name__}). Details saved to error.log."}

    def _log_error(self, message: str) -> None:
        with open(os.path.join(USER_FILES, "error.log"), "a", encoding="utf-8") as f:
            f.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} v{VERSION} {message[:300]}\n")
            f.write(traceback.format_exc())

    def cmd_log(self, message: str = "", stack: str = "", where: str = "") -> dict[str, Any]:
        """Errors from the page itself (JavaScript), so they end up in error.log too."""
        with open(os.path.join(USER_FILES, "error.log"), "a", encoding="utf-8") as f:
            f.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} v{VERSION} page error ({str(where)[:40]})\n")
            f.write(str(message)[:500] + "\n" + str(stack)[:3000] + "\n")
        return {"ok": True}

    def _boot_payload(self) -> dict[str, Any]:
        return {"version": VERSION, **self.cmd_camp()}

    # commands: camp ------------------------------------------------------------

    def cmd_camp(self) -> dict[str, Any]:
        today = self.engine.today()
        last = self.state.data.get("last_day_played")
        phase = self.state.data["phase"]
        siege = self.engine.siege_status()
        share_done = phase == "siege" and siege["started"] and siege["today"] >= siege["cap"]
        clarity = self.state.clarity(today, share_done=share_done)
        away = today - last - 1 if last is not None and last < today else 0
        returning_key = "returning_long" if away >= 3 else "returning" if away >= 1 else None
        if phase == "siege":
            if not siege["started"]:
                line = ""
            elif siege["today"] >= siege["cap"]:
                line = self.lines.pick("siege_capped")
            else:
                line = self.lines.pick(returning_key) if returning_key else self.lines.pick("siege_briefing", remaining=siege["remaining"], cap=siege["cap"])
        else:
            counts = self.engine.contract_counts()
            total = sum(counts.values())
            if returning_key:
                line = self.lines.pick(returning_key)
            else:
                line = self.lines.pick("contract_briefing", total=total, **counts) if total else self.lines.pick("contract_empty")
        return {
            "phase": phase,
            "deck": self.engine.deck_name(),
            "decks": self.engine.deck_names(),
            "today": today,
            "day_ledger": self.state.day(today),
            "totals": self.state.data["totals"],
            "supplies": self.state.data["supplies"],
            "siege": siege,
            "siege_intro": self.lines.sequence("siege_intro"),
            "counts": self.engine.contract_counts() if phase != "siege" else None,
            "settings": self.state.settings,
            "line": line,
            "portraits": self._portraits(),
            "player": dict(self.state.data["player"]),
            "stage": self.state.data.get("stage", 1),
            "story": self.story.payload(today, siege),
            "ledger": self.engine.ledger(14),
            "clarity": clarity,
            "studies": self._studies_info(),
        }

    def cmd_settings_set(self, key: str, value: Any) -> dict[str, Any]:
        if key in ("deck", "studies_deck") and value and value not in self.engine.deck_names():
            raise GameError("No deck with that name.")
        if key == "studies_deck" and value and value == self.engine.deck_name():
            raise GameError("That is your language deck. Pick another deck for your studies.")
        self.state.set_setting(key, value)
        return {"settings": self.state.settings}

    # commands: story -------------------------------------------------------------

    def cmd_story_load(self) -> dict[str, Any]:
        if not self.story.available:
            raise GameError("The story files are missing or damaged. Reinstall the add-on.")
        return {"story": self.story.story_json(), "scenes": self.story.scenes, "vars": self.story.data.get("vars", [])}

    def cmd_story_known(self) -> dict[str, Any]:
        return {"known": self.engine.known_words(self.story.woven_words().keys())}

    def cmd_story_done(self, id: str, vars: dict | None = None, met: list | None = None, replay: bool = False) -> dict[str, Any]:  # noqa: A002
        if not replay or self.story.revised(str(id)):
            # a replay of a rewritten scene records its new choices; other replays change nothing
            self.story.mark_seen(str(id), self.engine.today(), vars or {}, met or [])
        siege = self.engine.siege_status()
        return {"story": self.story.payload(self.engine.today(), siege), "stage": self.state.data.get("stage", 1)}

    # commands: customize ------------------------------------------------------------

    def _portraits(self) -> dict[str, Any]:
        folder = os.path.join(USER_FILES, "portraits")
        frames = {slot: self.state.portrait_frame(slot) for slot in portraits.SLOTS}
        return portraits.listing(folder, f"/_addons/{addon_dir_name()}/user_files/portraits", frames)

    def cmd_portrait_choose(self, slot: str, path: str | None = None) -> dict[str, Any]:
        try:
            portraits.check_slot(slot)
            if not path:
                path, _ = QFileDialog.getOpenFileName(
                    self, "Choose a portrait", self._last_dir, "Images (*.png *.jpg *.jpeg *.webp *.gif)"
                )
                if not path:
                    return {"cancelled": True, "portraits": self._portraits()}
                self._last_dir = os.path.dirname(path)
            portraits.install(os.path.join(USER_FILES, "portraits"), slot, path)
        except portraits.PortraitError as err:
            raise GameError(str(err)) from err
        self.state.set_portrait_frame(slot, None)  # a new image starts with default framing
        return {"portraits": self._portraits()}

    def cmd_portrait_remove(self, slot: str) -> dict[str, Any]:
        try:
            portraits.remove(os.path.join(USER_FILES, "portraits"), slot)
        except portraits.PortraitError as err:
            raise GameError(str(err)) from err
        self.state.set_portrait_frame(slot, None)
        return {"portraits": self._portraits()}

    def cmd_portrait_frame(self, slot: str, frame: dict | None = None) -> dict[str, Any]:
        try:
            portraits.check_slot(slot)
            saved = self.state.set_portrait_frame(slot, frame)
        except (portraits.PortraitError, ValueError, TypeError) as err:
            raise GameError(str(err)) from err
        return {"frame": saved}

    def cmd_player_set(self, name: str, name_jp: str) -> dict[str, Any]:
        try:
            return {"player": self.state.set_player(name, name_jp)}
        except ValueError as err:
            raise GameError(str(err)) from err

    # commands: Siege -------------------------------------------------------------

    def cmd_siege_begin(self) -> dict[str, Any]:
        def backup() -> None:
            self.mw.create_backup_now()

        status = self.engine.siege_begin(backup)
        self.state.data["siege"]["intro_seen"] = True
        self.state.save()
        return {"status": status}

    def cmd_siege_next(self) -> dict[str, Any]:
        res = self.engine.siege_next()
        if res["done"]:
            day = self.state.day(self.engine.today())
            if res["broken"]:
                res["lines"] = self.lines.sequence("siege_broken")
                self.state.add_bonus(self.engine.today(), 25)
            else:
                kept, lost = day["siege_kept"], day["siege_lost"]
                if kept + lost and kept >= 2 * lost:
                    key = "siege_debrief_mostly_kept"
                elif kept + lost and lost >= 2 * kept:
                    key = "siege_debrief_mostly_lost"
                else:
                    key = "siege_debrief"
                res["line"] = self.lines.pick(key)
            res["day_ledger"] = day
        return res

    def cmd_siege_answer(self, cid: int, outcome: str, meta: dict) -> dict[str, Any]:
        result = self.engine.siege_answer(int(cid), outcome)
        self._record(meta, rating="good" if outcome == "keep" else "again", siege_outcome=outcome)
        if result.get("leech"):
            result["line"] = self.lines.pick("leech")
        return result

    # commands: contract ----------------------------------------------------------

    def cmd_contract_next(self) -> dict[str, Any]:
        res = self.engine.contract_next()
        if res["done"]:
            day = self.state.day(self.engine.today())
            if day["answered"] and not day["contract_completed"]:
                day["contract_completed"] = True
                self.state.data["totals"]["contracts_completed"] += 1
                self.state.add_bonus(self.engine.today(), 10)
            rough = day["answered"] and day["again"] > day["good"] * 0.35
            if res.get("later"):
                res["line"] = self.lines.pick("contract_later")
            elif not day["answered"]:
                res["line"] = self.lines.pick("contract_empty")
            else:
                res["line"] = self.lines.pick("contract_debrief_rough" if rough else "contract_debrief")
            res["day_ledger"] = day
        return res

    def cmd_contract_answer(self, cid: int, rating: str, meta: dict) -> dict[str, Any]:
        if rating not in ("again", "good"):
            raise GameError("Only Again and Good are used.")
        result = self.engine.contract_answer(int(cid), rating)
        self._record(meta, rating=rating)
        if result.get("leech"):
            result["line"] = self.lines.pick("leech")
        return result

    # commands: studies -------------------------------------------------------------

    def _studies_info(self) -> dict[str, Any]:
        name = self.engine.studies_deck_name()
        info: dict[str, Any] = {
            "deck": name,
            "counts": self.engine.studies_counts() if name else None,
            "today": self.state.studies_today(self.engine.today()),
            "commit": self.state.settings.get("studies_commit", "think"),
        }
        if name:
            info["limits"] = self.engine.deck_limits(name)
        return info

    def cmd_studies_plan(self, goal: Any = None, commit: str | None = None, new: Any = None, review: Any = None) -> dict[str, Any]:
        """The medic's shelf planner: today's goal, answer style, and Anki's today-only limits."""
        try:
            if goal is not None:
                self.state.set_setting("studies_goal", goal)
            if commit is not None:
                self.state.set_setting("studies_commit", commit)
        except (KeyError, ValueError, TypeError) as err:
            raise GameError(str(err)) from err
        name = self.engine.studies_deck_name()
        if name and (new is not None or review is not None):
            self.engine.set_today_limits(name, new=new, review=review)
        return {"studies": self._studies_info(), "settings": self.state.settings}

    def cmd_studies_next(self) -> dict[str, Any]:
        res = self.engine.studies_next()
        today = self.engine.today()
        if res["done"]:
            bonus = 0
            if not res.get("later"):
                # the shelf is clear for today: that reaches today's goal, whatever it is
                # (a number goal larger than the shelf can't be reached any other way)
                bonus = self.state.complete_studies_goal(today)
            sitting = self._studies_session
            self._studies_session = 0
            res["bonus"] = bonus
            res["cards"] = sitting
            if res.get("later"):
                res["line"] = self.lines.pick("studies_later")
            elif sitting or bonus:
                res["line"] = self.lines.pick("studies_debrief")
            else:
                res["line"] = self.lines.pick("studies_empty")
            res["day_ledger"] = self.state.day(today)
        res["today"] = self.state.studies_today(today)
        return res

    def cmd_studies_answer(self, cid: int, rating: str, meta: dict) -> dict[str, Any]:
        if rating not in ("again", "good"):
            raise GameError("Only Again and Good are used.")
        result = self.engine.studies_answer(int(cid), rating)
        delta = self._record(meta, rating=rating, track="studies")
        self._studies_session += 1
        result["paid"] = delta["supplies"]
        result["crate"] = bool(delta["studies_crates"])
        result["goal"] = bool(delta["studies_goal"])
        result["today"] = self.state.studies_today(self.engine.today())
        if result.get("leech"):
            result["line"] = self.lines.pick("studies_leech")
        return result

    def cmd_studies_layout(self, note_type: str, field: str, role: str | None = None) -> dict[str, Any]:
        try:
            self.state.set_studies_layout(note_type, field, role)
        except ValueError as err:
            raise GameError(str(err)) from err
        return {"card": self.engine.refresh_current()}

    def cmd_fell_back(self) -> dict[str, Any]:
        # nothing is lost by stopping: studies pay by the crate, and today's count is saved
        self._studies_session = 0
        return {"line": self.lines.pick("fell_back"), "day_ledger": self.state.day(self.engine.today()),
                "today": self.state.studies_today(self.engine.today())}

    def _record(self, meta: dict, rating: str, siege_outcome: str | None = None, track: str = "language") -> dict:
        delta = self.state.record_answer(
            self.engine.today(),
            rating=rating,
            reading_right=bool(meta.get("reading_right")),
            typo=bool(meta.get("typo")),
            override=bool(meta.get("override")),
            time_ms=int(meta.get("time_ms") or 0),
            momentum=int(meta.get("momentum") or 0),
            siege_outcome=siege_outcome,
            track=track,
            studies_goal=int(self.state.settings.get("studies_goal", 0)) if track == "studies" else 0,
        )
        reading = (meta.get("accept_reading") or "").strip()
        if meta.get("override") and reading and meta.get("nid"):
            self.state.add_alt_reading(int(meta["nid"]), reading)
        return delta

    # commands: card tools --------------------------------------------------------

    def cmd_undo(self) -> dict[str, Any]:
        name = self.engine.undo()
        last = self.state._undo_stack[-1] if self.state._undo_stack else None
        self.state.undo_last_answer()
        if last and last.get("studies_answered"):
            self._studies_session = max(0, self._studies_session - 1)
        return {"undone": name, "refund": last["supplies"] if last else 0, "today": self.state.studies_today(self.engine.today())}

    def cmd_card_bury(self, cid: int) -> dict[str, Any]:
        self.engine.bury(int(cid))
        return {"ok": True}

    def cmd_card_suspend(self, cid: int) -> dict[str, Any]:
        self.engine.suspend(int(cid))
        return {"ok": True}

    def cmd_card_flag(self, cid: int) -> dict[str, Any]:
        return {"flag": self.engine.toggle_flag(int(cid))}

    def cmd_card_edit(self, cid: int) -> dict[str, Any]:
        aqt.dialogs.open("Browser", self.mw, search=(f"cid:{int(cid)}",))
        tooltip("Edit the card, then come back to the camp.", parent=self)
        return {"ok": True}

    def cmd_card_refresh(self) -> dict[str, Any]:
        return {"card": self.engine.refresh_current()}

    def cmd_open_portraits(self) -> dict[str, Any]:
        from aqt.utils import openFolder

        folder = os.path.join(USER_FILES, "portraits")
        os.makedirs(folder, exist_ok=True)
        openFolder(folder)
        return {"ok": True}

    def cmd_quit(self) -> None:
        self.close()


def open_game(mw=None) -> None:
    mw = mw or _mw
    if not mw.col:
        return
    if GameWindow.instance is not None:
        GameWindow.instance.show()
        GameWindow.instance.raise_()
        GameWindow.instance.activateWindow()
        return
    if mw.state == "review":
        mw.moveToState("deckBrowser")
    GameWindow.instance = GameWindow(mw)
    GameWindow.instance.show()


def close_game() -> None:
    if GameWindow.instance is not None:
        GameWindow.instance.close()
