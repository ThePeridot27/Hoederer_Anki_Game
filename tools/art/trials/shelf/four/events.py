import sys, http.server, threading, functools, cv2, numpy as np
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory="page")); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{srv.server_port}/index.html"
at, what = sys.argv[1], sys.argv[2].split(",")
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]); pg = b.new_page(viewport={"width": 1280, "height": 942}); pg.on("pageerror", lambda e: print("error:", e)); pg.on("console", lambda m: print("console:", m.text) if m.type == "error" else None)
    pg.goto(f"{base}?theme=records&p={at}&still=3&seed=7"); pg.wait_for_function("document.documentElement.dataset.ready", timeout=40000); pg.add_style_tag(content=".wait,.card{display:none!important}"); R = []
    for k in what:
        pg.evaluate(f"for(let i=0;i<300&&Room.now&&i<1;i++);Room.some('{k}')"); L = pg.evaluate(f"Room.events['{k}'].len"); F = []; t = 0
        for i in range(5):
            to = L * (.10 + .20 * i)
            while t < to: pg.evaluate("Shelf.tick(.1)"); t += .1
            pg.screenshot(path="out/f.png", clip=dict(x=130, y=20, width=440, height=560)); im = cv2.imread("out/f.png"); cv2.putText(im, k, (8, 24), 0, .7, (255, 255, 255), 2); F.append(cv2.resize(im, (330, 420), interpolation=cv2.INTER_AREA))
        while t < L + .3: pg.evaluate("Shelf.tick(.1)"); t += .1
        R.append(np.hstack(F))
    cv2.imwrite("out/events.jpg", np.vstack(R), [1, 88]); b.close()
