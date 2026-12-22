"""Page checks in a real browser, against the preview (no Anki). Needs playwright and a Chromium.

    python tools/preview/build_preview.py && python tests/ui/ui_checks.py

Covers what unit tests can't: held keys, reading long cards, summaries, errors after a grade, the war table, the chest,
the zoom, and that the screen never blinks between two cards. The window always lays the page out for about 1280 x 720
(D81), so that is the size used here. Never opens a story scene, so its output is spoiler-safe.
"""

from __future__ import annotations

import functools
import http.server
import os
import sys
import threading
import time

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
        speech = pg.evaluate("(function () { var s = document.querySelector('.speech'); return s.textContent; })()")
        check("what he says at the end is plain text", "&#" not in speech and "<br" not in speech, speech)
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
        inside = """(sel) => { var e = document.querySelector(sel); if (!e) return "no " + sel; var r = e.getBoundingClientRect();
            return r.width > 0 && r.left >= -1 && r.top >= -1 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1 ? "" : sel + " " + [r.left, r.top, r.right, r.bottom].map(Math.round); }"""
        spills = """() => { var out = []; document.querySelectorAll(".t-order .t-in > *, .t-slip .t-in > *, .t-letter .t-cap, .t-letter .t-in > *, .t-page > *, .t-note .t-in > *, .t-report .t-in > *").forEach(function (e) {
            var paper = e.closest(".t-thing").getBoundingClientRect(), r = e.getBoundingClientRect();
            if (r.width && (r.left < paper.left - 6 || r.right > paper.right + 6 || r.top < paper.top - 6 || r.bottom > paper.bottom + 6)) out.push(e.className || e.tagName); }); return out.join(); }"""
        for w, h in ((1280, 720), (1444, 720), (1280, 800), (1164, 655), (1024, 576)):  # the last two: interface size 110% and 125%
            for q in ("state=siege&first=studies&chest=full", "state=campaign&chest=some", "state=siege&hasty=12", "state=unstarted&studies=0", "state=capped&map=locked"):
                pg = page(q, w, h)
                bad = [b for b in (pg.evaluate(inside, x) for x in (".t-order .btn, .t-order .t-done", ".t-letter", ".t-map", ".t-slip", ".t-book", ".t-man .speech") + ((".t-chest",) if "chest" in q else ())) if b]
                check(f"{w}x{h} {q}: the whole table is in view", not bad, bad)
                check(f"{w}x{h} {q}: every text stays on its paper", not pg.evaluate(spills), pg.evaluate(spills))
                check(f"{w}x{h} {q}: nothing to scroll", pg.evaluate("(function () { var d = document.scrollingElement, a = document.querySelector('#app'), s = document.querySelector('#screen'); [d, a, s].forEach(function (e) { e.scrollTop = 200; }); return d.scrollTop + a.scrollTop + s.scrollTop === 0; })()"))
                pg.close()
        pg = page("state=siege&first=studies&chest=some")
        shape = "(function () { var r = document.querySelector('.t-order').getBoundingClientRect(), b = document.querySelector('.t-book').getBoundingClientRect(); return [r.width / r.height, b.width / r.width, (b.left - r.left) / r.width]; })()"
        before = pg.evaluate(shape)
        pg.mouse.move(700, 300)
        for _ in range(12):
            pg.evaluate("window.dispatchEvent(new WheelEvent('wheel', { deltaY: -6, ctrlKey: true, clientX: 700, clientY: 300, bubbles: true, cancelable: true }))")
        first = pg.evaluate("document.querySelector('#app').getBoundingClientRect().width / innerWidth")
        check("a pinch glides there: it never jumps", first < pg.evaluate("Stage.zoom()") - 0.2, first)
        pg.wait_for_function("Stage.resting()")
        zoomed = pg.evaluate(shape)
        check("a pinch magnifies", pg.evaluate("document.querySelector('#app').getBoundingClientRect().width / innerWidth") > 1.8, pg.evaluate("Stage.zoom()"))
        check("it is drawn sharp once it rests", pg.evaluate("getComputedStyle(document.querySelector('#app')).willChange") == "auto")
        check("and changes no proportion", max(abs(a - b) for a, b in zip(before, zoomed)) < 0.01, (before, zoomed))
        press(pg, "Control+0", wait=150)
        pg.wait_for_function("Stage.resting()")
        check("Ctrl+0 puts it back", pg.evaluate("Stage.zoom() === 1 && document.querySelector('#app').getBoundingClientRect().width === innerWidth"))
        press(pg, "l")
        check("L opens the ledgers, whole", pg.evaluate(inside, ".spread") == "" and pg.locator(".spread .inkchart").count() == 2, pg.evaluate(inside, ".spread"))
        press(pg, "l")
        check("and closes them", not pg.is_visible(".spread") and st(pg, "G.screen") == "camp")
        check("no code shows in his line", "&#" not in pg.inner_text(".speech") and "<br" not in pg.inner_text(".speech"))
        pg = page("state=siege&first=studies")
        check("the deck studied last is in front", pg.evaluate("document.querySelector('.t-order').classList.contains('medic')"))
        press(pg, "1")
        check("1 opens the kanji deck", st(pg, "G.mode") == "siege")
        pg = page("state=capped")
        press(pg, "Enter")
        check("with the share done, Enter opens the shelf", st(pg, "G.mode") == "studies")
        check("no momentum where nothing is checked", not pg.is_visible("#momentumBox"))

        # the campaign map
        look = lambda pg: pg.evaluate("CampaignMap._look()")  # noqa: E731
        for w, h in ((1280, 720), (1444, 720), (1024, 576)):
            pg = page("state=campaign&map=you", w, h)
            pg.evaluate("var m = Game._state.camp.story.map; m.shown = m.seen")
            press(pg, "m")
            pg.wait_for_selector(".mv.ready", timeout=30000)
            pg.wait_for_function("!CampaignMap._look().walking && document.querySelector('.mv-seal.up')", timeout=30000)
            pg.wait_for_timeout(2200)
            bad = [b for b in (pg.evaluate(inside, x) for x in (".mv-plaque .t-in", ".mv-tokens", ".mv-tools", ".mv-card .btn")) if b]
            check(f"{w}x{h}: the map's plaque, tokens and card are in view", not bad, bad)
            apart = pg.evaluate("(function () { var q = [].map.call(document.querySelectorAll('.mv-plaque .t-in, .mv-tokens h3, .mv-token, .hotkeys'), function (e) { return e.getBoundingClientRect(); }).filter(function (r) { return r.width; }); return q.every(function (a, i) { return q.every(function (b, k) { return k <= i || a.right <= b.left + 1 || b.right <= a.left + 1 || a.bottom <= b.top + 1 || b.bottom <= a.top + 1; }); }); })()")
            check(f"{w}x{h}: and none lies on another", apart)
        pg = page("state=campaign&map=you")
        pg.evaluate("var m = Game._state.camp.story.map; m.shown = m.seen - 1")
        press(pg, "m")
        pg.wait_for_function("CampaignMap._look().walking", timeout=30000)
        pg.wait_for_function("!CampaignMap._look().walking", timeout=60000)
        check("the marker walks on to the newest seal, once", st(pg, "G.camp.story.map.shown === G.camp.story.map.seen"))
        check("episodes not reached have no seal and no name", pg.evaluate("[].every.call(document.querySelectorAll('.mv-seal.st-hidden'), function (e) { return !e.classList.contains('up') && e.getAttribute('aria-label') === 'Not yet'; })") and pg.locator(".mv-seal.st-hidden").count() > 0)
        pg.wait_for_timeout(1400)
        z0 = look(pg)["cam"]["z"]
        pg.evaluate("for (var i = 0; i < 8; i++) document.querySelector('.mv-stage').dispatchEvent(new WheelEvent('wheel', { deltaY: -8, ctrlKey: true, clientX: 640, clientY: 300, bubbles: true, cancelable: true }))")
        pg.wait_for_timeout(900)
        check("a pinch goes closer on the map, not on the page", look(pg)["cam"]["z"] > z0 * 1.2 and pg.evaluate("Stage.zoom()") == 1, (z0, look(pg)["cam"]["z"]))
        x0 = look(pg)["cam"]["x"]
        pg.mouse.move(700, 300)
        pg.mouse.down()
        pg.mouse.move(560, 300, steps=6)
        pg.mouse.up()
        pg.wait_for_timeout(300)
        check("dragging moves it", look(pg)["cam"]["x"] > x0 + 20, (x0, look(pg)["cam"]["x"]))
        press(pg, "0")
        for _ in range(40):  # software rendering is slow: give the flight its frames
            if look(pg)["cam"]["z"] < 1:
                break
            pg.wait_for_timeout(250)
        check("0 shows the whole road", look(pg)["cam"]["z"] < 1, look(pg)["cam"]["z"])
        press(pg, "ArrowLeft", wait=900)
        check("the arrows step along the road, and a card tells what is there", pg.is_visible(".mv-card") and "Played" in pg.inner_text(".mv-card"), pg.inner_text(".mv-card"))
        press(pg, "m")
        check("M goes back to camp", st(pg, "G.screen") == "camp" and not pg.evaluate("CampaignMap.active()"))
        press(pg, "m", wait=700)
        press(pg, "ArrowRight", "Enter", wait=700)
        check("Enter breaks the next seal", st(pg, "G.supplies") == 184, st(pg, "G.supplies"))

        # the screen must not go dark between two cards: that read as the whole window flashing
        pg = page("state=siege&first=studies&chest=some", 1280, 720)
        cdp, frames, marks = pg.context.new_cdp_session(pg), [], []

        def on_frame(e):
            frames.append((e["metadata"]["timestamp"], e["data"]))
            cdp.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})
        cdp.on("Page.screencastFrame", on_frame)
        cdp.send("Page.startScreencast", {"format": "png", "maxWidth": 160, "maxHeight": 90, "everyNthFrame": 1})
        pg.wait_for_timeout(300)
        for _ in range(5):
            marks.append(time.time())
            press(pg, "Enter", wait=600)
        cdp.send("Page.stopScreencast")
        light = pg.evaluate("""async (list) => { var out = []; for (var d of list) { var i = new Image(); i.src = "data:image/png;base64," + d; await i.decode();
            var c = document.createElement("canvas"); c.width = 32; c.height = 18; var g = c.getContext("2d"); g.drawImage(i, 0, 0, 32, 18); var p = g.getImageData(0, 0, 32, 18).data, s = 0;
            for (var k = 0; k < p.length; k += 4) s += p[k] * 0.3 + p[k + 1] * 0.59 + p[k + 2] * 0.11; out.push(s / 576); } return out; }""", [d for _, d in frames])
        dips = []
        for m in marks:
            seen = [v for (t, _), v in zip(frames, light) if m - 0.05 <= t < m + 0.55]
            if len(seen) > 2:
                dips.append(round(min(seen) / min(seen[0], seen[-1]), 2))
        check("no blink between cards", dips and min(dips) > 0.85, dips)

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
        check("the held-key notice goes away for good", not pg.is_visible(".t-note"))
        browser.close()
    check("no script errors", not errors, errors[:2])
    for name, ok, detail in results:
        print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  [{detail}]"))
    server.shutdown()
    return 0 if all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
