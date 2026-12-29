"""The places one studies in on the medic's shelf (D120), inside the game, in a real browser against the preview (no Anki, no graphics card needed).

    python tools/preview/build_preview.py && python tests/ui/shelf_checks.py

That a card never waits for a picture, fits its place at every size, can be read to its end; that the day moves the place, undo moves it back, and its
end is shown; that nothing goes on after one has left; that the settings, the volume and a missing graphics card are taken care of. What goes on in the
records room by itself is not printed here.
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
THEMES = ("sky", "garden", "wagon", "records")


def check(name: str, ok, detail="") -> None:
    results.append((name, bool(ok), str(detail)))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass


FITS = """() => { var r = (s) => { var e = document.querySelector(s); return e && e.getBoundingClientRect(); }, c = r('.sh-card'), h = r('.enc-head .badge'), a = r('.study-actions .btn'), f = r('.enc-foot'), q = document.querySelector('.sq-question'), p = document.querySelector('#plate');
  var out = []; if (c.top < h.bottom - 1) out.push('card over the head ' + [c.top, h.bottom]); if (c.bottom > a.top + 1) out.push('card over the buttons ' + [c.bottom, a.top]); if (a.bottom > f.top + 2) out.push('buttons over the foot ' + [a.bottom, f.top]);
  if (c.left < 0 || c.right > innerWidth) out.push('card out of the window'); if (q.scrollHeight > q.clientHeight + 3 && q.clientHeight < innerHeight * .15) out.push('question cut ' + [q.scrollHeight, q.clientHeight]); if (p.scrollWidth > p.clientWidth + 2) out.push('too wide ' + [p.scrollWidth, p.clientWidth]);
  [].forEach.call(document.querySelectorAll('.study-actions .btn'), function (b) { var x = b.getBoundingClientRect(); if (x.left < 0 || x.right > innerWidth) out.push('button out of the window'); });
  var last = p.lastElementChild.getBoundingClientRect(), box = p.getBoundingClientRect(); if (last.bottom > box.bottom + 1) out.push('text under the edge ' + [last.bottom, box.bottom]); return out.join('; '); }"""


def main() -> int:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/tools/preview/index.html"
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required"])

        def page(query: str, width=1280, height=720, init="", start=True, ready=True):
            pg = browser.new_page(viewport={"width": width, "height": height})
            pg.on("pageerror", lambda e: errors.append(str(e)))
            if init:
                pg.add_init_script(init)
            pg.goto(base + "?map=early&state=siege&first=studies&" + query)
            pg.wait_for_timeout(300)
            pg.evaluate("Game._state.storySnooze = true")
            assert not pg.evaluate("Scene.active()")
            if start:
                pg.keyboard.press("2")
                pg.wait_for_function("Game._state.screen === 'encounter'")
                if ready:
                    pg.wait_for_function("Study.ready", timeout=60000)
            return pg

        def press(pg, *keys, wait=320):
            for k in keys:
                pg.keyboard.press(k)
                pg.wait_for_timeout(wait)

        G = lambda pg, e: pg.evaluate("(function () { var G = Game._state; return " + e + "; })()")  # noqa: E731

        # a card is there at once, the picture comes when it comes
        pg = page("shelf=sky&far=.3", ready=False)
        check("a card doesn't wait for its place", pg.is_visible("#plate") and G(pg, "G.phase") == "scommit" and "t-sky" in pg.get_attribute(".encounter", "class"))
        pg.wait_for_function("Study.ready", timeout=60000)
        pg.close()

        for theme in THEMES:
            for w, h in ((1280, 720), (1093, 600), (1500, 780), (1280, 860), (1024, 760)) if theme in ("sky", "records") else ((1280, 720),):
                pg = page(f"shelf={theme}&far=.2&chest=full", w, h)
                bad = []
                lies = "Promise.all(document.querySelector('.sh-card').getAnimations().map(function (a) { return a.finished; })).then(function () { return true; })"  # the card has come to rest
                for i in range(5):
                    pg.evaluate(lies)
                    bad += [f"card {i}: {b}" for b in [pg.evaluate(FITS)] if b]
                    press(pg, "Enter", wait=420)
                    bad += [f"card {i} open: {b}" for b in [pg.evaluate(FITS)] if b]
                    if i < 4:
                        press(pg, "Enter", wait=420)
                check(f"{theme}: every card fits at {w} x {h}, shut and open", not bad, bad[:4])
                if w == 1280:
                    check(f"{theme}: nothing wrong on the graphics card", pg.evaluate("Shelf.fault()") == 0 and pg.evaluate("Study.name") == theme)
                pg.close()

        # stars: three are marked and stand there only once, fewer are small
        pg = page("shelf=wagon&far=.2")
        check("two stars are two small ones", pg.locator(".sh-stars .on").count() == 2 and pg.locator(".sh-mark").count() == 0 and pg.locator(".sq-badge").count() == 0)
        press(pg, "Enter", "Enter", wait=400)
        check("three stars get the mark, and only the mark", pg.locator(".sh-mark").count() == 1 and pg.locator(".sh-stars").count() == 0 and pg.locator(".sq-badge").count() == 0 and "Three stars" in pg.inner_text(".sh-said"))
        # reading on inside the card
        press(pg, "Enter", wait=400)
        at = lambda: pg.evaluate("document.querySelector('#plate .sa-wrap').scrollTop")  # noqa: E731
        long = pg.evaluate("(function () { var s = document.querySelector('#plate .sa-wrap'); s.querySelector('.sa-main').insertAdjacentHTML('beforeend', '<p>Še nekaj vrstic besedila.</p>'.repeat(30)); s.dispatchEvent(new Event('scroll')); return s.scrollHeight > s.clientHeight; })()")
        card = G(pg, "G.cardKey")
        pg.wait_for_timeout(300)
        check("the page says that there is more", long and pg.is_visible(".more-below"))
        press(pg, " ", wait=700)
        check("Space reads on first", at() > 100 and G(pg, "G.cardKey") == card)
        press(pg, "ArrowDown", "ArrowDown", wait=200)
        down = at()
        press(pg, "ArrowUp", wait=200)
        check("the arrows move the text", 100 < at() < down)
        pg.mouse.move(60, 400)
        pg.mouse.wheel(0, -4000)
        pg.wait_for_timeout(300)
        check("the wheel beside the card moves it too", at() == 0)
        press(pg, "End", wait=300)
        check("at its end nothing is left below", not pg.is_visible(".more-below"))
        press(pg, " ", wait=600)
        check("and then Space grades", G(pg, "G.cardKey") != card)
        pg.close()

        # the day moves the place, undo moves it back
        pg = page("shelf=garden&far=.2&many=16")
        far = lambda: pg.evaluate("Shelf.state.p")  # noqa: E731
        a = far()
        press(pg, "Enter", "Enter", wait=450)
        b = far()
        check("a card moves the day on", b > a, [a, b])
        press(pg, "Control+z", wait=500)
        check("undo takes that back", abs(far() - a) < 1e-6, [a, far()])
        press(pg, "Enter", "1", wait=450)
        check("a miss counts as a card of the day as well", far() > a)
        pg.keyboard.press("p"); pg.wait_for_timeout(200)
        t = pg.evaluate("Shelf.state.clock"); pg.wait_for_timeout(700)
        check("nothing is drawn while something lies over it", abs(pg.evaluate("Shelf.state.clock") - t) < .12)
        press(pg, "Escape")
        pg.wait_for_timeout(700)
        check("and it goes on afterwards", pg.evaluate("Shelf.state.clock") > t + .05)
        # falling back: the summary at once, and nothing goes on
        press(pg, "Escape")
        pg.click("[data-action=fall-back]"); pg.wait_for_timeout(500)
        check("falling back leaves the place", G(pg, "G.screen") == "debrief" and not pg.evaluate("Study.on() || Shelf.playing || document.body.classList.contains('on-shelf')") and pg.evaluate("Shelf.pictures") == 0)
        press(pg, "Enter", wait=600)
        pg.keyboard.press("2")
        pg.wait_for_function("Study.ready", timeout=60000)
        check("back at the shelf the day stands where it stood", far() > a and pg.evaluate("Study.name") == "garden")
        pg.close()

        # the end of the day
        pg = page("shelf=sky&far=.5")
        for _ in range(4):
            press(pg, "Enter", "Enter", wait=420)
        press(pg, "Enter", wait=420)
        pg.keyboard.press("Enter"); pg.wait_for_timeout(120)
        pg.keyboard.press("Enter"); pg.wait_for_timeout(700)
        check("the day's end is shown, and the last card's key doesn't skip it", G(pg, "G.screen") == "shelf" and pg.is_visible(".sh-end") and pg.evaluate("Shelf.state.p") == 1)
        pg.wait_for_timeout(2500)
        check("every constellation is there", pg.evaluate("Shelf.stars().every(function (o) { return o.lit; }) && document.querySelectorAll('.sh-over .stay .on').length === Shelf.stars().length"))
        press(pg, "Control+z", wait=700)
        check("the last answer can be taken back from there", G(pg, "G.screen") == "encounter" and pg.evaluate("Shelf.state.p") < 1)
        press(pg, "Enter", "Enter", wait=600)
        pg.wait_for_timeout(600)
        press(pg, "Shift", wait=300)
        still = G(pg, "G.screen")
        press(pg, "Escape", wait=500)
        check("any key goes on to the summary", still == "shelf" and G(pg, "G.screen") == "debrief" and pg.evaluate("Shelf.pictures") == 0, [still, G(pg, "G.screen")])
        pg.close()

        # the sky under the pointer
        pg = page("shelf=sky&far=.5")
        spot = pg.evaluate("""(function () { var r = document.querySelector('.sh-view').getBoundingClientRect(), o = Shelf.stars().filter(function (o) { return o.P.every(function (p) { return p[1] > 70 && p[1] < 330 && (p[0] < 280 || p[0] > 1000 || p[1] < 300); }); })[0], a = o.P[o.L[0][0]], b = o.P[o.L[0][1]];
            return [r.left + (a[0] + b[0]) / 2 / 1280 * r.width, r.top + (a[1] + b[1]) / 2 / 680 * r.height, o.name]; })()""")
        check("no name stands in the sky by itself", pg.locator(".sh-over .hov.on").count() == 0)
        pg.mouse.move(spot[0], spot[1]); pg.wait_for_timeout(300)
        check("a constellation says what it is when one points at it", pg.locator(".sh-over .hov.on").count() == 1 and pg.text_content(".sh-over .nm") == spot[2] and "learned" in pg.text_content(".sh-over .tp"))
        box = pg.locator(".sh-card").bounding_box()
        pg.mouse.move(box["x"] + 200, box["y"] + 40); pg.wait_for_timeout(200)
        check("not under the card", pg.locator(".sh-over .hov.on").count() == 0)

        # the settings, under a card
        change = lambda k, v: (pg.evaluate("([k, v]) => { document.querySelector('#btnSettings').click(); var s = document.querySelector('[data-setting=' + k + ']'); s.value = v; s.dispatchEvent(new Event('change', { bubbles: true })); }", [k, v]), pg.wait_for_timeout(300), pg.keyboard.press("Escape"), pg.wait_for_timeout(250))  # noqa: E731
        change("shelf_lines", "none")
        check("finished constellations can stay without an outline", pg.locator(".sh-over .stay.off").count() == 1)
        change("shelf_theme", "plain")
        check("without a place the card is the page it was", not pg.evaluate("Study.on()") and pg.is_visible("#plate") and pg.locator(".encounter.themed").count() == 0 and pg.evaluate("Shelf.pictures") == 0)
        change("shelf_theme", "records")
        pg.wait_for_function("Study.ready", timeout=60000)
        check("another place comes at once", pg.evaluate("Study.name") == "records" and pg.is_visible(".sh-tab"))
        change("horror_effects", "off")
        check("Horror effects reach the shelf", pg.evaluate("Room.level") == 0)
        pg.close()
        pg = page("shelf=lot&sday=41", start=False)
        want = pg.evaluate("[41, 42].map(Shelf.themeFor)")
        pg.keyboard.press("2"); pg.wait_for_function("Study.ready", timeout=60000)
        check("the day decides which place it is", pg.evaluate("Study.name") == want[0] and want[0] != want[1])
        pg.close()

        # what is heard belongs to the surroundings
        pg = page("shelf=wagon&far=.6&sound=1")
        pg.wait_for_timeout(2500)
        check("the place is heard, and not the fire on top", pg.evaluate("ShelfSound.on && ShelfSound.beds().length > 0 && Study.sounding"))
        pg.evaluate("document.querySelector('#btnSound').click(); var i = document.querySelector('#vol [data-vol=amb_volume]'); i.value = 0; i.dispatchEvent(new Event('input', { bubbles: true }));")
        pg.wait_for_timeout(300)
        check("with the surroundings turned down there is nothing", not pg.evaluate("ShelfSound.on"))
        pg.evaluate("var i = document.querySelector('#vol [data-vol=amb_volume]'); i.value = 40; i.dispatchEvent(new Event('input', { bubbles: true }));")
        pg.wait_for_timeout(300)
        check("and it comes back", pg.evaluate("ShelfSound.on"))
        pg.evaluate("Game._reload()"); pg.wait_for_timeout(900)
        check("at camp nothing of the shelf is left", not pg.evaluate("ShelfSound.on || Shelf.playing || Study.on()"))
        pg.close()

        # the graphics card is taken away: the place comes back by itself; without WebGL 2 the shelf is the plain page
        pg = page("shelf=garden&far=.4")
        pg.evaluate("document.querySelector('.sh-view').getContext('webgl2').getExtension('WEBGL_lose_context').loseContext()")
        pg.wait_for_timeout(300)
        check("a lost picture takes no card with it", pg.is_visible("#plate") and not pg.evaluate("Study.ready"))
        pg.wait_for_function("Study.ready", timeout=60000)
        check("and it is drawn again", pg.evaluate("Study.name") == "garden" and pg.evaluate("Shelf.pictures") > 3 and pg.evaluate("Shelf.fault()") == 0)
        pg.close()
        pg = page("shelf=sky", init="(function () { var g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k) { return k === 'webgl2' ? null : g.apply(this, arguments); }; })();", ready=False)
        press(pg, "Enter", "Enter", wait=400)
        check("without WebGL 2 one studies as before", G(pg, "G.session.good") == 1 and not pg.evaluate("Study.on()") and pg.locator(".encounter.themed").count() == 0)
        check("three stars are marked there as well", pg.locator(".sh-mark").count() == 1)
        pg.close()
        pg = page("shelf=sky", ready=False, init="var f = window.fetch; window.fetch = function (u) { return /img\\/shelf/.test(String(u)) ? Promise.reject(new Error('gone')) : f.apply(this, arguments); };")
        pg.wait_for_function("!Study.on()", timeout=20000)
        pg.wait_for_timeout(200)
        press(pg, "Enter", "Enter", wait=400)
        check("nor does a missing file stop anybody", G(pg, "G.session.good") == 1 and pg.locator(".encounter.themed").count() == 0)
        pg.close()

        # calm: nothing falls, nothing sways
        pg = page("shelf=sky&far=.5")
        pg.evaluate("Game._state.settings.reduce_motion = true; Study.options()")
        t = pg.evaluate("Shelf.state.clock"); pg.wait_for_timeout(600)
        check("Reduce motion holds it still", pg.evaluate("Shelf.state.calm") and pg.evaluate("Shelf.state.clock") == t)
        # the magnifying glass over it
        pg.evaluate("Game._state.settings.reduce_motion = false; Study.options()")
        pg.evaluate("""async () => { const el = document.querySelector('#screen'); for (let i = 0; i < 40; i++) { el.dispatchEvent(new WheelEvent('wheel', { deltaY: i < 20 ? -4 : 5, ctrlKey: true, clientX: 640, clientY: 330, bubbles: true, cancelable: true })); await new Promise(r => setTimeout(r, 16)); } }""")
        pg.wait_for_function("Stage.resting()")
        check("the glass goes in and out over it", pg.evaluate("Stage.zoom()") >= 1 and pg.is_visible("#plate"))
        pg.close()
        browser.close()
    check("no script errors", not errors, errors[:3])
    for name, ok, detail in results:
        print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  [{detail}]"))
    server.shutdown()
    return 0 if all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
