import sys, http.server, threading, functools, cv2, numpy as np
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory="page")); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{srv.server_port}/index.html"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]); pg = b.new_page(viewport={"width": 1280, "height": 942}); pg.on("pageerror", lambda e: print("error:", e))
    pg.goto(f"{base}?theme=records&p=.6&still=3&seed=7"); pg.wait_for_function("document.documentElement.dataset.ready", timeout=40000); pg.add_style_tag(content=".wait,.card,.acts,.shade{display:none!important}"); pg.wait_for_timeout(500); F = []
    for c in sys.argv[1].split(","):
        pg.evaluate("Room.cut=[%s];Shelf.still(3)" % ",".join(f"'{x}'" for x in c)); pg.screenshot(path="out/f.png", clip=dict(x=0, y=0, width=800, height=680)); im = cv2.imread("out/f.png"); cv2.putText(im, c, (8, 60), 0, 1, (255, 255, 255), 2); F.append(im)
    n = 2; cv2.imwrite("out/cuts.jpg", np.vstack([np.hstack(F[i:i + n]) for i in range(0, len(F), n)]), [1, 90]); b.close()
