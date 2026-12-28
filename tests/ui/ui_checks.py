"""Page checks in a real browser, against the preview (no Anki). Needs playwright and a Chromium.

    python tools/preview/build_preview.py && python tests/ui/ui_checks.py

Covers what unit tests can't: held keys, reading long cards, summaries, errors after a grade, the war table, the stall,
the zoom, and that the screen never blinks between two cards. The window always lays the page out for about 1280 x 720
(D81), so that is the size used here. Never opens a story scene, so its output is spoiler-safe.
"""

from __future__ import annotations

import functools
import http.server
import os
import random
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

        def page(query: str, width=1280, height=680, b=None):
            pg = (b or browser).new_page(viewport={"width": width, "height": height})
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
        spills = """() => { var out = []; document.querySelectorAll(".t-order .t-in > *, .t-slip .t-in > *, .t-letter .t-cap, .t-letter .t-in > *, .t-map .t-cap, .t-ways > *, .t-way > *, .t-note .t-in > *, .t-report .t-in > *").forEach(function (e) {
            var paper = e.closest(".t-thing").getBoundingClientRect(), r = e.getBoundingClientRect();
            if (r.width && (r.left < paper.left - 6 || r.right > paper.right + 6 || r.top < paper.top - 6 || r.bottom > paper.bottom + 6)) out.push(e.className || e.tagName); });
            var box = (e) => e.getBoundingClientRect(), hit = (a, b) => a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1, words = [...document.querySelectorAll(".t-small h3, .t-small p, .t-way b, .t-way i")].map((e) => { var g = document.createRange(); g.selectNodeContents(e); return [e.textContent, box(g), e.tagName]; });
            words.forEach(([n, a, t], i) => words.slice(i + 1).forEach(([m, b, u]) => { if (t === u && hit(a, b)) out.push(n + " lies on " + m); })); // the names of the small things and of the places
            return out.join(); }"""
        for w, h in ((1280, 720), (1444, 720), (1280, 800), (1164, 655), (1024, 576)):  # the last two: interface size 110% and 125%
            for q in ("state=siege&first=studies&chest=full", "state=campaign&chest=some", "state=siege&hasty=12", "state=unstarted&studies=0", "state=capped&map=locked"):
                pg = page(q, w, h)
                bad = [b for b in (pg.evaluate(inside, x) for x in (".t-order .btn, .t-order .t-done", ".t-letter", ".t-map", ".t-slip", ".t-book", ".t-ways", ".t-man .speech") + ((".t-chest",) if "chest" in q else ())) if b]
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

        # the screen must not go dark between two cards: that read as the whole window flashing. In a browser of its own:
        # beside all the pages left open above, too few pictures are recorded to say anything
        alone = p.chromium.launch(args=["--no-sandbox"])
        pg = page("state=siege&first=studies&chest=some", 1280, 720, alone)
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
        check("no blink between cards", len(dips) == len(marks) and min(dips) > 0.85, [len(frames), dips])
        alone.close()

        # plan today, settings
        pg = page("state=siege&first=studies")
        press(pg, "p")
        check("the shelf's deck can be changed in Plan today", pg.is_visible(".plan select[data-setting=studies_deck]"))
        # stars and topics (D118)
        chip = lambda k, v: f'.plan .pick[data-k="{k}"][data-v="{v}"]'
        check("stars and topics can be chosen", pg.locator(".plan .pick[data-k=stars]").count() == 4 and pg.locator(".plan .pick[data-k=topics]").count() == 8)
        whole = pg.inner_text(".plan-now b")
        pg.click(chip("stars", 3)); pg.wait_for_timeout(150)
        check("three stars alone leave fewer cards", int(pg.inner_text(".plan-now b")) < int(whole) and "on" in pg.get_attribute(chip("stars", 3), "class"))
        pg.click(chip("stars", 2)); pg.wait_for_timeout(120); pg.click(chip("stars", 1)); pg.wait_for_timeout(120)
        check("all of them is the same as no choice", "on" in pg.get_attribute(chip("stars", ""), "class") and pg.inner_text(".plan-now b") == whole)
        pg.click(chip("stars", 3)); pg.wait_for_timeout(120)
        check("nothing in the plan runs out of its panel", pg.evaluate("(function () { var p = document.querySelector('#overlay .plan'); return p.scrollWidth <= p.clientWidth + 1; })()"))
        press(pg, "Escape")
        check("the table says what was chosen", "★★★" in pg.inner_text("#screen"))
        press(pg, "2", wait=500)
        check("a card's header says it too", "★★★" in pg.inner_text(".enc-head .picked"))
        before = st(pg, "G.cardKey")
        press(pg, "p", wait=300)
        pg.click(chip("stars", 2)); pg.wait_for_timeout(150)
        press(pg, "Escape", wait=300)
        check("a new choice in a sitting brings a new card", st(pg, "G.cardKey") != before and st(pg, "G.phase") == "scommit")
        old = page("state=siege&first=studies&filtered=1")
        press(old, "p")
        check("a filtered deck explains itself and shows the way home", old.is_visible(".plan-warn") and old.locator(".plan .pick").count() == 0)
        old.click(".plan-warn button"); old.wait_for_timeout(200)
        check("one press and the deck itself is on the shelf", old.locator(".plan .pick[data-k=stars]").count() == 4)
        old.close()
        pg = page("state=siege&first=studies")
        pg.click("#btnSettings")
        pg.select_option("[data-setting=ui_zoom]", "110")
        pg.wait_for_timeout(200)
        check("interface size is saved", st(pg, "G.settings.ui_zoom") in ("110", 110))

        # the way out from a sharp picture is glided on a copy, which needs nothing drawn (D88)
        wheel = """async (a) => { const el = document.querySelector('#screen'); for (let i = 0; i < a[1]; i++) { el.dispatchEvent(new WheelEvent('wheel', { deltaY: a[0], ctrlKey: true, clientX: 640, clientY: 330, bubbles: true, cancelable: true })); await new Promise(r => setTimeout(r, 16)); } }"""
        pg = page("state=siege&first=studies&chest=full", 1280, 720)
        press(pg, "1", wait=400)
        pg.keyboard.insert_text("がっ")
        whole = "(function () { var r = document.querySelector('#app').getBoundingClientRect(); return [r.left, r.top, r.width === innerWidth, getComputedStyle(document.querySelector('#app')).willChange].join(); })()"
        pg.evaluate(wheel, [-4, 24])
        pg.wait_for_function("Stage.understudy().ready", timeout=5000)
        check("a copy waits while the picture is sharp", pg.evaluate("document.querySelectorAll('#app').length") == 1 and not pg.evaluate("Stage.understudy().acting"))
        pg.evaluate(wheel, [4, 6])
        check("the way out is glided on the copy", pg.evaluate("Stage.understudy().acting"))
        pg.mouse.click(640, 660)
        pg.evaluate(wheel, [4, 24])
        pg.wait_for_function("Stage.resting()")
        s2 = pg.evaluate("Stage.understudy()")
        check("then the page itself is back, whole, with what was typed", pg.evaluate(whole) == "0,0,true,auto" and not s2["ready"] and not s2["acting"] and pg.evaluate("[].some.call(document.querySelectorAll('input'), function (i) { return i.value === 'がっ'; })") and st(pg, "G.phase") == "prompt", (pg.evaluate(whole), s2, st(pg, "G.phase")))
        rnd = random.Random(4)
        for _ in range(40):  # in, out and across in any order, stopping anywhere
            pg.evaluate(wheel, [rnd.choice([-6, 6, -3, 3]), rnd.randint(1, 9)])
            if rnd.random() < 0.3:
                pg.wait_for_timeout(rnd.choice([80, 320, 700]))
            if rnd.random() < 0.3:
                pg.mouse.wheel(rnd.randint(-200, 200), rnd.randint(-200, 200))
        press(pg, "Control+0", wait=100)
        pg.wait_for_function("Stage.resting()")
        check("any mix of in and out ends whole", pg.evaluate(whole) == "0,0,true,auto", pg.evaluate(whole))
        pg.close()
        tight = p.chromium.launch(args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-gpu-rasterization", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader", "--force-gpu-mem-available-mb=64"])
        pg = tight.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1.5).new_page()
        pg.goto(base + "?map=early&state=siege&first=studies&chest=full")
        pg.wait_for_timeout(900)
        pg.evaluate("Game._state.storySnooze = true")
        pg.add_style_tag(content="body, html { background: #000 !important; } #app { background: repeating-linear-gradient(45deg, #fff, #dde 3px) !important; } .vignette, .veil, .t-back { opacity: .25 !important; }")
        pg.evaluate(wheel, [-4, 28])
        pg.wait_for_timeout(1500)
        shots, cdp = [], pg.context.new_cdp_session(pg)

        def on_shot(e):
            shots.append(e["data"])
            cdp.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})
        cdp.on("Page.screencastFrame", on_shot)
        cdp.send("Page.startScreencast", {"format": "png", "maxWidth": 160, "maxHeight": 90, "everyNthFrame": 1})
        pg.wait_for_timeout(100)
        pg.evaluate(wheel, [4, 28])
        pg.wait_for_timeout(700)
        cdp.send("Page.stopScreencast")
        black = pg.evaluate("""async (list) => { var out = []; for (var d of list) { var i = new Image(); i.src = "data:image/png;base64," + d; await i.decode(); var c = document.createElement("canvas"); c.width = 80; c.height = 45; var g = c.getContext("2d"); g.drawImage(i, 0, 0, 80, 45);
            var p = g.getImageData(0, 0, 80, 45).data, n = 0; for (var k = 0; k < p.length; k += 4) n += p[k] + p[k + 1] + p[k + 2] < 42; out.push(n / 3600); } return out; }""", shots)
        check("no piece of the page goes missing, even with little graphics memory", len(black) > 15 and max(black) < 0.1, (len(black), max(black or [1])))
        tight.close()
        # Dagmar's stall (D86)
        roomy = """(function () { var t = document.querySelector('.s-sheet .t-in'), out = [], bill = document.querySelector('.s-sheet').getBoundingClientRect(), names;
          if (t.scrollHeight > t.clientHeight + 1) out.push('sheet ' + t.scrollHeight + '>' + t.clientHeight);
          names = [].slice.call(document.querySelectorAll('.s-name, .s-tag, .s-road, .s-bag, .s-foot .btn, .s-tabs button, .s-patter')).filter(function (e) { return e.offsetWidth; }).map(function (e) { return [e.textContent.slice(0, 30), e.getBoundingClientRect()]; });
          names.forEach(function (n) { var r = n[1]; if (r.right > bill.left + 6 || r.left < -1 || r.bottom > innerHeight + 1) out.push('out: ' + n[0]); });
          names.forEach(function (a, i) { names.forEach(function (b, k) { if (k > i && a[1].left < b[1].right - 3 && b[1].left < a[1].right - 3 && a[1].top < b[1].bottom - 4 && b[1].top < a[1].bottom - 4) out.push(a[0] + ' / ' + b[0]); }); });
          return out.join('; '); })()"""
        pictures = "[].every.call(document.querySelectorAll('.stall img'), function (i) { return i.complete && i.naturalWidth > 0; })"
        for which in ("empty", "some", "full", "march", "news", "out"):
            pg = page("state=siege&first=studies&chest=some&stores=" + which, 1280, 720)
            press(pg, "c", wait=350)
            pg.wait_for_function(pictures, timeout=8000)
            for tab in "1234":
                press(pg, tab, wait=60)
                n = pg.evaluate("document.querySelectorAll('.stall .s-item[data-action], .s-road, .s-note').length")
                bad = pg.evaluate(roomy)
                for _ in range(n if tab in "13" else 3):
                    press(pg, "ArrowRight", wait=25)
                    bad = bad or pg.evaluate(roomy)
                check(f"stall {which}, page {tab}: everything has its room", not bad, bad)
            check(f"stall {which}: every picture is there", pg.evaluate(pictures))
            pg.close()
        pg = page("state=siege&first=studies&chest=some")
        press(pg, "c")
        cost = st(pg, "G.camp.stores.goods[0].price")
        press(pg, "Enter", wait=250)
        check("a trade costs supplies and leaves the shelf at once", st(pg, "G.supplies") == 214 - cost and st(pg, "G.camp.stores.goods[0].sold") and not pg.is_visible(".s-item.gone .s-pic"), st(pg, "G.supplies"))
        press(pg, "Enter", wait=250)
        check("nothing is paid for twice", st(pg, "G.supplies") == 214 - cost)
        hold(pg, "Enter")
        check("a held key buys nothing", st(pg, "G.supplies") == 214 - cost)
        press(pg, "ArrowRight", "a", wait=250)
        check("one thing can be kept back", st(pg, "G.camp.stores.goods[1].aside") and "kept for you" in pg.inner_text(".stall"))
        press(pg, "2", "q", "e", wait=120)
        check("two things can be packed for the road", pg.locator(".packed").count() == 2)
        press(pg, "r", wait=120)
        check("and no more than two", pg.locator(".packed").count() == 2)
        press(pg, "Enter", wait=250)
        check("the pair goes out", "The pair is out" in pg.inner_text(".s-sheet"))
        press(pg, "4", "Enter", wait=250)
        check("a page of the margins opens", pg.is_visible(".ch-page"))
        press(pg, "Enter", "c", wait=250)
        check("and closes, back to camp", st(pg, "G.screen") == "camp")
        press(pg, "Enter", wait=300)
        press(pg, "Tab", wait=200)
        check("Tab opens the satchel in a sitting", pg.is_visible(".satchel-box"))
        shown = st(pg, "G.shownAt")
        press(pg, "1", wait=900)
        check("tea is a rest by the fire", pg.is_visible(".rest"))
        press(pg, "Enter", wait=250)
        check("and the rest isn't counted as answering", st(pg, "G.shownAt") - shown > 700 and st(pg, "G.screen") == "encounter" and not pg.is_visible(".rest"), st(pg, "G.shownAt") - shown)
        press(pg, " ", wait=350)
        press(pg, "n", wait=150)
        pg.keyboard.type("my own hook")
        press(pg, "Control+Enter", wait=200)
        check("a note can be pinned to a card", "my own hook" in pg.inner_text(".pin-note"))
        press(pg, "1", wait=400)
        slips = 0
        for _ in range(3):
            press(pg, " ", wait=330)
            slips += pg.locator(".slip-note").count()
            press(pg, "1", wait=330)
        check("the board has what slipped", st(pg, "(G.session.slipped || []).length") >= 2, st(pg, "(G.session.slipped || []).length"))
        press(pg, "Escape", wait=200)
        if pg.locator("[data-action=fall-back]").count():
            pg.click("[data-action=fall-back]")
            pg.wait_for_timeout(300)
        press(pg, "w", wait=250)
        check("and it can be read once more, question first", pg.is_visible(".board-box") and pg.locator(".board-box #cardAnswer").count() == 0)
        press(pg, " ", wait=150)
        check("then the answer", pg.locator(".board-box #cardAnswer").count() == 1)
        pg.close()
        pg = page("state=siege&first=studies&chest=some")
        press(pg, "1", wait=400)
        pg.evaluate("Game._state.momentum = 7")
        pg.keyboard.type("zz")
        press(pg, "Enter", wait=400)
        check("the shield keeps the streak and the card is still lost", st(pg, "G.momentum") == 7 and st(pg, "G.phase") == "wrong" and pg.is_visible(".shield-line"))
        check("the index shows what it was mixed up with", pg.locator(".kin").count() >= 2)
        pg.close()
        pg = page("state=siege&first=studies&chest=some&stores=letter")
        pg.wait_for_timeout(200)
        check("a letter to yourself is handed over at camp", pg.is_visible(".own-letter"))
        press(pg, "Enter", wait=250)
        check("and folded away", not pg.is_visible(".own-letter"))
        pg.close()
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
