"""The camp inside the game's page (D101), against the preview (no Anki). Needs playwright and a Chromium.

    python tools/preview/build_preview.py && python tests/ui/camp_checks.py

Walking, the keys, what opens from where, the names on their things, what studying changes, and the same without a graphics
card. Scenes are opened by their id and never read: the output is spoiler-safe.
"""

from __future__ import annotations

import functools
import http.server
import os
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GPU = ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
CPU = ["--no-sandbox", "--disable-gpu", "--disable-webgl", "--disable-webgl2"]
results: list[bool] = []

# the hour stands still at half past six in the evening, and the places draw only when they are told to
CLOCK = """(() => { const D = Date, b = new D(2026, 11, 25, 18, 30).getTime() - D.now(); window.Date = class extends D { constructor(...a) { if (a.length) super(...a); else super(D.now() + b); } static now() { return D.now() + b; } }; })();"""
READY = "window.Place && Camp.on && Place.key === Camp.here && (Place.plain ? !!document.querySelector('.cp-view .pl-view') : (Place._look.P && Place._look.P.made && !Place._look.P.busy))"
PLAY = """async ([id, ground]) => { Game._state.storySnooze = true; if (!Scene.loaded()) { const r = await Bridge.call('story.load'); Scene.load(r.story, r.vars); }
Scene.play({ id, ground, vars: {}, known: [], portraits: {}, player: {}, settings: Object.assign({}, Game._state.settings, { text_speed: 'instant' }) }); }"""


def check(name: str, ok, detail="") -> None:
    results.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  [{detail}]"), flush=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass


def main() -> int:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/tools/preview/index.html?map=early&stores=some&chest=some&home=fire&"
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GPU)

        def page(query="", width=1280, height=720, b=None, wait=True, init=""):
            pg = (b or browser).new_page(viewport={"width": width, "height": height})
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.add_init_script(CLOCK)
            if init:
                pg.add_init_script(init)
            pg.goto(base + query)
            pg.evaluate("Game._state.storySnooze = true")
            if wait:
                pg.wait_for_function(READY, timeout=60000)
                pg.evaluate("Place._look.hold(true)")
            return pg

        def there(pg, key):
            pg.wait_for_function(f"Place.key === '{key}' && Camp.here === '{key}' && {READY}", timeout=60000)

        # ---- arriving
        pg = page("state=siege")
        row = pg.evaluate("Camp._row()")
        art = pg.evaluate("({ grounds: CAMP_ART.grounds })")
        home = art["grounds"]["toll"]["home"]
        check("the game opens in the camp, by the fire", pg.evaluate("Camp.here") == home and pg.evaluate("document.body.classList.contains('on-place')"))
        check("he is where he sits, with his line", pg.evaluate("!!document.querySelector('.cp-man .speech').textContent.trim()"))
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(300)
        check("Enter starts at once, as it did from the table", pg.evaluate("Game._state.screen") == "encounter")
        check("nothing of the camp goes on under a card", pg.evaluate("!Camp.on && !document.querySelector('.pl-view') && !document.body.classList.contains('on-place')"))
        pg.close()

        # ---- nothing goes on under a card, however early or from wherever one starts
        def light(pg):
            """How bright the page is on the whole, 0 to 255."""
            import io

            from PIL import Image, ImageStat
            return round(ImageStat.Stat(Image.open(io.BytesIO(pg.screenshot())).convert("L")).mean[0], 1)

        COUNT = """(() => { const p = WebGL2RenderingContext.prototype; window.__n = 0; for (const k of ['drawArrays', 'drawArraysInstanced']) { const f = p[k]; p[k] = function (...a) { window.__n++; return f.apply(this, a); }; } })();"""
        RATE = "new Promise((ok) => { const a = window.__n; setTimeout(() => ok(window.__n - a), 700); })"
        pg = page("state=siege", wait=False, init=COUNT)
        pg.wait_for_function("window.Game && Game._state.screen === 'camp'")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(3500)
        check("Enter before the camp is there: nothing of it draws under the card", pg.evaluate("Game._state.screen") == "encounter" and pg.evaluate(RATE) == 0, pg.evaluate(RATE))
        pg.close()
        pg = page("state=siege", init=COUNT)
        pg.evaluate("Game._state.settings.amb_volume = .4; Place._look.hold(false); Camp.sound()")  # the preview is silent otherwise
        pg.wait_for_timeout(300)
        heard = pg.evaluate("Around.on")
        pg.keyboard.press(" ")
        pg.wait_for_timeout(300)
        still = pg.evaluate("Around.on")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(600)
        check("the camp is heard at the war table and not under a card", heard and still and not pg.evaluate("Around.on") and pg.evaluate(RATE) == 0, [heard, still, pg.evaluate("Around.on")])
        pg.close()
        # the other checks step the camp by hand; here it has to run by itself, as it does for the player
        pg = page("state=siege", init=COUNT)
        pg.evaluate("Place._look.hold(false)")
        pg.wait_for_timeout(2500)
        runs, bright = pg.evaluate(RATE), light(pg)
        check("by itself the camp draws, picture after picture, and isn't black", runs > 0 and bright > 12, [runs, bright])
        pg.keyboard.press("c")
        pg.wait_for_timeout(500)
        pg.evaluate("Place._look.gl.getExtension('WEBGL_lose_context').loseContext()")
        pg.wait_for_timeout(1200)
        check("a graphics card lost elsewhere starts nothing", pg.evaluate(RATE) == 0)
        pg.keyboard.press("c")
        there(pg, home)
        pg.evaluate("Place._look.gl.getExtension('WEBGL_lose_context').loseContext()")
        pg.wait_for_function(f"Place._look.P && Place._look.P.made && Place._look.canvas.isConnected && {READY}", timeout=60000)
        check("a graphics card lost in the camp: the camp comes back by itself", pg.evaluate("document.querySelectorAll('.cp-view canvas.pl-view').length") == 1)
        pg.close()
        pg = page("state=siege")
        pg.evaluate("(() => { const c = Bridge.call; Bridge.call = (a, b) => a === 'camp' ? (window.__asked = (window.__asked || 0) + 1, c(a, b).then((d) => Object.assign(d, { place: Object.assign({}, d.place, { sign: 'snowshoes', things: 99 }) }))) : c(a, b); })()")
        pg.mouse.move(500, 300)
        pg.mouse.move(560, 340)
        at_once = pg.evaluate("window.__asked || 0")
        pg.evaluate("Game._state.campAt -= 3600000")
        pg.mouse.move(400, 300)
        pg.wait_for_timeout(500)
        check("left open for an hour, the camp asks what day it is, once", at_once == 0 and pg.evaluate("window.__asked") == 1 and pg.evaluate("Place.world.things") == 99, [at_once, pg.evaluate("window.__asked")])
        pg.close()

        # ---- walking
        pg = page("state=siege")
        at = row.index(home)
        for step, k in [("ArrowLeft", row[at - 1]), ("ArrowRight", home)] + ([("ArrowRight", row[at + 1])] if at + 1 < len(row) else []):
            pg.keyboard.press(step)
            there(pg, k)
            pg.evaluate("Place._look.step(.05, 2)")
            check(f"{step} walks to {k}", pg.evaluate("document.getElementById('locus').textContent") == pg.evaluate(f"CAMP_ART.places['{k}'].name"))
        for _ in range(4):
            pg.keyboard.press("ArrowLeft")
            pg.wait_for_function("Place.key === Camp.here", timeout=60000)
            pg.wait_for_timeout(1200)
        check("the camp has an end", pg.evaluate("Camp.here") == row[0])
        pg.evaluate("window.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', repeat: true, bubbles: true }))")
        check("a held key doesn't walk", pg.evaluate("Camp.here") == row[0])
        pg.keyboard.press(" ")
        check("Space brings the war table close", pg.evaluate("!!document.querySelector('#screen > .table') && !Camp.on"))
        pg.keyboard.press("Escape")
        there(pg, row[0])
        check("Esc goes back to where one stood", pg.evaluate("Camp.on"))
        pg.keyboard.press("Escape")
        check("Esc in the camp pauses, as before", pg.evaluate("!document.getElementById('overlay').hidden"))
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(200)
        check("nobody walks behind a menu", pg.evaluate("Camp.here") == row[0])
        pg.keyboard.press("Escape")

        # ---- the keys, from any place
        for key, want in (("1", "encounter"), ("2", "encounter"), ("c", "stores"), ("m", "map"), ("r", "mind")):
            pg.evaluate("Game._state.view = 'place'; document.activeElement.blur()")
            pg.keyboard.press(key)
            pg.wait_for_timeout(500)
            check(f"{key} still opens {want}", pg.evaluate("Game._state.screen") == want and pg.evaluate("!Camp.on"), pg.evaluate("Game._state.screen"))
            pg.close()
            pg = page("state=siege")
        for key, want in (("p", ".plan"), ("l", ".spread"), ("Tab", ".overlay:not([hidden]) *")):
            pg.keyboard.press(key)
            pg.wait_for_timeout(300)
            check(f"{key} still opens its page", pg.evaluate(f"!!document.querySelector('{want}')"))
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(200)
        pg.close()

        # ---- names on their things
        grounds = {g: [k for k in v["row"] if k] for g, v in art["grounds"].items()}
        for (g, keys), (w, h) in [(a, b) for a in grounds.items() for b in ((1280, 720), (1280, 860), (1640, 720))]:
            pg = page(f"state=siege&ground={g}", w, h)
            keys = pg.evaluate("Camp._row()")  # those that have their pictures
            pg.evaluate("Game._state.view = 'place'")
            for n, k in enumerate(keys):
                while pg.evaluate("Camp.here") != k:
                    pg.evaluate(f"Camp.go({1 if n > keys.index(pg.evaluate('Camp.here')) else -1})")
                    pg.wait_for_timeout(100)
                    pg.wait_for_function(READY, timeout=60000)
                    pg.wait_for_timeout(200)
                bad = pg.evaluate("""() => { const all = []; for (const ex of [0, -1, 1]) { const E = Place._look.eye; E.x = E.tx = ex; E.y = E.ty = 0; Place._look.step(.05, 3); Camp.wake(true); all.push(...(() => { const box = (e) => e.getBoundingClientRect(), W = innerWidth, H = innerHeight, out = [], names = [...document.querySelectorAll('.cp-spot:not(.away):not(.mute)')].map((s) => [s.textContent, box(s.querySelector('.cp-name'))]);
                  const others = ['.cp-man .speech', '.cp-man .portrait', '.cp-first', '.cp-work .cp-line', '.topbar', '.hotkeys span', '.cp-way span'].flatMap((q) => [...document.querySelectorAll(q)].map((e) => [q, box(e)]));
                  const hit = (a, b) => a.left < b.right - 2 && b.left < a.right - 2 && a.top < b.bottom - 2 && b.top < a.bottom - 2;
                  names.forEach(([n, b], i) => { if (b.left < 0 || b.right > W || b.top < 0 || b.bottom > H) out.push(n + ' is cut off'); others.forEach(([q, o]) => { if (o.width && hit(b, o)) out.push(n + ' lies on ' + q); }); names.slice(i + 1).forEach(([m, c]) => { if (hit(b, c)) out.push(n + ' lies on ' + m); }); });
                  const q = document.querySelector('.cp-work'), w = q && box(q); if (w) if (w.bottom > H || w.right > W || w.left < 0) out.push('today is cut off'); return out.map((x) => x + ' (looking ' + ex + ')'); })()); } return all; }""")
                check(f"every name can be read in {k} at {w} x {h}", not bad, "; ".join(bad))
            pg.close()
        pg = page("state=siege")
        spot = pg.evaluate("(() => { const s = [...document.querySelectorAll('.cp-spot')].find((e) => /stall/.test(e.textContent)), b = s.querySelector('.cp-dot').getBoundingClientRect(); return [b.x + 4, b.y + 4]; })()")
        pg.mouse.move(*spot)
        pg.mouse.click(*spot)
        pg.wait_for_function("Game._state.screen === 'stores'", timeout=4000)
        check("a click goes up to a thing and into it", True)
        pg.keyboard.press("c")
        there(pg, home)
        check("and one comes back to where one was, standing upright", pg.evaluate("Place._look.eye.tz") == 1)
        pg.mouse.click(*spot)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(700)
        check("a click just before Enter opens nothing over the first card", pg.evaluate("Game._state.screen") == "encounter", pg.evaluate("Game._state.screen"))
        pg.close()
        pg = page("state=siege")
        pg.evaluate("document.body.classList.add('cp-still')")
        pg.mouse.move(300, 300)
        pg.mouse.move(420, 360)
        check("left alone the page clears, and a hand brings it back", pg.evaluate("!document.body.classList.contains('cp-still')"))
        pg.close()

        # ---- the war table: everything at hand, and the way to every place
        table = base.replace("home=fire", "home=table")
        hub = "window.Game && Game._state.screen === 'camp' && !!document.querySelector('#screen > .table')"
        for g, keys in grounds.items():
            pg = page(f"state=siege&ground={g}&home=table", wait=False)
            pg.goto(table + f"state=siege&ground={g}")
            pg.wait_for_function(hub)
            pg.evaluate("Game._state.storySnooze = true")
            names = pg.evaluate("[...document.querySelectorAll('.t-way')].map((e) => [e.dataset.place, e.querySelector('b').textContent, e.querySelector('i').textContent, e.querySelector('img').naturalWidth])")
            pg.wait_for_function("[...document.querySelectorAll('.table img')].every((i) => i.complete && i.naturalWidth)")
            keys = pg.evaluate("Camp._row()")
            check(f"every place of {g} lies on the table with its key", [n[0] for n in names] == keys and all(str(i + 3) in n[1].split() for i, n in enumerate(names)) and sum("Space" in n[1] for n in names) == 1, names)
            does = [w for n in names for w in n[2].split(", ") if w]
            check("and each thing is to be found in one place only", len(does) == len(set(does)) and len(does) >= 7, does)
            pg.click(f".t-way[data-place='{keys[-1]}']")
            there(pg, keys[-1])
            check("a click on a place goes there", True)
            pg.keyboard.press(str(3 + keys.index(keys[0])))
            there(pg, keys[0])
            check("a number goes there from another place too", True)
            pg.keyboard.press(" ")
            pg.wait_for_function(hub)
            pg.evaluate("window.dispatchEvent(new KeyboardEvent('keydown', { key: '4', repeat: true, bubbles: true }))")
            pg.keyboard.press("Tab")
            pg.wait_for_timeout(200)
            pg.keyboard.press("4")
            pg.wait_for_timeout(600)
            check("neither a held number nor one behind a menu goes anywhere", pg.evaluate("!Camp.on"))
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(200)
            pg.keyboard.press("4")
            there(pg, keys[1])
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(300)
            check("a number goes there from the table, and Enter studies from there", pg.evaluate("Game._state.screen") == "encounter")
            pg.close()
        pg = page("state=siege&home=table", wait=False)
        pg.goto(table + "state=siege")
        pg.wait_for_function(hub)
        pg.keyboard.press("5")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(3200)
        check("Enter right after a number studies, and nobody is taken away from the card", pg.evaluate("Game._state.screen") == "encounter" and pg.evaluate("!Camp.on"))
        pg.close()

        # ---- how loud it is
        pg = page("state=siege&home=table", wait=False)
        pg.goto(table + "state=siege")
        pg.wait_for_function(hub)
        pg.evaluate("window.__kept = {}; const c = Bridge.call; Bridge.call = (a, b) => { if (/setting/.test(a)) window.__kept[b.key] = b.value; return c(a, b); }; Game._state.settings.amb_volume = .3")
        for k in ".." + ",,,":
            pg.keyboard.press(k)
        pg.wait_for_timeout(700)
        check("comma and full stop change what is around, and it is kept", abs(pg.evaluate("Volume.around()") - .25) < .001 and abs((pg.evaluate("window.__kept.amb_volume") or 0) - .25) < .001, pg.evaluate("[Volume.around(), window.__kept]"))
        check("the game's own sounds stay as they were", pg.evaluate("Game._state.settings.sfx_volume") == 0)
        for _ in range(8):
            pg.keyboard.press(",")
        pg.wait_for_timeout(300)
        check("all the way down it is silent", pg.evaluate("Volume.around()") == 0 and not pg.evaluate("Around.on"))
        pg.click("#btnSound")
        pg.evaluate("(() => { const i = document.querySelector('#vol [data-vol=amb_volume]'); i.value = 40; i.dispatchEvent(new Event('input', { bubbles: true })); })()")
        pg.wait_for_timeout(200)
        check("the button in the bar has it as a slider", pg.evaluate("Volume.around()") == .4 and pg.evaluate("Around.on"))
        pg.keyboard.press("Escape")
        check("Esc closes only that", pg.evaluate("document.getElementById('vol').hidden && document.getElementById('overlay').hidden"))
        pg.keyboard.press("Enter")
        pg.wait_for_selector("#answer, input[type=text]")
        now = pg.evaluate("Volume.around()")
        pg.keyboard.type("a,.")
        check("in an answer they are only letters", pg.evaluate("Volume.around()") == now)
        pg.close()

        # ---- what studying does
        pg = page("state=siege&study=.1")
        before = pg.evaluate("Place.world.study")
        pg.evaluate("Game._state.camp.place = Object.assign({}, Game._state.camp.place, { study: 1 }); const c = Bridge.call; Bridge.call = (a, b) => a === 'camp' ? c(a, b).then((d) => Object.assign(d, { place: Object.assign({}, d.place, { study: 1 }) })) : c(a, b); 0")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(300)
        pg.evaluate("Place._look.hold(false)")
        pg.evaluate("(() => { const b = document.createElement('button'); b.dataset.action = 'to-camp'; document.body.appendChild(b); b.click(); b.remove(); })()")
        pg.wait_for_function("Camp.on", timeout=20000)
        at_first = pg.evaluate("Place.world.study")
        pg.wait_for_function("Place.world.study > .99", timeout=30000)
        check("after a session one comes back to the fire, and it grows while one watches", before == .1 and at_first < .5 and pg.evaluate("Camp.here") == home, [before, at_first])
        pg.close()

        # ---- behind a scene
        pg = page("state=unstarted")
        pg.evaluate("Place._look.hold(false)")
        pg.evaluate(PLAY, ["a1_night", "toll"])
        pg.wait_for_function("document.querySelector('.scene-layer').classList.contains('staged')", timeout=30000)
        check("a scene plays in its place, at its own hour", pg.evaluate("Place.key") == "toll.hall" and pg.evaluate("Place.world.at instanceof Date") and not pg.evaluate("Camp.on"))
        check("its weather is its own", pg.evaluate("Place.world.sign") in ("frost", "clear", "cloud", "snow", "mist", "thaw", "white"))
        pg.evaluate("Scene.play && 0")
        pg.close()
        pg = page("state=siege&ground=nowhere", wait=False)
        check("a ground nobody has drawn is still a camp", pg.evaluate("Camp.on || !!document.querySelector('#screen > .table')"))
        pg.close()
        browser.close()

        # ---- without a graphics card
        plain = p.chromium.launch(args=CPU)
        pg = page("state=siege", b=plain)
        check("without a graphics card the camp is there all the same", pg.evaluate("Place.plain && !!document.querySelector('.cp-view .pl-view')"))
        lit = pg.evaluate("(() => { const c = document.querySelector('.pl-view'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let s = 0; for (let i = 0; i < d.length; i += 40) s += d[i]; return s / (d.length / 40); })()")
        check("and it isn't dark", lit > 12, lit)
        look = "(() => { const c = document.querySelector('.pl-view'); return [...c.getContext('2d').getImageData(0, 0, c.width, c.height).data.filter((v, i) => i % 44 === 0)]; })()"
        pg.evaluate("Place.set({ kit: [], things: 0 })")
        pg.wait_for_timeout(1500)
        bare = pg.evaluate(look)
        pg.evaluate("Place.set({ kit: ['boots', 'baskets'] })")
        pg.wait_for_timeout(2000)
        more = pg.evaluate(look)
        check("what was bought stands there too", sum(abs(a - b) > 12 for a, b in zip(bare, more)) > 40, sum(abs(a - b) > 12 for a, b in zip(bare, more)))
        pg.keyboard.press("ArrowLeft")
        there(pg, row[row.index(home) - 1])
        check("one walks there too", True)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(300)
        check("and studies", pg.evaluate("Game._state.screen") == "encounter")
        pg.evaluate("(() => { const b = document.createElement('button'); b.dataset.action = 'to-camp'; document.body.appendChild(b); b.click(); b.remove(); })()")
        pg.wait_for_function("Camp.on", timeout=20000)
        pg.wait_for_timeout(1500)
        check("and comes back to a camp that is there", pg.evaluate("!!document.querySelector('.cp-view .pl-view')") and light(pg) > 12, light(pg))
        plain.close()
        check("no script errors", not errors, errors[:3])
    server.shutdown()
    print(f"{sum(results)} of {len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
