"""The camp's places (D101) in a real browser, on their test page (no Anki). Needs playwright, a Chromium and a few minutes.

    python tests/ui/place_checks.py [PICTURES_FOLDER]

Without a graphics card a picture takes a moment, so the page's clock is stopped and stepped here (Place._look).
"""

from __future__ import annotations

import functools
import http.server
import os
import subprocess
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = sys.argv[1] if len(sys.argv) > 1 else ""
GPU = ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
results: list[bool] = []

HELP = """window.LK = Place._look; LK.hold(true);
window.at = (h, sign, study, away) => { const d = new Date(2026, 11, 25); d.setHours(Math.floor(h), Math.round(h % 1 * 60), 0, 0); Place.set({ at: d, sign, study, away, things: 0 }); };
window.pic = async (t) => { for (let i = 0; i < 4; i++) await LK.compose(); LK.veil = 1; LK.time(t || 50); LK.someone(0); LK.step(.02, 2); };
window.look = () => { const g = LK.gl, w = LK.canvas.width, h = LK.canvas.height, b = new Uint8Array(w * h * 4); LK.step(.0001, 1); g.readPixels(0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, b); return { b, w, h, err: g.getError() }; };
window.seen = () => { const p = look(); let s = 0, hi = 0, lo = 0, n = p.w * p.h, r = 0, bl = 0; for (let i = 0; i < p.b.length; i += 4) { const l = p.b[i] * .21 + p.b[i + 1] * .72 + p.b[i + 2] * .07; s += l; r += p.b[i]; bl += p.b[i + 2]; if (l > 250) hi++; if (l < 6) lo++; } return { mean: s / n, burnt: hi / n, black: lo / n, warm: (r - bl) / n, err: p.err }; };
window.differ = (a, b) => { let s = 0; for (let i = 0; i < a.length; i += 4) s += Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]); return s / (a.length / 4 * 3); }; 0"""


def check(name: str, ok, detail="") -> None:
    results.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  [{detail}]"), flush=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass


def main() -> int:
    folder = tempfile.mkdtemp()
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "preview", "camp", "build.py"), folder + "/page"], check=True, stdout=subprocess.DEVNULL)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=folder + "/page"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/index.html"
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GPU)

        def page(before="", width=1280, height=720):
            pg = browser.new_page(viewport={"width": width, "height": height})
            pg.on("pageerror", lambda e: errors.append(str(e)))
            if before:
                pg.add_init_script(before)
            pg.goto(url)
            return pg

        pg = page()
        pg.evaluate(HELP)
        pg.wait_for_function("LK.P && LK.P.made", timeout=90000)
        check("the place comes up", True)
        bad = []
        for sign in ("frost", "cloud", "snow", "mist", "thaw", "white"):
            for h in (0, 3.5, 6.6, 7.8, 9.5, 12, 14.8, 16.2, 17.2, 19.5, 22.5):
                s = pg.evaluate("async ([h, w]) => { at(h, w, .6, 0); await pic(); return seen(); }", [h, sign])
                if s["err"] or not 9 < s["mean"] < 215 or s["burnt"] > .30 or s["black"] > .45:
                    bad.append((sign, h, {k: round(v, 2) for k, v in s.items()}))
        check("every hour in every weather can be seen: not black, not burnt out", not bad, bad[:6])
        day = pg.evaluate("async () => { at(12, 'cloud', .6, 0); await pic(); return seen(); }")
        night = pg.evaluate("async () => { at(23, 'cloud', .6, 0); await pic(); return seen(); }")
        check("night is darker and warmer than day", night["mean"] < day["mean"] * .6 and night["warm"] > day["warm"] + 5, (day, night))
        r = pg.evaluate("""async () => { const o = []; for (const s of ['cloud', 'snow', 'mist', 'thaw']) { const b = []; for (const h of [8.5, 12.1, 15.2]) { at(h, s, .6, 0); Place.set({ steady: true }); await pic(); b.push(look().b.slice()); } o.push([s, differ(b[0], b[1]), differ(b[1], b[2]), differ(b[0], b[2])]); } Place.set({ steady: false }); return o; }""")
        check("morning, noon and afternoon look different in every weather (D107)", all(min(x[1:]) > 4 for x in r), r)
        r = pg.evaluate("""async () => { const o = []; for (const s of ['snow', 'frost']) { at(9, s, .6, 0); await pic(); o.push(Place.burn.torch); } return o; }""")
        check("on a dark day somebody lights the lanterns, on a clear one nobody does", r[0] > .5 and r[1] < .05, r)
        low, full = (pg.evaluate("async (s) => { at(20, 'cloud', s, 0); await pic(); return [seen(), Place.fire]; }", s) for s in (0, 1))
        check("the fire grows with the day's work, and lights the yard", full[1] > low[1] * 2 and full[0]["mean"] > low[0]["mean"] * 1.15, (low, full))
        r = pg.evaluate("""async () => { at(20, 'cloud', .7, 0); await pic(); const a = look().b.slice(), m = LK.P.made; at(20, 'cloud', .7, 1); await pic(); const b = look().b.slice(), fire = Place.fire; at(20, 'cloud', .7, .4); await pic(); const c = look().b.slice(); at(20, 'cloud', .7, 0); await pic(); const d = look().b.slice(); return [differ(a, b), differ(a, c), differ(b, c), differ(a, d), fire, m === LK.P.made]; }""")
        check("days away snow it in, and coming back brings back exactly what was there", r[0] > 4 and r[1] > 1 and r[2] > 1 and r[3] < 1.5 and r[4] < .1 and r[5], r)
        r = pg.evaluate("""async () => { at(20, 'cloud', .7, 0); await pic(); const a = look().b.slice(), whole = LK.P.k, out = []; let n = 0; const g = LK.gl, up = g.texImage2D.bind(g); g.texImage2D = (...x) => { n++; up(...x); };
            for (const s of [.1, .4, 1, .7]) { n = 0; at(20, 'cloud', s, 0); await pic(); out.push([LK.P.made, n]); } delete g.texImage2D; return [out, differ(a, look().b), whole]; }""")
        made = [x[0] for x in r[0]]
        check("the heap of logs is exchanged by itself, and the old one comes back the same", len(set(made)) == 4 and max(x[1] for x in r[0]) < 10 and r[1] < 1.0, r)
        n = pg.evaluate("""async () => { const seen = new Set(); for (let i = 0; i < 9; i++) { at(12, 'cloud', .7, 0); Place.set({ things: i }); await pic(); seen.add(LK.P.made); } return seen.size; }""")
        check("small things lie differently from day to day", n >= 4, n)
        r = pg.evaluate("""async () => { at(12, 'cloud', .7, 0); Place.set({ things: 0, kit: [] }); await pic(); const z = look().b.slice(); await pic(); const a = look().b.slice(); Place.set({ kit: ['baskets'] }); await pic(); const b = look().b.slice(); Place.set({ kit: [] }); await pic(); return [differ(a, b), differ(a, look().b), differ(z, a)]; }""")  # fire and smoke never stand still: the last number is what they alone do
        check("what comes from the stall stands there, and put away again it is gone", r[0] > r[2] * 2 and r[1] < r[0] * .5, r)
        r = pg.evaluate("""async () => { at(21, 'cloud', .8, 0); await pic(); for (let i = 0; i < 80 && !LK.P.shadow; i++) await new Promise(f => setTimeout(f, 100)); if (!LK.P.shadow) return null; LK.someone(0); LK.step(.001, 1); const a = look().b.slice(); LK.someone(1); LK.step(.001, 1); return differ(a, look().b); }""")
        check("somebody can stand behind the canvas", r is not None and r > .15, r)
        r = pg.evaluate("""async () => { at(20, 'snow', .8, 0); await pic(); const a = look().b.slice(); Place.look(1, .5); LK.step(.05, 90); const b = look().b.slice(); Place.look(0, 0); LK.step(.05, 120); Place.lean([.63, .75], 2); LK.step(.05, 120); const w = Place.where([.63, .75]); Place.lean(null); LK.step(.05, 160); return [differ(a, b), w, LK.eye.z]; }""")
        check("the eye looks round, leans in and steps back", r[0] > 5 and abs(r[1][0] - .5) < .12 and abs(r[1][1] - .5) < .16 and abs(r[2] - 1) < .01, r)
        pg.set_viewport_size({"width": 1000, "height": 900})
        r = pg.evaluate("async () => { LK.step(.01, 1); const s = seen(); return [LK.canvas.width, LK.canvas.height, s.mean, s.err]; }")
        check("another window size", r[0] == 1000 and r[2] > 9 and not r[3], r)
        pg.set_viewport_size({"width": 1280, "height": 720})
        # the graphics card goes away (sleep, a driver update) and comes back
        r = pg.evaluate("""async () => { const c = LK.canvas, x = LK.gl.getExtension('WEBGL_lose_context'); x.loseContext(); for (let i = 0; i < 300 && !(LK.P && LK.P.made && LK.canvas !== c); i++) await new Promise(f => setTimeout(f, 100)); if (!LK.P || !LK.P.made) return null; at(12, 'cloud', .6, 0); await pic(); return seen(); }""")
        check("the graphics card is lost and found", r and r["mean"] > 40 and not r["err"], r)
        # left alone it runs by itself
        r = pg.evaluate("async () => { LK.hold(false); const a = performance.now(); await new Promise(f => setTimeout(f, 3000)); const m = Place.meter(); Place.stop(); return m; }")
        check("it runs by itself and measures how fast", r["ms"] > 0 and r["w"] > 300, r)
        check("sounds come from where things stand", pg.evaluate("""async () => { Around.start(CAMP_ART.places['toll.yard'].sounds); for (let i = 0; i < 60; i++) { await new Promise(f => setTimeout(f, 100)); const l = Around._loops(); if (Object.keys(l).length === 6 && Object.keys(l).every(k => l[k].src)) { Around._tick(); const ok = l.fire.pan.pan.value > .05; Around.stop(); return ok && !Around.on; } } return false; }"""))
        if OUT:
            os.makedirs(OUT, exist_ok=True)
            pg.screenshot(path=OUT + "/place.png")
        pg.close()
        pg = page("HTMLCanvasElement.prototype.getContext = (o => function (k, ...a) { return k === 'webgl2' ? null : o.call(this, k, ...a); })(HTMLCanvasElement.prototype.getContext);")
        pg.wait_for_timeout(1500)
        check("without WebGL2 it says so and nothing breaks", pg.evaluate("Place.dead && !document.getElementById('fail').hidden"))
        browser.close()
    check("no errors on the page", not errors, errors[:3])
    print(f"{sum(results)} of {len(results)}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
