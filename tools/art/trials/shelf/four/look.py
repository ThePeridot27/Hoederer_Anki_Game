"""look.py NAME theme p [js] [clip x,y,w,h] [scale]: one picture of the page with whatever js does first."""
import sys, http.server, threading, functools, os
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory="page")); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{srv.server_port}/index.html"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]); jobs = [j.split("|") for j in (open(sys.argv[1][1:]).read().strip().split("\n") if sys.argv[1][0] == "@" else sys.argv[1:])]
    for name, theme, at, js, clip, sc, q in [(j + [""] * 7)[:7] for j in jobs]:
        pg = b.new_page(viewport={"width": 1280, "height": 942}, device_scale_factor=float(sc or 1)); pg.on("pageerror", lambda e: print("error:", e)); pg.on("console", lambda m: print("console:", m.text) if m.type == "error" else None)
        pg.goto(f"{base}?theme={theme}&p={at}&still=3.3&seed=7{q}"); pg.wait_for_function("document.documentElement.dataset.ready", timeout=40000); pg.add_style_tag(content=".wait{display:none!important}")
        r = pg.evaluate("async()=>{" + js + "}") if js else None; pg.wait_for_timeout(700); c = [float(v) for v in clip.split(",")] if clip else [0, 0, 1280, 680]; pg.screenshot(path=f"out/{name}.png", clip=dict(x=c[0], y=c[1], width=c[2], height=c[3])); print(name, r); pg.close()
    b.close()
