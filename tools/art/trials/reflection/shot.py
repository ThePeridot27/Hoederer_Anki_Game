import http.server, functools, threading, sys, os
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def serve():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=os.path.join(os.path.dirname(os.path.abspath(__file__)), "page"))); threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_port}/index.html"
def open_page(p, w=1280, h=720, wait=1500):
    b = p.chromium.launch(args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    pg = b.new_page(viewport={"width": w, "height": h}); pg.on("console", lambda m: print("LOG", m.text[:400]) if m.type in ("error", "warning") and "fonts.g" not in m.text else None); pg.on("pageerror", lambda e: print("ERR", str(e)[:600]))
    pg.goto(serve(), wait_until="domcontentloaded"); pg.wait_for_function("window.Reflection && Reflection.mode==='water'", timeout=60000); pg.evaluate("Reflection.hold(true)"); pg.evaluate(FAST); pg.wait_for_timeout(wait); return b, pg
FAST = """window.fast = (dt, n) => { const g = document.getElementById('view').getContext('webgl2'), a = g.drawArrays, e = g.drawElements; g.drawArrays = g.drawElements = () => {}; Reflection.step(dt, n - 1); g.drawArrays = a.bind(g); g.drawElements = e.bind(g); delete g.drawArrays; delete g.drawElements; Reflection.step(dt, 1); }"""
def fast(pg, sec): pg.evaluate("(n) => fast(.05, n)", max(2, int(sec / .05)))
def goto(pg, i):
    pg.evaluate("(i) => Reflection.sink(i)", i)
    for _ in range(80):
        fast(pg, .5); pg.wait_for_timeout(40)
        if pg.evaluate("Reflection.mode") in ("place", "study"): return
    print("never arrived")
def sheet(fs, out, cols=2, w=960):
    from PIL import Image
    h = w * 9 // 16; S = Image.new("RGB", (w * cols, h * -(-len(fs) // cols)))
    for k, f in enumerate(fs): S.paste(Image.open(f).convert("RGB").resize((w, h), Image.LANCZOS), (w * (k % cols), h * (k // cols)))
    S.save(out, quality=90)
