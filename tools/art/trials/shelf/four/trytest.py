import http.server, threading, functools
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory="page")); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{srv.server_port}/index.html"
bad = []
def ok(n, v): print("PASS" if v else "FAIL", n); v or bad.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]); pg = b.new_page(viewport={"width": 900, "height": 700}); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("response", lambda r: errs.append(r.url) if r.status >= 400 and "favicon" not in r.url else None)
    pg.goto(base); pg.wait_for_function("document.documentElement.dataset.ready", timeout=60000); txt = lambda s: pg.inner_text(s)
    first = txt("#today"); ok("opens with the day's theme", pg.get_attribute(".picks [aria-pressed=true]", "data-t") in ("wagon", "sky", "garden", "records")); pg.keyboard.press("Space"); ok("Space reveals", pg.locator("#card dl").count() == 1); q = txt("#card h1"); pg.keyboard.press("Space"); ok("Space again takes the next card", txt("#card h1") != q and pg.locator("#card dl").count() == 0); ok("one answered", txt("#count").startswith("1 of"))
    pg.keyboard.press("Space"); pg.keyboard.press("1"); ok("a missed card does not count", txt("#count").startswith("1 of"))
    seen = [first]
    for i in range(8): pg.click("#next"); pg.wait_for_timeout(1500); seen.append(txt("#today")); ok(f"day {i + 2}: {seen[-1]}, picture follows", pg.evaluate("document.getElementById('card').className").find({"The sky over the camp": "t-sky", "The winter garden": "t-garden", "The book wagon": "t-wagon", "The records room": "t-records"}[seen[-1]]) >= 0)
    ok("never the same two days running", all(a != b for a, b in zip(seen, seen[1:]))); ok("a new day starts at none", txt("#count").startswith("0 of")); ok("four themes in the first days", len(set(seen)) == 4)
    pg.reload(); pg.wait_for_function("document.documentElement.dataset.ready"); ok("the same day gives the same theme again", txt("#today") == first)
    for v in (30, 40, 75, 100, 10): pg.evaluate(f"(() => {{ const e = document.getElementById('far'); e.value = {v}; e.dispatchEvent(new Event('input')); }})()"); pg.wait_for_timeout(700)
    pg.wait_for_timeout(6000); ok("slider moved about without a fault", not errs); print(errs[:5])
    pg.wait_for_timeout(500); a = pg.screenshot(); pg.wait_for_timeout(900); ok("the picture moves", a != pg.screenshot())
    pg.click('.picks [data-t="wagon"]'); pg.wait_for_timeout(1500); pg.keyboard.press("Space"); ok("Space still reveals after a click on a theme", pg.locator("#card dl").count() == 1)
    for t in ("sky", "garden", "wagon", "records"):
        pg.goto(base + "?long=1&open=1&theme=" + t); pg.wait_for_function("document.documentElement.dataset.ready"); r = pg.evaluate("(() => { const s = document.getElementById('stage').getBoundingClientRect(), c = document.getElementById('card').getBoundingClientRect(), h = document.querySelector('#card h1').getBoundingClientRect(), x = document.querySelector('#card .text'); const a = x.scrollTop; x.scrollTop = 9999; return [c.top - s.top, h.top - s.top, x.scrollTop > a, x.scrollTop + x.clientHeight >= x.scrollHeight - 2]; })()"); ok(f"{t}: a long answer stays inside and can be read to its end ({[round(v) if not isinstance(v, bool) else v for v in r]})", r[0] > 0 and r[1] > 0 and r[2] and r[3])
    pg2 = b.new_context(reduced_motion="reduce", viewport={"width": 900, "height": 700}).new_page(); pg2.goto(base); pg2.wait_for_function("document.documentElement.dataset.ready"); pg2.wait_for_timeout(1500); a = pg2.screenshot(clip={"x": 0, "y": 0, "width": 900, "height": 300}); pg2.wait_for_timeout(900); ok("still for whoever asked for less motion", a == pg2.screenshot(clip={"x": 0, "y": 0, "width": 900, "height": 300}))
    b.close()
print("failed:", bad)
