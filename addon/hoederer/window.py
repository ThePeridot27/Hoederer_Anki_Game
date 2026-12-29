"""The game window: an AnkiWebView plus the bridge between the page and the engine."""

from __future__ import annotations

import json
import os
import time
import traceback
from typing import Any

import aqt
from aqt import mw as _mw
from aqt.qt import QColor, QDialog, QFileDialog, Qt, QTimer, QVBoxLayout, QWebEngineSettings
from aqt.utils import restoreGeom, saveGeom, tooltip
from aqt.webview import AnkiWebView

from . import camp, chest, effects, portraits, stores
from .engine import Engine, GameError
from .lines import Lines, part_of_day
from .reflection import Reflection
from .state import ANSWER_THEMES, GameState, SaveError
from .story import StoryBook

ADDON_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER_FILES = os.path.join(ADDON_ROOT, "user_files")
WEB = os.path.join(ADDON_ROOT, "web")
VERSION = "0.30.0 (Four Places to Study)"
MIN_SIZE = (820, 520)  # fits a 1366 x 768 laptop at 125% scaling
DESIGN = (1280, 720)  # the window size the page is laid out for; everything scales from it (D81)
GEOMETRY_KEY = "hoederer_camp"
STAGE_GATES = {  # D45, tuned in M3 (D60): leg opened + Trust, Respect, Bond
    3: {"leg": 4, "trust": 15, "respect": 5, "bond": 0},
    4: {"leg": 8, "trust": 40, "respect": 15, "bond": 30},
}
STAGE_NAMES = {1: "Outsider", 2: "Recruit", 3: "Comrade", 4: "Confidant", 5: "Beloved"}


def addon_dir_name() -> str:
    return os.path.basename(ADDON_ROOT)


class GameWindow(QDialog):
    instance: "GameWindow | None" = None

    def __init__(self, mw) -> None:
        super().__init__(None, Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.mw = mw
        self.setWindowTitle("A Spared Life — Hoederer's camp")
        self.setMinimumSize(*MIN_SIZE)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.web = AnkiWebView(self, title="hoederer_camp")
        try:  # the camp is heard from the first moment, not only after the first key
            self.web.settings().setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)
        except Exception:
            pass  # then the first key or click wakes it
        layout.addWidget(self.web)

        try:
            mirror = os.path.join(mw.pm.profileFolder(), "hoederer_camp")
        except Exception:
            mirror = None
        self.state = GameState(USER_FILES, mirror)
        if self.state.data.get("last_version") != VERSION:
            self.state.data["last_version"] = VERSION
            self.state.save()
        self.engine = Engine(mw.col, self.state)
        self.mind = Reflection(self.engine)
        self.lines = Lines(os.path.join(ADDON_ROOT, "content", "lines_m1.json"), self.state,
                           os.path.join(ADDON_ROOT, "content", "camp_lines.sealed"))
        self.story = StoryBook(os.path.join(ADDON_ROOT, "story", "story.sealed"), self.state)
        self.margins = chest.load_margins(os.path.join(ADDON_ROOT, "story", "margins.sealed"))
        self.road = stores.load_road(os.path.join(ADDON_ROOT, "story", "road.sealed"))
        self._hasty_ids: list[int] | None = None
        self._last_dir = os.path.expanduser("~")
        self._studies_session = 0  # cards answered in the current studies session
        self._lit = 0  # the kanji card answered last, whose lamp an undo turns back
        self._save_warned: str | None = None
        if self.state.data["phase"] == "unset":
            self.state.data["phase"] = "siege" if self.engine.siege_pool() else "campaign"
            self.state.save()

        self.web.set_bridge_command(self._on_bridge, self)
        base = f"/_addons/{addon_dir_name()}/web/"
        with open(os.path.join(WEB, "body.html"), encoding="utf-8") as f:
            body = f.read()
        self.web.stdHtml(
            body,
            css=[base + "css/fonts.css", base + "css/game.css", base + "css/table.css", base + "css/map.css", base + "css/stores.css", base + "css/reflection.css", base + "css/camp.css", base + "css/shelf.css"],
            js=[
                base + "vendor/wanakana.min.js",
                base + "vendor/ink.js",
                base + "js/bridge.js",
                base + "js/checker.js",
                base + "js/sfx.js",
                base + "js/answers.js",
                base + "js/volume.js",
                base + "js/embers.js",
                base + "js/unease.js",
                base + "js/tiers.js",
                base + "js/scene.js",
                base + "js/map_art.js",
                base + "js/map.js",
                base + "js/chest.js",
                base + "js/stall_art.js",
                base + "js/stores.js",
                base + "js/table_art.js",
                base + "js/wartable_art.js",
                base + "js/table.js",
                base + "js/stage.js",
                base + "js/hush.js",
                base + "js/dread.js",
                base + "js/halls.js",
                base + "js/reflection_art.js",
                base + "js/camp_art.js",
                base + "js/sky.js",
                base + "js/still.js",
                base + "js/place.js",
                base + "js/around.js",
                base + "js/camp.js",
                base + "js/reflection.js",
                base + "js/shelf_sky.js",
                base + "js/shelf_room.js",
                base + "js/shelf_sounds.js",
                base + "js/shelf.js",
                base + "js/shelf_page.js",
                base + "js/app.js",
            ],
            context=self,
            default_css=False,
        )
        # what shows for a moment when the page is late with a frame: the game's dark, not Anki's (light) canvas (D81)
        self.web.page().setBackgroundColor(QColor("#100d0d"))
        self._place_window()
        self._zoom_timer = QTimer(self)
        self._zoom_timer.setSingleShot(True)
        self._zoom_timer.setInterval(60)
        self._zoom_timer.timeout.connect(self._apply_zoom)
        self.layout().activate()  # so the page has its real size before its first frame
        self._apply_zoom()
        # AnkiWebView queues eval() until the page reports domDone, then runs it.
        self.web.eval(f"Game.boot({json.dumps(self._boot_payload())})")

    def _place_window(self) -> None:
        """Where the player left the window, or as large as is comfortable on this screen; never larger than it."""
        screen = self.mw.screen() or self.screen()
        room = screen.availableGeometry() if screen else None
        width, height = 1280, 860
        if room is not None:
            width, height = min(width, room.width()), min(height, room.height() - 40)  # 40: the title bar
        restoreGeom(self, GEOMETRY_KEY, default_size=(max(width, MIN_SIZE[0]), max(height, MIN_SIZE[1])))

    def _apply_zoom(self) -> None:
        """One scale for the whole game: the page is always laid out for a window about 1280 x 720, like a game's
        picture, whatever the real window's size (D81). Pinching magnifies inside the page (stage.js) instead."""
        fit = min(self.web.width() / DESIGN[0], self.web.height() / DESIGN[1])
        factor = max(0.6, min(2.6, fit)) * int(self.state.settings.get("ui_zoom", 100)) / 100
        if abs(self.web.zoomFactor() - factor) > 0.004:
            self.web.setZoomFactor(factor)

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt name)
        super().resizeEvent(event)
        if hasattr(self, "_zoom_timer"):
            self._zoom_timer.start()

    # lifecycle -------------------------------------------------------------

    def _shut(self) -> None:
        """Save and hand Anki back, once, however the window is closed."""
        if getattr(self, "_shut_done", False):
            return
        self._shut_done = True
        try:
            saveGeom(self, GEOMETRY_KEY)
        except Exception:
            pass  # a lost window position is not worth an error on the way out
        try:
            if not self.state.save():
                tooltip("A Spared Life couldn't write its save. Another program may be holding the file. "
                        "A copy from your last saved answer is in save_backups.", period=8000, parent=self.mw)
        finally:
            GameWindow.instance = None
            try:
                self.mw.reset()
            except Exception:
                self.mw.moveToState("deckBrowser")

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt name)
        # the title bar's close button and "Back to Anki" both come here
        self._shut()
        super().closeEvent(event)  # QDialog calls reject(), which hides the window

    def reject(self) -> None:
        self._shut()
        super().reject()

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt name)
        # Esc belongs to the page (the pause menu); only Esc is kept from closing the window
        if event.key() == Qt.Key.Key_Escape:
            event.accept()
            return
        super().keyPressEvent(event)

    # bridge ----------------------------------------------------------------

    def _on_bridge(self, message: str) -> Any:
        if message in ("domDone", "close"):  # Anki's built-in Esc handler; the page owns Esc
            return None
        try:
            request = json.loads(message)
            handler = getattr(self, "cmd_" + request.pop("cmd").replace(".", "_"))
            result = handler(**request)
            if self.state.save_error and isinstance(result, dict):
                # nothing is lost: it is all in memory, and the next answer writes it
                if self.state.save_error != self._save_warned:
                    self._save_warned = self.state.save_error
                    self._log_line("save not written: " + self.state.save_error)
                    result["save_warning"] = True
            else:
                self._save_warned = None
            return result
        except GameError as err:
            return {"error": str(err)}
        except Exception as err:  # keep the window alive, log the details
            self._log_error(message)
            return {"error": f"Something went wrong ({type(err).__name__}). Details saved to error.log."}

    def _log_error(self, message: str) -> None:
        with open(os.path.join(USER_FILES, "error.log"), "a", encoding="utf-8") as f:
            f.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} v{VERSION} {message[:300]}\n")
            f.write(traceback.format_exc())

    def _log_line(self, text: str) -> None:
        try:
            with open(os.path.join(USER_FILES, "error.log"), "a", encoding="utf-8") as f:
                f.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} v{VERSION} {text}\n")
        except OSError:
            pass

    def cmd_log(self, message: str = "", stack: str = "", where: str = "") -> dict[str, Any]:
        """Errors from the page itself (JavaScript), so they end up in error.log too."""
        with open(os.path.join(USER_FILES, "error.log"), "a", encoding="utf-8") as f:
            f.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} v{VERSION} page error ({str(where)[:40]})\n")
            f.write(str(message)[:500] + "\n" + str(stack)[:3000] + "\n")
        return {"ok": True}

    def _boot_payload(self) -> dict[str, Any]:
        return {"version": VERSION, "sounds": self._sounds(), "answers": self._answers(), **self.cmd_camp()}

    SOUND_KINDS = ("hit", "heavy", "rally", "miss", "fall", "complete", "reveal", "click", "charge", "charge_big",
                   "heal", "heal_strong", "fizzle", "crate", "book", "close", "paper", "seal", "chest", "stamp", "step",
                   "coin", "satchel", "shield", "match", "snuff", "boots", "pour",
                   "guard", "far", "deep", "tread", "latch", "home", "mutter", "tune", "sough", "tap", "spark", "halls_music", "halls_weight", "ambience_halls", "ambience_tent", "ambience_wind")

    def _history(self) -> dict[str, Any]:
        """The ledger (kanji) and the casebook (medic's shelf): figures frozen when you answered (D72)."""
        today, dates = self.engine.today(), self.engine.day_dates(30)
        out = {}
        for key, track in (("kanji", "language"), ("studies", "studies")):
            st = self.state.track_stats(track, today, 30)
            for point, d in zip(st["series"], dates):
                point.update(date=d["date"], label=d["label"])
            if st["best"]:
                st["best"]["label"] = dates[len(dates) - 1 - st["best"]["ago"]]["label"]
            out[key] = st
        return out

    def _sounds(self) -> dict[str, list[str]]:
        """Recorded sounds: the add-on's own bank in web/sounds (<kind>_NN.ogg), replaced kind by kind
        by files the player puts in user_files/sounds (<kind>.ogg, <kind>_2.wav ...)."""
        def scan(folder: str, url: str) -> dict[str, list[str]]:
            found: dict[str, list[str]] = {}
            if not os.path.isdir(folder):
                return found
            for name in sorted(os.listdir(folder)):
                stem, ext = os.path.splitext(name)
                if ext.lower() not in (".ogg", ".wav", ".mp3", ".m4a", ".flac"):
                    continue
                kind = next((k for k in sorted(self.SOUND_KINDS, key=len, reverse=True) if stem == k or stem.startswith(k + "_")), None)
                if kind:
                    found.setdefault(kind, []).append(f"/_addons/{addon_dir_name()}/{url}/{name}")
            return found

        out = scan(os.path.join(WEB, "sounds"), "web/sounds")
        out.update(scan(os.path.join(USER_FILES, "sounds"), "user_files/sounds"))
        return out

    def _answers(self) -> dict[str, dict[str, str]]:
        """How right and wrong sound, theme by theme: web/sounds/answers/<theme>/<name>.ogg (answers.js, D115)."""
        out: dict[str, dict[str, str]] = {}
        for theme in ANSWER_THEMES:
            folder = os.path.join(WEB, "sounds", "answers", theme)
            if os.path.isdir(folder):
                out[theme] = {n[:-4]: f"/_addons/{addon_dir_name()}/web/sounds/answers/{theme}/{n}" for n in sorted(os.listdir(folder)) if n.endswith(".ogg")}
        return out

    def cmd_open_sounds(self) -> dict[str, Any]:
        from aqt.utils import openFolder

        folder = os.path.join(USER_FILES, "sounds")
        os.makedirs(folder, exist_ok=True)
        readme = os.path.join(folder, "README.txt")
        if not os.path.exists(readme):
            with open(readme, "w", encoding="utf-8") as f:
                f.write("Drop sound files here to replace the game's built-in sounds.\n"
                        "Name them after the sound: " + ", ".join(self.SOUND_KINDS) + ".\n"
                        "Several files for one sound: hit.ogg, hit_2.ogg, hit_3.wav ... (one is picked at random each time).\n"
                        "Formats: ogg, wav, mp3, m4a, flac. Reopen the camp to load them.\n")
        openFolder(folder)
        return {"ok": True}

    # commands: camp ------------------------------------------------------------

    def _story_extra(self) -> dict[str, Any]:
        """Learning gates and meters for the story's triggers."""
        today = self.engine.today()
        progress = self.engine.campaign_progress() if self.state.data["phase"] == "campaign" else {"pool": 0, "secured": 0, "share": 0.0}
        meters = self.state.meters(today)
        self._apply_stage(meters)
        study = self.state.study_today(today)
        return {"campaign_secured": progress["share"], "campaign": progress, **meters,
                "study_minutes": study["minutes"], "study_needed": study["needed"], "studied_today": study["done"]}

    def _apply_stage(self, meters: dict[str, int]) -> None:
        """Stages 3 and 4 open when their chapter has begun and the meters allow (D45).
        Stage 2 comes with the Siege's last episode; stage 5 only with the finale's choice.
        A stage is never lost."""
        stage = int(self.state.data.get("stage", 1))
        for target, gate in sorted(STAGE_GATES.items()):
            if stage == target - 1 and self.story.leg_started(gate["leg"]) is not None and all(
                meters[k] >= gate[k] for k in ("trust", "respect", "bond")
            ):
                stage = target
        if stage != int(self.state.data.get("stage", 1)):
            self.state.data["stage"] = stage
            self.state.save()

    def _meters_payload(self, extra: dict[str, Any]) -> dict[str, Any]:
        stage = int(self.state.data.get("stage", 1))
        gate = STAGE_GATES.get(stage + 1)
        return {
            "trust": extra["trust"], "respect": extra["respect"], "bond": extra["bond"],
            "stage": stage, "stage_name": STAGE_NAMES.get(stage, ""),
            "next": {k: gate[k] for k in ("trust", "respect", "bond")} if gate else None,
            "campaign": extra["campaign"],
        }

    def cmd_camp(self) -> dict[str, Any]:
        today = self.engine.today()
        last = self.state.data.get("last_day_played")
        phase = self.state.data["phase"]
        siege = self.engine.siege_status()
        share_done = phase == "siege" and siege["started"] and siege["today"] >= siege["cap"]
        clarity = self.state.clarity(today, share_done=share_done)
        away = today - last - 1 if last is not None and last < today else 0
        seen = set(self.story.progress.get("seen", {}))
        if phase == "siege" and not siege["started"]:
            when = "unstarted"
        elif away >= 3:
            when = "back_long"
        elif away >= 1:
            when = "back"
        elif share_done or self.state.day(today).get("watch_done"):
            when = "done"
        else:
            when = "fresh"
        ctx = {
            "kit": set(self.state.data["kit"]),
            "phase": "march" if "a1_breakout" in seen else "siege",
            "when": when,
            "time": part_of_day(time.localtime().tm_hour),
            "stage": int(self.state.data.get("stage", 1)),
            "seen": seen,
            "legs": {self.story.leg_of(sc) for sc in self.story.scenes if sc["id"] in seen},
        }
        camp_line = self.lines.camp(ctx)
        extra = self._story_extra()
        return {
            "phase": phase,
            "deck": self.engine.deck_name(),
            "decks": self.engine.deck_names(),
            "study_decks": self.engine.study_deck_names(),
            "supplies": self.state.data["supplies"],
            "siege": siege,
            "siege_intro": self.lines.sequence("siege_intro"),
            "counts": self.engine.contract_counts() if phase != "siege" else None,
            "settings": self.state.settings,
            "line": camp_line["text"],
            "line_kind": camp_line["kind"],
            "line_tr": camp_line["tr"],
            "portraits": self._portraits(),
            "player": dict(self.state.data["player"]),
            "stage": self.state.data.get("stage", 1),
            "story": self.story.payload(today, siege, extra),
            "meters": self._meters_payload(extra),
            "lang_today": self.state.lang_today(today),
            "history": self._history(),
            "clarity": clarity,
            "studies": self._studies_info(),
            "save": self._save_info(),
            "past_siege": self.story.seen("a1_breakout"),
            "study_today": self.state.study_today(today),
            "first": self.state.data.get("last_track") or "language",  # the deck studied last comes first
            "stores": self._stores(),
            "chest": chest.payload(self.state, self.margins),
            "hasty": self._hasty(),
            "mind": self.mind.lit(),
            "halls": {"day": today, "seen": dict(self.state.data["halls"]["seen"]), "deep": self.state.halls_deep(today, sum(1 for s in self.story.scenes if self.story.seen(s["id"])))},
            "place": camp.payload(self.state, today, self.story.scenes, bool(share_done or self.state.study_today(today)["done"] or self.state.day(today).get("studies_completed"))),
        }

    def _hasty(self) -> int:
        """How many cards a held key may have graded before v0.14; asked about once, then never again."""
        if self.state.data.get("hasty_seen"):
            return 0
        if self._hasty_ids is None:
            self._hasty_ids = self.engine.hasty_grades(int(self.state.data.get("created") or 0) * 1000)
            if not self._hasty_ids:
                self.state.data["hasty_seen"] = True
        return len(self._hasty_ids)

    def cmd_hasty(self, show: bool = False) -> dict[str, Any]:
        ids = self._hasty_ids or []
        self.state.data["hasty_seen"] = True
        self.state.save()
        if show and ids:
            aqt.dialogs.open("Browser", self.mw, search=("cid:" + ",".join(str(i) for i in ids),))
        return {"ok": True}

    # commands: Dagmar's stall and the medic's chest (D76, D86) ------------------------

    def _stores(self) -> dict[str, Any]:
        return stores.payload(self.state, self.engine.today(), self.road, self.story.seen("a1_breakout"))

    def _stores_do(self, act: Any, *args: Any) -> dict[str, Any]:
        """One thing at the stall, for supplies. Never for Trust, Respect, Bond, story or a grade."""
        try:
            act(self.state, *args)
        except ValueError as err:
            raise GameError(str(err)) from err
        return {"stores": self._stores(), "chest": chest.payload(self.state, self.margins), "supplies": self.state.data["supplies"]}

    def cmd_stores_buy(self, item: str) -> dict[str, Any]:
        return self._stores_do(stores.buy, str(item), self.engine.today())

    def cmd_stores_aside(self, item: str) -> dict[str, Any]:
        return self._stores_do(stores.set_aside, str(item), self.engine.today())

    def cmd_stores_shuffle(self) -> dict[str, Any]:
        return self._stores_do(stores.shuffle, self.engine.today())

    def cmd_stores_use(self, item: str, text: str = "") -> dict[str, Any]:
        return self._stores_do(stores.use, str(item), self.engine.today(), text)

    def cmd_stores_toggle(self, item: str) -> dict[str, Any]:
        return self._stores_do(stores.toggle, str(item))

    def cmd_stores_send(self, road: str, things: list[str]) -> dict[str, Any]:
        return self._stores_do(stores.send, str(road), things, self.engine.today(), self.road, self.story.seen("a1_breakout"))

    def cmd_stores_news(self) -> dict[str, Any]:
        return self._stores_do(stores.news_read)

    def cmd_stores_letter(self) -> dict[str, Any]:
        return self._stores_do(stores.letter_read)

    def cmd_stores_pin(self, cid: int, text: str) -> dict[str, Any]:
        try:
            return {"pin": stores.pin(self.state, int(cid), text)}
        except ValueError as err:
            raise GameError(str(err)) from err

    def cmd_stores_kin(self, cid: int, typed: str = "") -> dict[str, Any]:
        """The interpreter's index: only looked at, nothing is written."""
        return self.engine.kin(int(cid), str(typed or "")) if effects.has(self.state.data, "index") else {"mixed": [], "family": []}

    def cmd_stores_almanac(self) -> dict[str, Any]:
        return {"days": self.engine.coming_back(7) if effects.has(self.state.data, "almanac") else []}

    def _with_pin(self, res: dict[str, Any]) -> dict[str, Any]:
        if res.get("card"):
            res["card"]["pin"] = stores.pin_of(self.state, res["card"]["cid"])
        return res

    def cmd_chest_read(self, id: str) -> dict[str, Any]:  # noqa: A002
        try:
            chest.mark_read(self.state, str(id), self.margins)
        except ValueError as err:
            raise GameError(str(err)) from err
        return {"chest": chest.payload(self.state, self.margins)}

    # commands: Reflection (D98), which only looks ------------------------------------

    def cmd_reflection(self) -> dict[str, Any]:
        return self.mind.payload()

    def _lamp(self, cid: int) -> dict[str, Any] | None:
        """An answered card's light. Only a picture: whatever goes wrong here, the answer stands."""
        self._lit = cid
        try:
            return self.mind.light(cid)
        except Exception:
            self._log_error("reflection.light")
            return None

    def cmd_settings_set(self, key: str, value: Any) -> dict[str, Any]:
        if key == "deck" and value and value not in self.engine.deck_names():
            raise GameError("No deck with that name.")
        if key == "studies_deck" and value and value not in self.engine.study_deck_names():
            raise GameError("No deck with that name.")
        if key == "studies_deck" and value and value == self.engine.deck_name():
            raise GameError("That is your language deck. Pick another deck for your studies.")
        self.state.set_setting(key, value)
        if key == "ui_zoom":
            self._apply_zoom()
        return {"settings": self.state.settings}

    # commands: story -------------------------------------------------------------

    def cmd_story_load(self) -> dict[str, Any]:
        if not self.story.available:
            raise GameError("The story files are missing or damaged. Reinstall the add-on.")
        stood = camp.grounds(self.story.scenes)
        return {"story": self.story.story_json(), "scenes": [dict(sc, ground=stood[sc["id"]]) for sc in self.story.scenes], "vars": self.story.data.get("vars", [])}

    def cmd_story_known(self) -> dict[str, Any]:
        return {"known": self.engine.known_words(self.story.woven_words().keys())}

    def cmd_story_done(self, id: str, vars: dict | None = None, met: list | None = None, replay: bool = False) -> dict[str, Any]:  # noqa: A002
        if not replay or self.story.revised(str(id)):
            # a replay of a rewritten scene records its new choices; other replays change nothing
            self.story.mark_seen(str(id), self.engine.today(), vars or {}, met or [], replay=bool(replay))
        siege = self.engine.siege_status()
        extra = self._story_extra()
        return {"story": self.story.payload(self.engine.today(), siege, extra), "stage": self.state.data.get("stage", 1),
                "meters": self._meters_payload(extra)}

    def cmd_story_map_shown(self, count: int) -> dict[str, Any]:
        """How many played episodes the company's marker has walked past, so the next visit goes on from there (D84)."""
        self.state.data["story"]["map_shown"] = max(0, min(int(count), 999))
        self.state.save()
        return {}

    def cmd_story_unlock(self, id: str) -> dict[str, Any]:  # noqa: A002
        """Open an episode on the campaign map: 30 supplies, one a day (D61)."""
        siege = self.engine.siege_status()
        extra = self._story_extra()
        try:
            self.story.unlock(str(id), self.engine.today(), siege, extra)
        except ValueError as err:
            raise GameError(str(err)) from err
        return {"story": self.story.payload(self.engine.today(), siege, extra), "supplies": self.state.data["supplies"]}

    # commands: the save ---------------------------------------------------------------

    def _save_info(self) -> dict[str, Any]:
        seen = self.story.journal()
        return {
            "episodes": len(seen),
            "latest": seen[-1]["title"] if seen else "",
            "latest_part": seen[-1]["part"] if seen else "",
            "mirror": bool(self.state.mirror),
            "restored": self.state.restored_from_mirror,
            "folder": USER_FILES,
        }

    def cmd_save_export(self, path: str | None = None) -> dict[str, Any]:
        if not path:
            path, _ = QFileDialog.getSaveFileName(
                self, "Export your save", os.path.join(self._last_dir, time.strftime("a_spared_life_save_%Y-%m-%d.json")), "Save (*.json)"
            )
            if not path:
                return {"cancelled": True}
        try:
            self.state.export_to(path)
        except OSError as err:
            raise GameError(f"Couldn't write the file ({err.strerror}).") from err
        self._last_dir = os.path.dirname(path)
        return {"path": path}

    def cmd_save_import(self, path: str | None = None) -> dict[str, Any]:
        if not path:
            path, _ = QFileDialog.getOpenFileName(self, "Import a save", self._last_dir, "Save (*.json)")
            if not path:
                return {"cancelled": True}
        try:
            self.state.import_from(path)
        except SaveError as err:
            raise GameError(str(err)) from err
        self._studies_session = 0
        return {"camp": self.cmd_camp()}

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
        res = self._with_pin(self.engine.siege_next())
        if res["done"]:
            day = self.state.day(self.engine.today())
            res["watch_bonus"] = self.state.complete_watch(self.engine.today())
            if res["broken"]:
                past = self.story.seen("a1_breakout")
                res["lines"] = self.lines.sequence("count_finished" if past else "siege_broken")
                res["past_siege"] = past
                self.engine.campaign_pool()  # fixed the day the Siege breaks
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
        info = self.engine.current_info(int(cid))
        result = self.engine.siege_answer(int(cid), outcome)
        delta = self._record(meta, rating="good" if outcome == "keep" else "again", siege_outcome=outcome, cid=int(cid), info=info)
        result["light"] = self._lamp(int(cid))
        result.update(self._pay_info(delta))
        if result.get("leech"):
            result["line"] = self.lines.pick("leech")
        return result

    # commands: contract ----------------------------------------------------------

    def cmd_contract_next(self) -> dict[str, Any]:
        res = self._with_pin(self.engine.contract_next())
        if res["done"]:
            day = self.state.day(self.engine.today())
            res["watch_bonus"] = self.state.complete_watch(self.engine.today())
            lost = day["lang_again"] - day["lang_intro"]  # words met for the first time aren't lost
            held = day["answered"] - day["studies_answered"] - day["lang_again"]
            rough = lost > held * 0.35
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
        info = self.engine.current_info(int(cid))
        result = self.engine.contract_answer(int(cid), rating)
        delta = self._record(meta, rating=rating, cid=int(cid), info=info)
        result["light"] = self._lamp(int(cid))
        result.update(self._pay_info(delta))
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
            info["filter"] = self.engine.studies_filter()
        return info

    def cmd_studies_plan(self, goal: Any = None, commit: str | None = None, new: Any = None, review: Any = None,
                         stars: Any = None, topics: Any = None, first: Any = None) -> dict[str, Any]:
        """The medic's shelf planner: what comes up (D118), today's goal, answer style, and Anki's today-only limits."""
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
        if stars is not None or topics is not None or first is not None:
            self.engine.set_studies_filter(stars=stars, topics=topics, first=first)
        return {"studies": self._studies_info(), "settings": self.state.settings}

    def cmd_studies_home(self) -> dict[str, Any]:
        """Cards that sit in a filtered deck go home, and the shelf looks at their own deck (D118)."""
        done = self.engine.studies_home()
        return {"studies": self._studies_info(), "settings": self.state.settings, **done}

    def cmd_studies_rebuild(self) -> dict[str, Any]:
        count = self.engine.rebuild_studies()
        return {"studies": self._studies_info(), "count": count}

    def cmd_studies_next(self) -> dict[str, Any]:
        res = self._with_pin(self.engine.studies_next())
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
        res["place"] = self.engine.studies_place(self.state.day(today), res["counts"], int(res.get("later") or 0))
        return res

    def cmd_studies_answer(self, cid: int, rating: str, meta: dict) -> dict[str, Any]:
        if rating not in ("again", "good"):
            raise GameError("Only Again and Good are used.")
        info = self.engine.current_info(int(cid))
        result = self.engine.studies_answer(int(cid), rating)
        delta = self._record(meta, rating=rating, track="studies", cid=int(cid), info=info)
        self._lit = 0  # the shelf has no lamps
        self._studies_session += 1
        result["paid"] = delta["supplies"]
        result.update(self._extras(delta))
        result["crate"] = bool(delta["studies_crates"])
        result["goal"] = bool(delta["studies_goal"])
        result["today"] = self.state.studies_today(self.engine.today())
        if result.get("leech"):
            result["line"] = self.lines.pick("studies_leech")
        return result

    def cmd_studies_layout(self, note_type: str, field: str, role: str | None = None) -> dict[str, Any]:
        try:
            self.state.set_studies_layout(note_type, field, role)
            self.engine.shelf.forget()
        except ValueError as err:
            raise GameError(str(err)) from err
        return self._with_pin({"card": self.engine.refresh_current()})

    def cmd_fell_back(self) -> dict[str, Any]:
        # nothing is lost by stopping: studies pay by the crate, and today's count is saved
        self._studies_session = 0
        res = {"line": self.lines.pick("fell_back"), "day_ledger": self.state.day(self.engine.today()),
               "today": self.state.studies_today(self.engine.today())}
        if self.state.data["phase"] == "siege":
            res["status"] = self.engine.siege_status()  # as it is now, not as it was when the last card was shown
        return res

    def _pay_info(self, delta: dict) -> dict[str, Any]:
        return {"paid": delta["supplies"], "bundle": bool(delta.get("bundles")), "lang_today": self.state.lang_today(self.engine.today()), **self._extras(delta)}

    def _extras(self, delta: dict) -> dict[str, Any]:
        """What the stall's things added to this answer, and what is still at work."""
        return {"extras": delta.get("extras", []), "pack": effects.pack(self.state.data, self.engine.today())}

    def _record(self, meta: dict, rating: str, siege_outcome: str | None = None, track: str = "language",
                cid: int = 0, info: dict | None = None) -> dict:
        info = info or {}
        delta = self.state.record_answer(
            self.engine.today(),
            rating=rating,
            reading_right=bool(meta.get("reading_right")) and (track != "studies" or bool(meta.get("checked"))),
            typo=bool(meta.get("typo")),
            override=bool(meta.get("override")),
            time_ms=int(meta.get("time_ms") or 0),
            momentum=int(meta.get("momentum") or 0),
            siege_outcome=siege_outcome,
            track=track,
            studies_goal=int(self.state.settings.get("studies_goal", 0)) if track == "studies" else 0,
            cid=cid,
            kind=info.get("kind", "review"),
            leech=bool(info.get("leech")),
            intro=bool(meta.get("dossier")) and info.get("kind") == "new",
            shield=bool(meta.get("shield")),
        )
        reading = (meta.get("accept_reading") or "").strip()
        if meta.get("override") and reading and meta.get("nid"):
            self.state.add_alt_reading(int(meta["nid"]), reading)
        return delta

    # commands: card tools --------------------------------------------------------

    def cmd_halls_seen(self, id: str) -> dict[str, Any]:
        """Something seldom was met behind a card (dread.js): the day is kept, so that it doesn't come again soon."""
        self.state.halls_seen(str(id), self.engine.today())
        return {"ok": True}

    def cmd_undo(self) -> dict[str, Any]:
        name = self.engine.undo()
        lamp = self._lit
        last = self.state._undo_stack[-1] if self.state._undo_stack else None
        self.state.undo_last_answer()
        if last and last.get("studies_answered"):
            self._studies_session = max(0, self._studies_session - 1)
        return {"undone": name, "refund": last["supplies"] if last else 0, "today": self.state.studies_today(self.engine.today()),
                "pack": effects.pack(self.state.data, self.engine.today()), "light": self._lamp(lamp) if lamp else None}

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
        return self._with_pin({"card": self.engine.refresh_current()})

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
