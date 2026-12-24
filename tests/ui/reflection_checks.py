"""Reflection (D98) in a real browser, against the preview (no Anki). Needs playwright, a Chromium and about five minutes.

    python tools/preview/build_preview.py && python tests/ui/reflection_checks.py [PICTURES_FOLDER]

A machine without a graphics card needs a second for each picture, so the page's clock is stopped and stepped here
(Reflection._look), and only the last picture of each stretch is drawn. With a folder, the pictures are kept there.
"""

from __future__ import annotations

import functools
import http.server
import os
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = sys.argv[1] if len(sys.argv) > 1 else ""
results: list[bool] = []
GPU = ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
STEP = """window.LK = Reflection._look; LK.hold(true);
window.fast = (dt, n) => { const g = LK.gl; if (!g) return; g.drawArrays = g.drawElements = () => {}; LK.step(dt, n - 1); delete g.drawArrays; delete g.drawElements; LK.step(dt, 1); };"""


def check(name: str, ok, detail="") -> None:
    results.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  [{detail}]"), flush=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass


def main() -> int:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/tools/preview/index.html?map=early&stores=some&chest=some&"
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GPU)

        def page(query: str, width=1280, height=720, before=""):
            pg = browser.new_page(viewport={"width": width, "height": height})
            pg.on("pageerror", lambda e: errors.append(str(e)))
            if before:
                pg.add_init_script(before)
            pg.goto(base + query)
            pg.wait_for_timeout(500)
            pg.evaluate("Game._state.storySnooze = true")
            pg.evaluate(STEP)
            return pg

        def go(pg, sec):
            pg.evaluate("(n) => fast(.05, n)", max(2, round(sec / 0.05)))

        def till(pg, cond, sec=40.0):
            for _ in range(int(sec / 0.3)):
                if pg.evaluate(cond):
                    return True
                go(pg, 0.3)
                pg.wait_for_timeout(40)
            return False

        def shot(pg, name):
            if OUT:
                pg.wait_for_timeout(250)
                pg.screenshot(path=os.path.join(OUT, name + ".png"), timeout=120000)

        def press(pg, *keys, wait=80):
            for k in keys:
                pg.keyboard.press(k)
                pg.wait_for_timeout(wait)

        def answer(pg, text=None):
            pg.evaluate("(t) => { document.querySelector('#answer').value = t || Game._state.card.readings[0]; }", text)
            press(pg, "Enter")

        ev = lambda pg, x: pg.evaluate(x)  # noqa: E731
        mode = lambda pg: pg.evaluate("LK.mode")  # noqa: E731
        lit = "LK.W.reduce((a, w) => a + w.L, 0)"

        # ---- the table and the water
        pg = page("state=siege")
        check("the bowl is on the table with its count", "lit" in pg.inner_text(".t-bowl") and pg.locator(".t-lights .on").count() > 0)
        pg.click(".t-bowl", position={"x": 56, "y": 56})
        pg.wait_for_timeout(1500)
        check("the bowl leads to the water", mode(pg) == "water" and ev(pg, "document.body.classList.contains('on-mind')"))
        go(pg, 1.2)
        shot(pg, "water")
        check("every word and card is in one place", ev(pg, "(() => { const s = new Set(); LK.P.forEach(p => p.words.forEach(i => s.add(i))); return s.size === LK.W.length && LK.W.every((w, i) => LK.P[w.place].words[w.at] === i); })()"))
        out = """(reg) => { const h = LK.homes()[reg], c = Math.cos(h.pitch), s = Math.sin(h.pitch), t = Math.tan(.33); return LK.P.filter(p => p.region === reg).filter(p => { const dx = p.x - h.x, dy = s * h.d, dz = p.z - (h.z + c * h.d), z = dy * s - dz * c; return Math.abs(dx / (z * t * 16 / 9)) > .98 || Math.abs((dy * c + dz * s) / (z * t)) > .9; }).map(p => p.title); }"""
        check("both waters fit the window", pg.evaluate(out, "words") == [] and pg.evaluate(out, "shelf") == [], (pg.evaluate(out, "words"), pg.evaluate(out, "shelf")))
        full = ev(pg, lit)
        pg.evaluate("() => { const r = document.querySelector('.mn-ahead input'); r.value = 60; r.dispatchEvent(new Event('input')); }")
        go(pg, 0.3)
        later = ev(pg, lit)
        shot(pg, "water_60")
        check("sixty days ahead dims the water", later < full * 0.75, (full, later))
        check("and says how many would burn", "After 60 days" in pg.inner_text(".mn-head p"), pg.inner_text(".mn-head p"))
        pg.evaluate("() => { const r = document.querySelector('.mn-ahead input'); r.value = 0; r.dispatchEvent(new Event('input')); }")
        check("and it all comes back", abs(ev(pg, lit) - full) < 0.01)
        spot = pg.evaluate("() => { const p = LK.P.find(p => p.title === '水') || LK.P[3], q = LK.project({ x: p.x, z: p.z }); return [(q[0] + 1) * 640, (1 - q[1]) * 360, p.title]; }")
        pg.mouse.move(spot[0], spot[1])
        check("pointing at a cluster names it", pg.is_visible(".mn-tip") and pg.inner_text(".mn-tip b") == spot[2], pg.inner_text(".mn-tip"))
        pg.mouse.click(spot[0], spot[1])
        check("a click sinks into it", mode(pg) == "dive")
        press(pg, "x")
        check("and you arrive there", till(pg, "LK.mode === 'place'") and ev(pg, "LK.place.p.title") == spot[2])
        n = ev(pg, "LK.place.n")
        press(pg, "ArrowRight")
        go(pg, 4)
        shot(pg, "place")
        check("an arrow walks to the first door, which has its word on it", abs(ev(pg, "LK.place.s")) < 0.01 and pg.is_visible(".mn-word") and ev(pg, "LK.place.ink.has[0] === LK.place.p.words[0]"))
        for _ in range(6):
            pg.keyboard.down("ArrowRight")
            pg.wait_for_timeout(120)
        pg.keyboard.up("ArrowRight")
        check("a held arrow keeps walking", ev(pg, "LK.place.ts") >= min(3, n - 1), ev(pg, "LK.place.ts"))
        press(pg, "End")
        go(pg, 30)
        check("End goes to the last door", abs(ev(pg, "LK.place.s") - (n - 1)) < 0.01, (ev(pg, "LK.place.s"), n))
        check("whose name is painted by then", ev(pg, "LK.place.ink.has[(LK.place.n - 1) % 36] === LK.place.p.words[LK.place.n - 1]"))
        press(pg, "ArrowRight", "Home")
        go(pg, 30)
        check("Home goes back to the way in", abs(ev(pg, "LK.place.s") + 0.85) < 0.01)
        pg.mouse.move(640, 300)
        pg.mouse.wheel(0, 200)
        pg.wait_for_timeout(100)
        check("the wheel walks and leaves the page's zoom alone", ev(pg, "LK.place.ts") == 0 and ev(pg, "Stage.zoom()") == 1)
        press(pg, "Escape")
        check("Esc rises to the water", till(pg, "LK.mode === 'water'", 12) and ev(pg, "Game._state.screen") == "mind")
        pg.mouse.move(900, 300)
        pg.mouse.wheel(0, -900)
        go(pg, 1.5)
        near, x0 = ev(pg, "LK.water.d"), ev(pg, "LK.water.x")
        check("the wheel goes closer", near < 45, near)
        pg.mouse.down()
        pg.mouse.move(600, 320, steps=4)
        pg.mouse.up()
        go(pg, 1)
        check("dragging moves the water and opens nothing", ev(pg, "LK.water.x") > x0 + 2 and mode(pg) == "water")
        stopped = pg.evaluate("() => { const e = new WheelEvent('wheel', { deltaY: 60, ctrlKey: true, bubbles: true, cancelable: true }); document.querySelector('.mn-view').dispatchEvent(e); return e.defaultPrevented; }")
        go(pg, 1)
        check("a pinch moves the water, not the page", stopped and ev(pg, "LK.water.d") > near + 3 and ev(pg, "Stage.zoom()") == 1, ev(pg, "LK.water.d"))
        press(pg, "2")
        go(pg, 5)
        shot(pg, "shelf")
        check("2 crosses to the shelf's own water", ev(pg, "LK.region") == "shelf" and abs(ev(pg, "LK.water.x - LK.homes().shelf.x")) < 1)
        pg.evaluate("LK.sink(LK.P.findIndex(p => p.region === 'shelf'))")
        till(pg, "LK.mode === 'place'")
        pg.evaluate("() => { const i = LK.place.p.words.findIndex(i => LK.W[i].st === 'h'); LK.place.s = LK.place.ts = i; }")
        press(pg, "ArrowRight", "ArrowLeft")
        go(pg, 2)
        press(pg, "Enter", wait=300)
        shot(pg, "shelf_answer")
        check("Enter reads a shelf card's answer at its door", pg.is_visible(".mn-answer") and "Jaz sem OK" in pg.inner_text(".mn-answer"))
        press(pg, "Escape")
        check("Esc folds it away first", not pg.is_visible(".mn-answer") and mode(pg) == "place")
        press(pg, "r", wait=200)
        check("R goes back to the table from anywhere", mode(pg) == "off" and ev(pg, "Game._state.screen") == "camp" and pg.is_visible(".t-order"))
        over = """() => { const v = [...document.querySelectorAll('.mn-head,.mn-bar,.mn-ahead,.mn-word,.mn-walk')].filter(e => e.offsetParent).map(e => e.getBoundingClientRect()); let hit = v.filter(r => r.left < -1 || r.right > innerWidth + 1 || r.top < -1 || r.bottom > innerHeight + 1).length; for (let i = 0; i < v.length; i++) for (let j = i + 1; j < v.length; j++) if (v[i].left < v[j].right && v[j].left < v[i].right && v[i].top < v[j].bottom && v[j].top < v[i].bottom) hit++; return hit; }"""
        press(pg, "r", wait=1200)
        go(pg, 0.3)
        check("nothing overlaps on the water", pg.evaluate(over) == 0)
        pg.evaluate("LK.sink(0)")
        till(pg, "LK.mode === 'place'")
        press(pg, "ArrowRight")
        check("nor at a door", pg.evaluate(over) == 0)
        press(pg, "r", wait=200)
        press(pg, "r", wait=1200)
        press(pg, "s", wait=600)
        check("S goes from the water to work", ev(pg, "Game._state.screen") == "encounter" and mode(pg) == "off", (ev(pg, "Game._state.screen"), mode(pg)))
        pg.close()

        # ---- beside a card
        pg = page("state=siege&lamp=1&lights=1")
        ready = "LK.side && LK.side.ready && LK.veil >= 1"
        press(pg, "Enter", wait=300)
        check("the first card never waits for its lamp", pg.is_visible("#answer") and ev(pg, "Game._state.phase") == "prompt")
        pg.evaluate("Reflection.warm()")
        pg.wait_for_timeout(2500)
        answer(pg)
        press(pg, "Enter", wait=400)
        check("the next one has its own word's door beside it", mode(pg) == "beside" and till(pg, ready) and ev(pg, "LK.side.w.w === Game._state.card.word && LK.place.p.words[LK.place.ts] === LK.W.indexOf(LK.side.w)"))
        check("and the card is all there, clear of the door", pg.evaluate("() => { const r = document.querySelector('.encounter').getBoundingClientRect(); return r.left >= 0 && r.right < 700 && document.activeElement.id === 'answer'; }"))
        check("the layer takes no clicks and no keys", pg.evaluate("() => document.querySelector('.mn').hasAttribute('inert') && !document.elementFromPoint(1000, 400).closest('.mn')"))
        before = ev(pg, "LK.side.w.L")
        answer(pg)
        go(pg, 1.5)
        shot(pg, "beside_lit")
        check("a right reading lights the lamp at once", before == 0 and ev(pg, "LK.side.w.L") == 1 and ev(pg, "LK.side.w.st") == "h")
        press(pg, "1", wait=300)
        check("not knowing the meaning puts it out again", ev(pg, "LK.session().list[1].st") == "l" and ev(pg, "LK.session().list[1].L") == 0)
        press(pg, "Control+z", wait=400)
        check("an undo gives the lamp back as it was", ev(pg, "LK.session().list.length") == 1 and ev(pg, "LK.side.w.st") == "u" and ev(pg, "Game._state.phase") == "prompt", ev(pg, "[LK.session().list.length, LK.side && LK.side.w.st, Game._state.phase]"))
        till(pg, ready)
        answer(pg, "ぬぬぬ")
        go(pg, 1)
        shot(pg, "beside_lost")
        check("a lost word stays dark", ev(pg, "LK.side.w.st") == "l")
        press(pg, "Enter", wait=300)
        for _ in range(3):
            pg.keyboard.down("Enter")
            pg.wait_for_timeout(30)
        pg.keyboard.up("Enter")
        check("a held Enter answers nothing here either", ev(pg, "Game._state.session.answered") == 2)
        t = pg.evaluate("() => { const t = performance.now(); Reflection.beside('words', Game._state.card.nid + 1, {}); return performance.now() - t; }")
        check("asking for a place costs the card nothing", t < 30, t)
        pg.evaluate("Reflection.beside('words', Game._state.card.nid, {})")
        # a card that asks for the word itself must not have it written on its door
        nid = pg.evaluate("() => { const w = LK.P.find(p => p.kana && p.words.length > 5).words[2]; return LK.W[w].id; }")
        pg.evaluate("(id) => Reflection.beside('words', id, { secret: true })", nid)
        till(pg, ready)
        check("a word that is asked for is not on its door", ev(pg, "LK.place.secret") == nid)
        go(pg, 0.5)
        # how many names are drawn (their ink is .93, or .42 on a lost word's door; the floor's gloss is .42 twice)
        inked = "() => { const g = LK.gl, u = g.uniform1f, seen = []; g.uniform1f = function (l, v) { if (v === .93 || v === .42) seen.push(v); return u.call(g, l, v); }; LK.step(.05, 1); delete g.uniform1f; return seen.filter(v => v === .93).length + Math.max(0, seen.filter(v => v === .42).length - 2); }"
        check("nor is any other word on the doors around it", pg.evaluate(inked) == 0, pg.evaluate(inked))
        pg.evaluate("() => { window.__b = [LK.side.w.st, LK.side.w.S, LK.side.w.ago, LK.side.w.L].join(); Reflection.show(true); }")
        check("until it is answered", ev(pg, "LK.place.secret") == 0 and pg.evaluate(inked) > 0)
        # the next word asked for in the same hall, too far to walk: the old view must not give it away in the meantime
        far = pg.evaluate("() => { const p = LK.P.find(p => p.kana && p.words.length > 20); Reflection.beside('words', LK.W[p.words[1]].id, {}); return LK.W[p.words[15]].id; }")
        till(pg, ready)
        pg.evaluate("(id) => Reflection.beside('words', id, { secret: true })", far)
        check("not even while the old view stands", not ev(pg, "LK.side.ready") and pg.evaluate(inked) == 0)
        till(pg, ready)
        pg.evaluate("(id) => Reflection.beside('words', id, { secret: true })", nid)
        till(pg, ready)
        pg.evaluate("() => { window.__b = [LK.side.w.st, LK.side.w.S, LK.side.w.ago, LK.side.w.L].join(); Reflection.show(true); }")
        # leaving a card unanswered puts its lamp back
        pg.evaluate("() => { window.__w = LK.side.w; Reflection.beside('words', Game._state.card.nid, {}); }")
        check("a lamp lit on trial goes back if the card is left", ev(pg, "[__w.st, __w.S, __w.ago, __w.L].join() === __b"))
        # new data under a card: the door comes back by itself
        n0 = len(errors)
        till(pg, ready)
        pg.evaluate("() => { Reflection.stale(); return Reflection.warm(); }")
        pg.wait_for_timeout(500)
        check("new numbers from Anki don't disturb the card", mode(pg) == "beside" and till(pg, ready) and len(errors) == n0 and ev(pg, "LK.W.includes(LK.side.w) && LK.session().list.every(w => LK.W.includes(w))"))
        # a reading typed but not graded, and then the end
        answer(pg)
        trial = pg.evaluate("() => { window.__t = LK.side.w; return [__t.st, __t.L].join(); }")
        press(pg, "Escape", wait=200)
        pg.click("[data-action=fall-back]")
        pg.wait_for_timeout(300)
        check("an ungraded lamp goes out again when the session ends", trial == "h,1" and ev(pg, "[__t.st, __t.L].join()") == "u,0", (trial, ev(pg, "[__t.st, __t.L].join()")))
        check("falling back shows the lights first", mode(pg) == "lights" and ev(pg, "Game._state.screen") == "lights")
        go(pg, 0.9)
        shot(pg, "lights")
        check("they come on in the order they were answered", ev(pg, "LK.end.at") >= 1 and ev(pg, "LK.end.list.length") == 2)
        till(pg, "LK.end.at === 2 && LK.end.all > 0", 6)
        go(pg, 0.8)
        shot(pg, "lights_all")
        check("and are counted", "1 lamp is lit" in pg.inner_text(".mn-cap") and "stays dark" in pg.inner_text(".mn-cap"), pg.inner_text(".mn-cap"))
        press(pg, "Enter", wait=400)
        check("a key goes on to the summary", ev(pg, "Game._state.screen") == "debrief" and mode(pg) == "off" and pg.is_visible(".t-report"))
        press(pg, "Enter", wait=400)
        check("and back at camp nothing is left of it", mode(pg) == "off" and not ev(pg, "document.body.classList.contains('on-lamp')") and ev(pg, "LK.W.filter(w => w.shown != null || w.star).length") == 0)
        pg.close()

        # ---- the shelf has no door beside its wide pages, but its lights come on too
        pg = page("state=siege&first=studies&lamp=1&lights=1")
        pg.evaluate("Reflection.warm(true)")
        pg.wait_for_timeout(3500)
        press(pg, "Enter", wait=400)
        press(pg, "Enter", wait=400)
        check("the shelf keeps its wide page", mode(pg) == "off" and pg.evaluate("document.querySelector('.encounter').getBoundingClientRect().width") > 1000)
        press(pg, "Enter", wait=400)
        check("its answers are remembered for the end", ev(pg, "LK.session().list.length") == 1 and ev(pg, "LK.session().list[0].region") == "shelf")
        press(pg, "Escape", wait=200)
        pg.click("[data-action=fall-back]")
        pg.wait_for_timeout(300)
        go(pg, 3)
        shot(pg, "lights_shelf")
        check("and come on over the shelf's water", mode(pg) == "lights" and ev(pg, "LK.region") == "shelf")
        pg.close()

        # ---- a new word: its place is finished and its name painted when it is taken
        pg = page("state=campaign&new=1&lamp=1")
        pg.evaluate("Reflection.warm()")
        pg.wait_for_timeout(2500)
        pg.evaluate("() => LK.W.forEach(w => { if (w.id === 5000) { w.st = 'n'; w.L = .05; } })")
        press(pg, "Enter", wait=400)
        till(pg, ready)
        shot(pg, "new_word")
        press(pg, "Enter", wait=150)
        go(pg, 0.2)
        check("taking a new word leaves a candle at its door", ev(pg, "LK.W.find(w => w.id === 5000).st") == "c" and not ev(pg, "LK.side.ready"))
        shot(pg, "new_word_taken")
        pg.close()

        # ---- settings and trouble
        pg = page("state=siege")
        pg.evaluate("Reflection.warm()")
        pg.wait_for_timeout(2500)
        press(pg, "Enter", wait=400)
        check("switched off, the card stands in the middle as before", mode(pg) == "off" and pg.evaluate("document.querySelector('.encounter').getBoundingClientRect().left") > 150)
        answer(pg)
        press(pg, "Enter", wait=300)
        press(pg, "Escape", wait=200)
        pg.click("[data-action=fall-back]")
        pg.wait_for_timeout(300)
        check("and the summary comes straight away", ev(pg, "Game._state.screen") == "debrief")
        pg.close()
        pg = page("state=siege&lamp=1&lights=1", before="const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, o) { return k === 'webgl2' ? null : g.call(this, k, o); };")
        press(pg, "Enter", wait=700)
        check("without WebGL2 the card is as it always was", mode(pg) == "off" and pg.is_visible("#answer"))
        answer(pg)
        press(pg, "Enter", wait=300)
        press(pg, "Escape", wait=200)
        pg.click("[data-action=fall-back]")
        pg.wait_for_timeout(300)
        check("and the session ends as it always did", ev(pg, "Game._state.screen") == "debrief")
        press(pg, "Enter", wait=400)
        press(pg, "r", wait=600)
        check("the bowl says why there is no water", "Video driver" in pg.inner_text(".mn-load"), pg.inner_text(".mn-load"))
        press(pg, "Escape", wait=300)
        check("and Esc leads back", ev(pg, "Game._state.screen") == "camp")
        pg.close()
        pg = page("state=siege&lamp=1")
        press(pg, "r", wait=1500)
        pg.evaluate("LK.sink(0)")
        till(pg, "LK.mode === 'place'")
        pg.evaluate("LK.gl.getExtension('WEBGL_lose_context').loseContext()")
        pg.wait_for_timeout(600)
        go(pg, 0.5)
        check("a graphics driver that restarts leads back to the water", mode(pg) == "water" and not ev(pg, "LK.dead"))
        pg.evaluate("LK.sink(1)")
        check("and places open again", till(pg, "LK.mode === 'place'"))
        pg.close()
        pg = page("state=siege&horror=off")
        press(pg, "r", wait=1500)
        pg.evaluate("LK.sink(LK.P.findIndex(p => p.region === 'words' && p.words.length > 20 && p.words.slice(0, 9).every(i => LK.W[i].L < .2)))")
        till(pg, "LK.mode === 'place'")
        press(pg, "ArrowRight")
        go(pg, 40)
        pg.evaluate("LK.under.next = 0")
        quiet = ev(pg, "!LK.place.ghost")
        press(pg, "Escape")
        till(pg, "LK.mode === 'water'", 12)
        go(pg, 8)
        check("with horror off nothing is ever there", quiet and ev(pg, "LK.under.a") == 0)
        pg.close()
        browser.close()
    check("no script errors", not errors, errors[:3])
    print(sum(results), "of", len(results))
    server.shutdown()
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
