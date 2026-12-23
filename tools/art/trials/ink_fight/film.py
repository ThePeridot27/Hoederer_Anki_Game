"""Step the page's clock and take the frames: film.py out_folder scale fps [t,t,t for stills]"""
import sys, base64, os, functools, http.server, threading
from playwright.sync_api import sync_playwright
here = os.path.dirname(os.path.abspath(__file__))
out, k, fps = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
want = [float(v) for v in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
os.makedirs(out, exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=here)); threading.Thread(target=s.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"]); pg = b.new_page(viewport={"width": 1280, "height": 720})
    pg.on("pageerror", lambda e: print("ERR", e))
    pg.goto(f"http://127.0.0.1:{s.server_port}/index.html#film")
    pg.evaluate("k => { window.cv = document.getElementById('c'); window.x = Fight.setup(cv, k); }", k)
    end = pg.evaluate("Fight.T.end"); n = int((end + .2) * fps); marks = [round(t * fps) for t in want] if want else range(n)
    for i in range(n):
        if i: pg.evaluate("d => Fight.step(d)", 1 / fps)
        if i in marks:
            d = pg.evaluate("() => { Fight.draw(x); return cv.toDataURL('image/jpeg', .95); }")
            open(f"{out}/{i:04d}.jpg", "wb").write(base64.b64decode(d.split(",")[1]))
    import json; json.dump(pg.evaluate('Fight.state().log'), open(out + '/log.json', 'w')); print(pg.evaluate('Fight.state().log'))
    b.close()
