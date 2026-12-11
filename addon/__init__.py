"""A Spared Life — an Anki add-on game set in Hoederer's mercenary camp.

Open it from the toolbar ("Camp"), Tools > Hoederer's camp, or Ctrl+Shift+H.
"""

from aqt import gui_hooks, mw
from aqt.qt import QAction, QKeySequence

from .hoederer.window import close_game, open_game

mw.addonManager.setWebExports(__name__, r"(web/.*|user_files/portraits/.*)")


def _add_menu() -> None:
    action = QAction("Hoederer's camp", mw)
    action.setShortcut(QKeySequence("Ctrl+Shift+H"))
    action.triggered.connect(lambda: open_game(mw))
    mw.form.menuTools.addAction(action)


def _add_toolbar_link(links, toolbar) -> None:
    links.append(
        toolbar.create_link(
            "hoederer_camp",
            "Camp",
            lambda: open_game(mw),
            tip="Hoederer's camp (Ctrl+Shift+H)",
            id="hoederer_camp",
        )
    )


_add_menu()
gui_hooks.top_toolbar_did_init_links.append(_add_toolbar_link)
gui_hooks.profile_will_close.append(close_game)
