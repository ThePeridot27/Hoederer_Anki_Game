"""A Spared Life — an Anki add-on game set in Hoederer's mercenary camp.

Open it from the toolbar ("Camp"), Tools > Hoederer's camp, or Ctrl+Shift+H.
"""

import json
import os

from aqt import gui_hooks, mw
from aqt.qt import QAction, QKeySequence
from aqt.utils import showInfo

from .hoederer.window import close_game, open_game

mw.addonManager.setWebExports(__name__, r"(web/.*|user_files/portraits/.*|user_files/sounds/.*)")

_ADDON_DIR = os.path.dirname(os.path.abspath(__file__))


def _manifest_mod():
    try:
        with open(os.path.join(_ADDON_DIR, "manifest.json"), encoding="utf-8") as f:
            return json.load(f).get("mod")
    except (OSError, ValueError):
        return None


_LOADED_MOD = _manifest_mod()


def _open() -> None:
    """Anki loads add-on code only at start-up; if the files changed since, ask for a restart."""
    if _manifest_mod() != _LOADED_MOD:
        showInfo(
            "A Spared Life was updated while Anki was running.\n\n"
            "Close Anki completely and open it again to finish the update. Your progress and your cards are safe.",
            title="Restart Anki",
        )
        return
    open_game(mw)


def _add_menu() -> None:
    action = QAction("Hoederer's camp", mw)
    action.setShortcut(QKeySequence("Ctrl+Shift+H"))
    action.triggered.connect(_open)
    mw.form.menuTools.addAction(action)


def _add_toolbar_link(links, toolbar) -> None:
    links.append(
        toolbar.create_link(
            "hoederer_camp",
            "Camp",
            _open,
            tip="Hoederer's camp (Ctrl+Shift+H)",
            id="hoederer_camp",
        )
    )


_add_menu()
gui_hooks.top_toolbar_did_init_links.append(_add_toolbar_link)
gui_hooks.profile_will_close.append(close_game)
