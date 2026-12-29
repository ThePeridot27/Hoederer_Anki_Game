"""flap.py out.jpg name-hour t ...: the canvas at the back of the wagon at several moments"""
import sys, http.server, threading, functools, cv2, numpy as np
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory="page")); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{srv.server_port}/index.html"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]); pg = b.new_page(viewport={"width": 1280, "height": 942}, device_scale_factor=1.25); pg.on("pageerror", lambda e: print("error:", e)); pg.on("console", lambda m: print(m.text[:200]) if m.type == "error" else None)
    pg.goto(f"{base}?theme=wagon&p=.1&still=3&seed=7"); pg.wait_for_function("document.documentElement.dataset.ready", timeout=40000); pg.add_style_tag(content=".wait,.card,.acts{display:none!important}"); F = []; n, h = sys.argv[2].split("-")
    for t in sys.argv[3:]: pg.evaluate(f"async()=>{{await Shelf.visit('{n}',{h});Shelf.still({t});}}"); pg.wait_for_timeout(200); pg.screenshot(path="out/f.png", clip=dict(x=400, y=60, width=480, height=350)); F.append(cv2.imread("out/f.png"))
    while len(F) % 2: F.append(F[-1] * 0)
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(F[i:i + 2]) for i in range(0, len(F), 2)]), [1, 90]); print(pg.evaluate("Shelf.fault()")); b.close()
