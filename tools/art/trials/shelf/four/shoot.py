import sys, asyncio, http.server, threading, functools, os
from playwright.sync_api import sync_playwright
os.chdir(".")
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory="page")); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{srv.server_port}/index.html"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]); pg = b.new_page(viewport={"width": 1280, "height": 942}); pg.on("console", lambda m: print("console:", m.text) if m.type in ("error", "warning") else None); pg.on("pageerror", lambda e: print("error:", e))
    for q in sys.argv[1:]:
        name, theme, at, op = q.split(","); pg.goto(f"{base}?theme={theme}&p={at}&still=3.3&seed=7" + (os.environ.get("MORE") or "") + ("&open=1" if op != "0" else "") + ("&long=1" if op == "2" else "")); pg.wait_for_function("document.documentElement.dataset.ready", timeout=25000); pg.wait_for_timeout(900); pg.screenshot(path=f"out/{name}.png", clip={"x": 0, "y": 0, "width": 1280, "height": 942}); print(name)
    b.close()
