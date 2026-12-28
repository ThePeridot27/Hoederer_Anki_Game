import http.server, threading, functools
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def end_headers(self): self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'"); super().end_headers()
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory="page")); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]); pg = b.new_page(viewport={"width": 1280, "height": 886}); bad = []; pg.on("console", lambda m: bad.append(m.text) if m.type == "error" else None); pg.on("pageerror", lambda e: bad.append(str(e)))
    pg.goto(f"http://127.0.0.1:{srv.server_port}/index.html"); pg.wait_for_selector("html[data-ready]", state="attached", timeout=60000); pg.wait_for_timeout(1500); print("under a strict page policy:", bad or "no fault", "|", pg.inner_text("#today"), "| cover gone:", pg.locator("#wait.gone").count() == 1); b.close()
