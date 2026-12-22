"""Page checks in a real browser, against the preview (no Anki). Needs playwright and a Chromium.

    python tools/preview/build_preview.py && python tests/ui/ui_checks.py

Covers what unit tests can't: held keys, reading long cards, summaries, errors after a grade, the camp's order and
the chest, at the size of a small laptop screen. Never opens a story scene, so its output is spoiler-safe.
"""

from __future__ import annotations

import functools
import http.server
import os
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
results: list[tuple[str, bool, str]] = []


def check(name: str, ok, detail="") -> None:
    results.append((name, bool(ok), str(detail)))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass


def main() -> int:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/tools/preview/index.html"
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])

        def page(query: str, width=1280, height=680):
            pg = browser.new_page(viewport={"width": width, "height": height})
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto(base + "?map=early&" + query)
            pg.wait_for_timeout(350)
            pg.evaluate("Game._state.storySnooze = true")
            assert not pg.evaluate("Scene.active()")
            return pg

        def press(pg, *keys, wait=320):
            for k in keys:
                pg.keyboard.press(k)
                pg.wait_for_timeout(wait)

        def hold(pg, key, repeats=20):
            for _ in range(repeats):
                pg.keyboard.down(key)
                pg.wait_for_timeout(33)
            pg.keyboard.up(key)
            pg.wait_for_timeout(200)

        st = lambda pg, expr: pg.evaluate("(function () { var G = Game._state; return " + expr + "; })()")  # noqa: E731
        fits = lambda pg, sel: pg.evaluate("(s) => { var e = document.querySelector(s); if (!e) return false; var r = e.getBoundingClientRect(), b = document.querySelector('#screen').getBoundingClientRect(); return r.top >= b.top - 1 && r.bottom <= b.bottom + 1; }", sel)  # noqa: E731

        # held keys
        pg = page("state=siege&first=studies")
        press(pg, "Enter")
        hold(pg, " ")
        check("a held Space reveals and stops there", st(pg, "[G.phase, G.session.answered].join()") == "scompare,0", st(pg, "[G.phase, G.session.answered].join()"))
        pg = page("state=siege&first=studies")
        press(pg, "Enter")
        press(pg, "Enter", wait=60)
        press(pg, "Enter", wait=60)
        check("a double tap on reveal doesn't grade", st(pg, "G.session.answered") == 0)
        press(pg, "Enter")
        pg.wait_for_timeout(300)
        press(pg, "Enter")
        check("an ordinary press still grades", st(pg, "G.session.answered") == 1, st(pg, "G.session.answered"))
        pg = page("state=siege")
        press(pg, "Enter")
        pg.evaluate("document.querySelector('#answer').value = Game._state.card.readings[0]")
        hold(pg, "Enter")
        check("a held Enter answers one kanji card at most", st(pg, "G.session.answered") == 0 and st(pg, "G.phase") in ("reveal", "final"), st(pg, "G.phase"))

        # long cards
        pg = page("state=siege&first=studies", 1093, 560)
        press(pg, "Enter", "Enter", wait=420)
        top = "document.querySelector('#screen').scrollTop"
        check("a long card says there is more", pg.is_visible(".more-below"))
        press(pg, " ", wait=700)
        check("Space reads on before it grades", pg.evaluate(top) > 40 and st(pg, "G.session.answered") == 0, pg.evaluate(top))
        press(pg, "Home", "ArrowDown", "ArrowDown")
        check("the arrows scroll", 100 <= pg.evaluate(top) <= 180, pg.evaluate(top))
        press(pg, "End")
        check("at the end the hint goes away", not pg.is_visible(".more-below"))
        press(pg, " ")
        check("Space grades at the end, and the next card starts at its top", st(pg, "G.session.answered") == 1 and pg.evaluate(top) == 0)

        # summaries
        pg = page("state=siege")
        press(pg, "Enter", "Shift+Enter", "Enter", "Shift+Enter", "Enter", "Escape")
        pg.click("[data-action=fall-back]")
        pg.wait_for_timeout(350)
        text = pg.inner_text(".debrief-stats")
        check("falling back shows the day's real supplies", "Supplies today: 48" in text and "wall holds" not in text.lower(), text[:60])
        press(pg, "Control+z")
        check("the last answer can be taken back from the summary", st(pg, "[G.screen, G.session.answered].join()") == "encounter,1", st(pg, "[G.screen, G.session.answered].join()"))

        # errors
        pg = page("state=siege&first=studies&fail=1")
        press(pg, "Enter", "Enter", "Enter", wait=420)
        check("an error after a grade moves on to the next card", st(pg, "G.phase") == "scommit" and not st(pg, "G.busy"), st(pg, "G.phase"))

        # new words
        pg = page("state=campaign&new=1")
        press(pg, "Enter", "Enter")
        check("a new word is met, not lost", st(pg, "[G.session.met, G.session.again].join()") == "1,0", st(pg, "[G.session.met, G.session.again].join()"))

        # the camp
        for w, h in ((1280, 680), (1093, 560), (1366, 700), (1536, 730)):
            pg = page("state=siege&first=studies", w, h)
            check(f"{w}x{h}: books, next episode and chest in view", fits(pg, ".order.medic .btn.primary") and fits(pg, ".story-call .btn.primary") and (h < 600 or fits(pg, ".chest-strip")))
            check(f"{w}x{h}: nothing wider than the window", pg.evaluate("document.querySelector('#screen').scrollWidth <= document.querySelector('#screen').clientWidth"))
        pg = page("state=siege&first=studies")
        check("the deck studied last is in front", pg.evaluate("document.querySelector('.camp-side .panel').classList.contains('medic')"))
        press(pg, "1")
        check("1 opens the kanji deck", st(pg, "G.mode") == "siege")
        pg = page("state=capped")
        press(pg, "Enter")
        check("with the share done, Enter opens the shelf", st(pg, "G.mode") == "studies")
        check("no momentum where nothing is checked", not pg.is_visible("#momentumBox"))

        # plan today, settings
        pg = page("state=siege&first=studies")
        press(pg, "p")
        check("the shelf's deck can be changed in Plan today", pg.is_visible(".plan select[data-setting=studies_deck]"))
        press(pg, "Escape")
        pg.click("#btnSettings")
        pg.select_option("[data-setting=ui_zoom]", "110")
        pg.wait_for_timeout(200)
        check("interface size is saved", st(pg, "G.settings.ui_zoom") in ("110", 110))

        # the chest
        pg = page("state=siege&first=studies&chest=some")
        press(pg, "c", "ArrowLeft", "Enter", wait=250)
        check("a trade costs supplies and shows at once", st(pg, "[G.supplies, document.body.classList.contains('kit-herbs')].join()") == "164,true", st(pg, "G.supplies"))
        press(pg, "ArrowDown", "ArrowDown", "Enter", wait=250)
        check("one trade a day", st(pg, "G.supplies") == 164)
        press(pg, "ArrowRight", "Enter", wait=250)
        check("a page of the margins opens", pg.is_visible(".ch-page"))
        press(pg, "Enter", "c", wait=250)
        check("and closes, back to camp", st(pg, "G.screen") == "camp")
        pg = page("state=siege&first=studies&chest=full")
        press(pg, "Enter")
        check("ribbon and sandglass are by the page", pg.is_visible(".page-ribbon") and pg.is_visible(".sandglass"))
        pg = page("state=siege&first=studies&hasty=3")
        pg.click("[data-action=hasty-leave]")
        pg.wait_for_timeout(150)
        check("the held-key notice goes away for good", not pg.is_visible(".notice"))
        browser.close()
    check("no script errors", not errors, errors[:2])
    for name, ok, detail in results:
        print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  [{detail}]"))
    server.shutdown()
    return 0 if all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
