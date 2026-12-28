"""How loud each place is beside an answer: reads the mix out of the page and does it by hand."""
import subprocess, numpy as np, json, http.server, threading, functools
from scipy.signal import butter, sosfilt
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory="page")); threading.Thread(target=srv.serve_forever, daemon=True).start()
SR = 32000; C = {}
def pcm(n):
    if n not in C: C[n] = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f"page/snd/{n}.ogg", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
    return C[n]
W = butter(2, [150, 6000], "bp", fs=SR, output="sos")  # what the ear makes much of
def lp(x, f): return sosfilt(butter(2, min(f or 16000, 15000), "lp", fs=SR, output="sos"), x)
db = lambda v: 20 * np.log10(v + 1e-9)
def top(x, w=.4): x = sosfilt(W, x); n = int(w * SR); e = np.sqrt(np.convolve(x ** 2, np.ones(n) / n, "same")); return e.max()
def loop(n): x = pcm(n); return np.tile(x, int(np.ceil(20 * SR / len(x))))[:20 * SR]
heal = np.mean([db(top(pcm(f"heal_{i}")) * .52) for i in range(1, 11)]); print("an answer: %.1f dB" % heal)
TAKE = dict(step=8, canvas=4, creak=2, crow=2, drop=2, talk=3, birds=3, sough=3, paper=3, click=4)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); pg.goto(f"http://127.0.0.1:{srv.server_port}/index.html"); pg.wait_for_function("window.Sound&&window.Room"); roads = pg.evaluate("Object.keys(Sound.road)")
    S = [("sky 0", dict(theme="sky", p=0, stage=1)), ("sky 1", dict(theme="sky", p=1, stage=1))] + [(f"garden {i + 1}", dict(theme="garden", p=v, stage=i + 1)) for i, v in enumerate((0, .3, .55, .8, 1))] + [("records 0", dict(theme="records", p=0, stage=1)), ("records .7", dict(theme="records", p=.7, stage=1)), ("records end", dict(theme="records", p=.9, stage=2))] + [("road " + r, dict(theme="wagon", p=.5, stage=1, road={"name": r}, roll=False)) for r in roads]
    for n, st in S:
        beds, now = pg.evaluate("(s)=>{Sound.state(s);return Sound.want()}", st); m = np.zeros(20 * SR)
        for k, (g, f, *_) in beds.items(): m += lp(loop(k), f) * g * .7
        ones = ["%s %.0f" % (q[0], db(np.mean([top(lp(pcm(q[0] + (f"_{i}" if q[0] in TAKE else "")), q[4])) for i in range(1, TAKE.get(q[0], 1) + 1)]) * q[3] * .7) - heal) for q in now]
        print("%-14s bed %.1f dB under an answer; single: %s" % (n, heal - db(np.sqrt((sosfilt(W, m) ** 2).mean())), ", ".join(ones)))
    ev = pg.evaluate("Object.entries(Room.events).map(([k,e])=>[k,(e.snd||[]).map(s=>[s[1],s[2]])])")
    for k, L in ev: print(k, ["%s %.0f" % (n, db(np.mean([top(lp(pcm({"roof": "step"}.get(n, n) + (f"_{i}" if {"roof": "step"}.get(n, n) in TAKE else "")), o["lp"])) for i in range(1, TAKE.get({"roof": "step"}.get(n, n), 1) + 1)]) * o["g"] * .7) - heal) for n, o in L if n != "hush"])
    print("roll", round(db(top(pcm("roll")) * .55 * .7) - heal, 1)); b.close()
