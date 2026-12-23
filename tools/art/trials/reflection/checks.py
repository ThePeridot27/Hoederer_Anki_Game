"""Drives the test page in a real browser: python checks.py. Prints PASS or FAIL per check."""
from shot import *
R = []
def ok(n, c, d=""): R.append(bool(c)); print(("PASS " if c else "FAIL ") + n, d if not c else "")
with sync_playwright() as p:
    errs = []; b, pg = open_page(p, 1280, 720, wait=7000); pg.on("pageerror", lambda e: errs.append(str(e)))
    ev = pg.evaluate; mode = lambda: ev("Reflection.mode")
    ok("all three kinds load", ev("['hall','office','station'].every(k => Reflection.kinds[k] && Reflection.kinds[k].ready)"))
    ok("every word is in one place", ev("(() => { const s = new Set(); Reflection.P.forEach(p => p.words.forEach(i => s.add(i))); return s.size === 2007 && Reflection.W.every((w, i) => Reflection.P[w.place].words.includes(i)); })()"))
    ok("the unmet are the last 592", ev("Reflection.W.filter(w => w.st === 'n').length") == 592)
    # every cluster inside the frame and reachable by the pointer
    fast(pg, .5)
    vis = ev("""() => { const o = Reflection.water, c = Math.cos(o.pitch), s = Math.sin(o.pitch), f = .66, a = 1280/720, t = Math.tan(f/2); let bad = []; Reflection.P.forEach((p, i) => { const dx = p.x - o.x, dy = 0 + s*o.d, dz = p.z - (o.z + c*o.d); const z = dy*s - dz*c, u = dy*c + dz*s; const nx = dx/(z*t*a), ny = u/(z*t); if (Math.abs(nx) > .99 || Math.abs(ny) > .97) bad.push([p.part, +nx.toFixed(2), +ny.toFixed(2)]); }); return bad; }""")
    ok("every cluster is inside the frame", len(vis) == 0, vis)
    # days away dims, and only what is held
    a = ev("Reflection.W.reduce((x, w) => x + w.L, 0)"); ev("(() => { const d = document.getElementById('days'); d.value = 60; d.dispatchEvent(new Event('input')); })()"); fast(pg, .3); c = ev("Reflection.W.reduce((x, w) => x + w.L, 0)"); pg.screenshot(path="/tmp/c_60.png", timeout=90000)
    ok("sixty days away dims the water", c < a * .75, (a, c)); ev("(() => { const d = document.getElementById('days'); d.value = 0; d.dispatchEvent(new Event('input')); })()"); ok("and it comes back", abs(ev("Reflection.W.reduce((x, w) => x + w.L, 0)") - a) < .01)
    # a real click on a cluster, found through the tip
    pg.mouse.move(640, 300); hit = None
    for x in range(560, 760, 12):
        pg.mouse.move(x, 330)
        if ev("!document.getElementById('tip').hidden"): hit = x; break
    ok("pointing at a cluster names it", hit is not None); part = ev("document.querySelector('#tip b').textContent"); pg.mouse.click(hit, 330); ok("a click sinks into it", mode() == "dive")
    pg.keyboard.press("x"); t = 0
    while mode() != "place" and t < 60: fast(pg, .3); pg.wait_for_timeout(40); t += 1
    ok("you arrive at the place that was clicked", ev("Reflection.place.p.part") == part and mode() == "place", (part, ev("Reflection.place.p.part")))
    n = ev("Reflection.place.n"); pg.keyboard.press("ArrowRight"); fast(pg, 4); ok("an arrow walks to the first door", abs(ev("Reflection.place.s")) < .01, ev("Reflection.place.s"))
    pg.keyboard.press("End"); fast(pg, 25); ok("End goes to the last door", abs(ev("Reflection.place.s") - (n - 1)) < .01); pg.keyboard.press("ArrowRight"); fast(pg, 2); ok("and no farther", ev("Reflection.place.ts") == n - 1)
    pg.keyboard.press("Home"); fast(pg, 25); ok("Home goes back to the way in", abs(ev("Reflection.place.s") + .85) < .01)
    pg.mouse.move(640, 300); pg.mouse.wheel(0, 200); fast(pg, 3); ok("the wheel walks", ev("Reflection.place.ts") == 0); pg.keyboard.press("Escape"); fast(pg, 4); ok("Esc rises to the water", mode() == "water")
    # zoom and drag
    pg.mouse.move(900, 300); pg.mouse.wheel(0, -900); fast(pg, 1.5); z = ev("Reflection.water.d"); ok("the wheel goes closer", z < 40, z); x0 = ev("Reflection.water.x"); pg.mouse.down(); pg.mouse.move(600, 320, steps=4); pg.mouse.up(); fast(pg, 1); ok("dragging moves the water and opens nothing", ev("Reflection.water.x") > x0 + 2 and mode() == "water", (x0, ev("Reflection.water.x"), mode())); pg.screenshot(path="/tmp/c_zoom.png", timeout=90000)
    pg.mouse.wheel(0, 3000); fast(pg, 2); ok("and back out to the whole", abs(ev("Reflection.water.d") - 63) < 3)
    # studying: held key, own word typed, typo, leaving halfway
    pg.keyboard.press("s"); t = 0
    while mode() != "study" and t < 80: fast(pg, .3); pg.wait_for_timeout(40); t += 1
    W = lambda k: ev("(k) => Reflection.W[Reflection.study.list[Reflection.study.at]][k]", k); fast(pg, 1)
    pg.keyboard.press("Enter"); ok("an empty answer is not an answer", ev("Reflection.study.phase") == "ask")
    pg.keyboard.insert_text(W("w")); pg.keyboard.press("Enter"); ok("typing the word itself is not an answer", ev("Reflection.study.phase") == "ask"); ev("document.getElementById('typed').value = ''")
    good = W("r"); st0 = W("st"); pg.keyboard.insert_text(good); pg.keyboard.press("Enter"); ok("the right reading holds the word", ev("Reflection.study.phase") == "told" and W("st") == "h" and W("L") == 1)
    for _ in range(3): pg.keyboard.down("Enter")
    pg.keyboard.up("Enter"); ok("a held Enter moves on one card only", ev("Reflection.study.at") == 1 and ev("Reflection.study.phase") == "ask", ev("Reflection.study.at"))
    pg.wait_for_timeout(500); fast(pg, 1.5); r = W("r"); slip = r[:-1] + ("か" if r[-1] != "か" else "き")
    if len(r) >= 2:
        pg.keyboard.insert_text(slip); pg.keyboard.press("Enter"); ok("one letter off gets a second try", ev("Reflection.study.phase") == "ask"); ev("document.getElementById('typed').value = ''")
    pg.keyboard.press("Shift+Enter"); ok("'I don't know' leaves a candle", W("st") == "c" and .1 < W("L") < .2); pg.keyboard.press("Escape"); fast(pg, 4); ok("leaving halfway keeps what was answered", mode() == "water" and ev("Reflection.W.filter(w => w.shown != null).length") == 0)
    ev("document.getElementById('horror').click()"); ok("horror can be switched off", not ev("document.getElementById('horror').checked")); ev("document.getElementById('sound').click()")
    ok("no errors on the page", not errs, errs); b.close()
    for (w, h) in ((1366, 768), (1920, 1080), (720, 800), (390, 780)):
        b, pg = open_page(p, w, h, wait=5000); fast(pg, .3); f = f"/tmp/v_{w}.png"; pg.screenshot(path=f, timeout=120000)
        over = pg.evaluate("""() => { const v = [...document.querySelectorAll('#head,#bar,#test')].filter(e => !e.hidden).map(e => e.getBoundingClientRect()); const out = v.filter(r => r.left < -1 || r.right > innerWidth + 1 || r.top < -1 || r.bottom > innerHeight + 1).length; let hit = 0; for (let i = 0; i < v.length; i++) for (let j = i + 1; j < v.length; j++) if (v[i].left < v[j].right && v[j].left < v[i].right && v[i].top < v[j].bottom && v[j].top < v[i].bottom) hit++; return [out, hit]; }"""); ok(f"nothing overlaps or leaves the screen at {w} x {h}", over == [0, 0], over); b.close()
print(sum(R), "of", len(R))
