import http.server, threading, functools
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory="page")); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{srv.server_port}/index.html"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]); pg = b.new_page(viewport={"width": 390, "height": 800}); pg.on("pageerror", lambda e: print("error:", e))
    for i, t in enumerate(("sky", "records")):
        pg.goto(f"{base}?theme={t}&p=1&still=3&open=1"); pg.wait_for_function("document.documentElement.dataset.ready"); pg.wait_for_timeout(700); print(t, "wider than the screen:", pg.evaluate("document.documentElement.scrollWidth - innerWidth")); pg.screenshot(path=f"out/ph{i}.png", full_page=True)
    b.close()
