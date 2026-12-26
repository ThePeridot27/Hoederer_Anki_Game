"""What the halls do behind the cards of the Siege and the watch (D108), in a real browser with a stepped clock.

    python tests/ui/halls_checks.py [folder for pictures]

It checks that every answer is met with light, that whatever is seldom ends with its card, never writes the word a card
asks for, never touches the card, and that nothing here flashes: the light of every frame is measured in tiles, after the
rule for photosensitive viewers (no more than three flashes within a second)."""
import functools
import http.server
import importlib.util
import os
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = sys.argv[1] if len(sys.argv) > 1 else ""
spec = importlib.util.spec_from_file_location("reflection_checks", os.path.join(ROOT, "tests", "ui", "reflection_checks.py"))
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)
check = rc.check

# The light of the hall while something happens, in 8 x 5 tiles, so many times a second (linear, 0 to 1)
LIGHT = """window.film = (sec, fps) => {
  const g = LK.gl, W = g.canvas.width, H = g.canvas.height, out = [], px = new Uint8Array(W * H * 4), lin = Array.from({length: 256}, (_, i) => Math.pow(i / 255, 2.2));
  for (let f = 0; f < sec * fps; f++) { LK.step(1 / fps, 1); g.readPixels(0, 0, W, H, g.RGBA, g.UNSIGNED_BYTE, px); const row = [];
    for (let ty = 0; ty < 5; ty++) for (let tx = 0; tx < 8; tx++) { let s = 0, n = 0; for (let y = Math.floor(ty * H / 5); y < (ty + 1) * H / 5; y += 6) for (let x = Math.floor(tx * W / 8); x < (tx + 1) * W / 8; x += 6) { const i = (y * W + x) * 4; s += lin[px[i]] * .2126 + lin[px[i + 1]] * .7152 + lin[px[i + 2]] * .0722; n++; } row.push(s / n); }
    out.push(row); }
  return out; }; 0"""


def flashes(film: list, fps: int) -> float:
    """The most flashes (up and down again by a tenth of white or more) that a quarter of the picture sees within a second."""
    worst, tiles = 0, len(film[0])
    turns = []  # per tile: the frames at which the light had turned by a tenth
    for k in range(tiles):
        lo = hi = film[0][k]
        way, at = 0, []
        for f, row in enumerate(film):
            v = row[k]
            if way >= 0:
                hi = max(hi, v)
                if v < hi - 0.1 and lo < 0.8:
                    if way > 0:
                        at.append(f)
                    way, lo = -1, v
            if way <= 0:
                lo = min(lo, v)
                if v > lo + 0.1 and lo < 0.8:
                    if way < 0:
                        at.append(f)
                    way, hi = 1, v
        turns.append(at)
    for f in range(len(film)):
        seen = sorted((sum(1 for t in at if f <= t < f + fps) for at in turns), reverse=True)
        worst = max(worst, seen[tiles // 4] / 2)
    return worst


def main() -> int:
    if OUT:
        os.makedirs(OUT, exist_ok=True)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(rc.Quiet, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/tools/preview/index.html?map=early&stores=some&chest=some&"
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=rc.GPU + ["--autoplay-policy=no-user-gesture-required"])

        def page(query, w=1280, h=720, settings=None):
            pg = browser.new_page(viewport={"width": w, "height": h})
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            pg.goto(base + query)
            pg.wait_for_timeout(500)
            pg.evaluate("Game._state.storySnooze = true")
            if settings:
                pg.evaluate("(s) => Object.assign(Game._state.settings, s)", settings)
                pg.evaluate("Reflection.options(Game._state.settings)")
            pg.evaluate("Math.random = (() => { let s = 7; return () => { s = (s * 16807) % 2147483647; return s / 2147483647; }; })(); 0")
            pg.evaluate(rc.STEP)
            pg.evaluate(LIGHT)
            pg.evaluate("window.__calls = []; (() => { const b = Bridge.call; Bridge.call = (c, a) => { __calls.push([c, a]); return b(c, a); }; })(); 0")
            return pg

        ev = lambda pg, x: pg.evaluate(x)  # noqa: E731
        go = lambda pg, sec: pg.evaluate("(n) => fast(.05, n)", max(2, round(sec / 0.05)))  # noqa: E731
        READY = "LK.side && LK.side.ready && LK.veil >= 1"

        def till(pg, cond, sec=40.0):
            for _ in range(int(sec / 0.3)):
                if pg.evaluate(cond):
                    return True
                go(pg, 0.3)
                pg.wait_for_timeout(30)
            return False

        def begin(pg):
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(300)
            pg.evaluate("Reflection.warm()")
            pg.wait_for_function("['hall', 'office', 'station'].every(k => !LK.P.some(p => p.kind === k) || (LK.kinds[k] && LK.kinds[k].ready))", timeout=90000)
            answer(pg)
            following(pg)

        def answer(pg, text=None):
            pg.evaluate("(t) => { document.querySelector('#answer').value = t || Game._state.card.readings[0]; }", text)
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(60)

        def following(pg):
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(200)
            return till(pg, READY)

        def shot(pg, name):
            if OUT:
                pg.screenshot(path=os.path.join(OUT, name + ".jpg"), type="jpeg", quality=85, timeout=120000)

        dread = "Game._state.dread.value"

        # ---- what an answer does
        pg = page("state=siege&lamp=1&lights=1&endless=1&sound=1")
        begin(pg)
        check("the Siege is heard as empty halls, with more laid over them", ev(pg, "Halls.on && document.body.classList.contains('on-halls')"))
        pg.evaluate("window.lamp = (k) => LK.lamp(LK.hall.at + k)[0]; 0")
        pg.evaluate("window.__l = [1, 3].map(lamp); 0")
        answer(pg)
        pg.evaluate("fast(.02, 8)")
        early = ev(pg, "[1, 3].map((k, i) => lamp(k) - __l[i])")
        go(pg, 0.35)
        late = ev(pg, "[1, 3].map((k, i) => lamp(k) - __l[i])")
        check("a right answer sends light down the hall, lamp after lamp", early[0] > 0.02 and early[1] < 0.01 and (late[1] > 0.02 or ev(pg, "LK.hall.wave.reach") < 3), (early, late))
        following(pg)
        for _ in range(7):
            answer(pg)
            following(pg)
        answer(pg)
        check("the tenth in a row lights all of it", ev(pg, "LK.hall.wave.reach") == 99 and ev(pg, "Game._state.momentum") == 10, ev(pg, "[LK.hall.wave.reach, Game._state.momentum]"))
        following(pg)
        check("and the hall stays a little warmer", ev(pg, "LK.hall.warmTo") > 0.8)
        pg.evaluate("Game._state.camp.stores.pack.satchel.shield = 0")
        pg.keyboard.press("Shift+Enter")
        pg.wait_for_timeout(60)
        honest = ev(pg, dread)
        check("not knowing leaves a little dread", 0 < honest < 0.09, honest)
        check("its lamp fails before the eyes", ev(pg, "!!LK.hall.fail"))
        go(pg, 3)
        check("and then burns as it truly does", ev(pg, "Math.abs(lamp(0) - LK.side.w.L * 1.0) < .25 && !LK.hall.busy"), ev(pg, "[lamp(0), LK.side.w.L, LK.hall.busy]"))
        following(pg)
        answer(pg, "ぬぬぬぬ")
        guess = ev(pg, dread) - honest
        check("a wrong guess leaves more than an honest “Don't know”", guess > honest * 1.15, (honest, guess))
        following(pg)
        answer(pg)
        eased = ev(pg, dread)
        check("a right answer takes a third of it away or more", eased < (honest + guess) * 0.7)
        pg.keyboard.press("1")
        pg.wait_for_timeout(200)
        check("not knowing the meaning adds nothing", ev(pg, dread) == eased)
        till(pg, READY)
        answer(pg, "ぬぬぬぬ")
        more = ev(pg, dread)
        pg.keyboard.press("v")
        pg.wait_for_timeout(80)
        check("“My reading is also valid” takes the miss back, dread and all", more > eased and ev(pg, dread) == eased, (eased, more, ev(pg, dread)))
        following(pg)
        answer(pg, "ぬぬぬぬ")
        following(pg)
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(200)
        check("so does an undo", abs(ev(pg, dread) - eased) < 1e-9, (ev(pg, dread), eased))

        # ---- the seldom things: seen, over with their card, and never in the card's way
        till(pg, READY)
        ids = ev(pg, "Object.keys(LK.MOVES)")
        check("the picture knows every one that can be chosen", ev(pg, "Object.keys(Dread.MOMENTS).sort().join() === Object.keys(LK.MOVES).sort().join()"))
        inked = "() => { const g = LK.gl, u = g.uniform1f, seen = []; g.uniform1f = function (l, v) { if (v === .93 || v === .42) seen.push(v); return u.call(g, l, v); }; LK.step(.05, 1); delete g.uniform1f; return seen.filter(v => v === .93).length + Math.max(0, seen.filter(v => v === .42).length - 2); }"
        hidden, over, untouched, told = [], [], [], []
        card = "() => { const e = document.querySelector('.encounter'), r = e.getBoundingClientRect(); return e.innerHTML + [r.left, r.top, r.width, getComputedStyle(e).opacity, document.activeElement.id].join(); }"
        for k in ids:
            pg.evaluate("Reflection.beside(Game._state.card.nid, { secret: true, again: true })")
            till(pg, READY)
            was = pg.evaluate(card)
            pg.evaluate("(k) => { window.__seen = null; Reflection.moment(k, { wait: 0, name: 'ルーク', seen: (x) => { __seen = x; } }); }", k)
            go(pg, 3.5)
            if ev(pg, "__seen") != k:
                told.append(k)
            if pg.evaluate(inked) != 0:
                hidden.append(k)
            if pg.evaluate(card) != was:
                untouched.append(k)
            pg.evaluate("Reflection.beside(Game._state.card.nid, { secret: false, again: true })")
            till(pg, READY)
            go(pg, 0.1)
            if not ev(pg, "(() => { const X = LK.hall; return !X.m && !X.behind && !X.melt && !X.fail && !(X.fig && !X.arc) && X.exp === 1 && LK.place.ink.has[LK.side.w.at % 36] === LK.place.p.words[LK.side.w.at]; })()"):
                over.append(k)
        check("each of them can be seen, and says so once", told == [], told)
        check("none writes anything while a card asks for its word", hidden == [], hidden)
        check("none changes the card", untouched == [], untouched)
        check("each is over the moment the next card is there", over == [], over)
        pg.evaluate("Reflection.beside(Game._state.card.nid, { again: true })")
        till(pg, READY)
        pg.evaluate("(k) => { const d = Game._state.dread; d.began('ink', 1); }", None)
        check("what was met is remembered in the save", ev(pg, "__calls.some(c => c[0] === 'halls.seen' && c[1].id === 'ink') && Game._state.camp.halls.seen.ink === Game._state.camp.halls.day"))
        pg.evaluate("Reflection.moment('shade', { wait: 0 })")
        go(pg, 4)
        pg.evaluate("Reflection.show(true, false, { reach: 3 })")
        check("a right answer sends it away", ev(pg, "!LK.hall.m && !LK.hall.behind"))
        # the sounds that wait
        pg.evaluate("window.__b = 0; Sfx.duck(3); Halls.deep(5, { begins: () => { __b = 1; } })")
        pg.wait_for_timeout(500)
        waits = ev(pg, "__b")
        pg.evaluate("Sfx.unduck()")
        pg.wait_for_timeout(400)
        check("nothing seldom is heard until the word has been said", waits == 0 and ev(pg, "__b") == 1)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        pg.click("[data-action=fall-back]")
        pg.wait_for_timeout(300)
        check("the halls end with the session", ev(pg, "!Halls.on && !Game._state.dread && !document.body.classList.contains('on-halls') && !LK.hall.m"))
        pg.close()

        # ---- nothing flashes
        pg = page("state=siege&lamp=1&lights=1&endless=1", 480, 270)
        begin(pg)
        bad, calm_ = {}, "Reflection.beside(Game._state.card.nid, { again: true })"
        cases = {"right": "Reflection.show(true, false, { reach: 6 })", "tenth": "Reflection.show(true, false, { reach: 99, run: true })"}
        cases.update({"fails: " + f: "Reflection.show(false, true, { how: '%s' })" % f for f in ev(pg, "Dread.FAILS.map(f => f[0])")})
        cases.update({"seldom: " + k: "Reflection.show(false, true, { how: 'snap' }); Reflection.moment('%s', { wait: 0 })" % k for k in ids})
        for lamp, state in (("dark", "['l', 0, 0, 0]"), ("lit", "['h', 24, 0, 0.154]")):
            pg.evaluate("(s) => LK.place.p.words.forEach((i, n) => { if (n % 3) return; const w = LK.W[i]; w.st = s[0]; w.S = s[1]; w.ago = s[2]; w.dec = s[3] || .154; w.L = s[0] === 'h' ? 1 : 0; })", pg.evaluate(state))
            for name, js in cases.items():
                if lamp == "lit" and name.startswith("seldom"):
                    continue
                pg.evaluate(f"Reflection.mood({{ dread: .5, warm: .2, arc: 0, now: true }}); {calm_}")
                till(pg, READY)
                go(pg, 4)
                pg.evaluate(js)
                fps = 15 if name.startswith("seldom") else 30
                n = flashes(pg.evaluate(f"film({3.6 if fps == 15 else 2.2}, {fps})"), fps)
                if n > 2:
                    bad[f"{name}, {lamp}"] = n
        check("nothing flashes", bad == {}, bad)
        pg.close()

        # ---- the settings
        for horror, most, cards in (("reduced", 0.35, 14), ("off", 0, 8)):
            pg = page("state=siege&lamp=1&endless=1", settings={"horror_effects": horror})
            begin(pg)
            met = False
            for _ in range(cards):
                answer(pg, "ぬぬぬぬ")
                met = met or ev(pg, "!!LK.hall.m")
                following(pg)
            check(f"horror “{horror}”: nothing seldom, and the dread stays at {most} or less", not met and ev(pg, dread) <= most and ev(pg, "LK.hall.d") <= most + 0.001, (met, ev(pg, dread)))
            pg.close()
        pg = page("state=siege&lamp=1&endless=1", settings={"reduce_motion": True})
        begin(pg)
        pg.evaluate("Reflection.mood({ dread: .8, warm: 0, arc: 0, now: true })")
        go(pg, 6)
        check("“Reduce motion”: the hall doesn't lean or stretch", ev(pg, "Math.abs(LK.hall.roll) < 1e-6 && LK.hall.wide === 1 && LK.hall.away === 0"))
        pg.close()
        pg = page("state=siege&lamp=0&endless=1")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(300)
        answer(pg)
        warm = ev(pg, "document.querySelector('#plate').className")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(200)
        answer(pg, "ぬぬぬぬ")
        check("without the door the card's own edge answers", "warm" in warm and "dim" in ev(pg, "document.querySelector('#plate').className") and ev(pg, "LK.mode") == "off" and ev(pg, "!Game._state.hall"))
        for _ in range(12):
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(120)
            answer(pg, "ぬぬぬぬ")
        check("and nothing seldom is spent on a hall that isn't there", ev(pg, "!LK.hall.m && Game._state.dread._spent() === 0"))
        pg.close()
        # ---- the medic's shelf stays as it was
        pg = page("state=siege&first=studies&lamp=1")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(300)
        check("the medic's shelf knows nothing of it", ev(pg, "Game._state.mode") == "studies" and ev(pg, "!Game._state.dread && !Halls.on && !document.body.classList.contains('on-halls')"))
        pg.close()
        browser.close()
    check("no errors on the page", not errors, errors[:4])
    print(f"{sum(rc.results)} of {len(rc.results)} passed")
    return 0 if all(rc.results) else 1


if __name__ == "__main__":
    sys.exit(main())
