import sys, http.server, threading, functools, cv2, numpy as np
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory="page")); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{srv.server_port}/index.html"
turn, a, b_, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]); pg = b.new_page(viewport={"width": 1280, "height": 942}); pg.on("pageerror", lambda e: print("error:", e))
    pg.goto(f"{base}?theme=wagon&p={a}&still=3&seed=7&turn={turn}"); pg.wait_for_function("document.documentElement.dataset.ready", timeout=40000); pg.add_style_tag(content=".wait,.card{display:none!important}")
    pg.evaluate(f"Shelf.go({b_}); Shelf.tick(.03)"); pg.wait_for_timeout(1500); pg.evaluate("Shelf.tick(.03)"); print(pg.evaluate("!!Shelf.road().roll")); F = []; t = 0
    for at in (.8, 1.6, 2.2, 2.7, 3.05, 3.5, 4.1, 4.7, 5.4, 6.4, 7.2, 7.9):
        while t < at: pg.evaluate("Shelf.tick(.05)"); t += .05
        pg.screenshot(path="out/f.png", clip=dict(x=440, y=90, width=400, height=300)); F.append(cv2.imread("out/f.png"))
    cv2.imwrite(out, np.vstack([np.hstack(F[i:i + 4]) for i in (0, 4, 8)]), [1, 90]); print(pg.evaluate("JSON.stringify([Shelf.road().at,Shelf.road().roll])")); b.close()
