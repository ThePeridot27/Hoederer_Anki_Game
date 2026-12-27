"""What the halls do behind the cards of the Siege and the watch (D108, D109), in a real browser with a stepped clock.

    python tests/ui/halls_checks.py [folder for pictures]

It checks that every answer is met with light, that nothing but its own lamp hangs on a miss, that whatever is there ends when
one looks or with its card, never writes the word a card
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
            pg.evaluate("clearInterval(Game._state.hallClock)")  # the clock is stepped here (Game._tick)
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
        check("a right answer sends light down the hall, lamp after lamp", early[0] > 0.02 and early[1] < early[0] / 5 and (late[1] > 0.02 or ev(pg, "LK.hall.wave.reach") < 3), (early, late))
        following(pg)
        for _ in range(7):
            answer(pg)
            following(pg)
        answer(pg)
        check("the tenth in a row lights all of it", ev(pg, "LK.hall.wave.reach") == 99 and ev(pg, "Game._state.momentum") == 10, ev(pg, "[LK.hall.wave.reach, Game._state.momentum]"))
        following(pg)
        check("and the hall stays a little warmer", ev(pg, "LK.hall.warmTo") > 0.8)
        pg.evaluate("Game._state.camp.stores.pack.satchel.shield = 0")
        pg.evaluate("(() => { const d = Game._state.dread; for (let i = 0; i < 1500; i++) d.tick(performance.now() / 1000 + i, { idle: 1, asks: true, dark: 1, busy: true }); })()")
        calm = ev(pg, dread)
        check("and it presses more the longer one is there", calm > 0.2, calm)
        pg.keyboard.press("Shift+Enter")
        pg.wait_for_timeout(60)
        check("a miss puts out its own lamp and brings nothing else", ev(pg, dread) == calm and ev(pg, "!LK.hall.m && !LK.hall.tr"), (calm, ev(pg, dread)))
        check("its lamp fails before the eyes", ev(pg, "!!LK.hall.fail"))
        go(pg, 3)
        check("and then burns as it truly does", ev(pg, "Math.abs(lamp(0) - LK.side.w.L * 1.0) < .25 && !LK.hall.busy"), ev(pg, "[lamp(0), LK.side.w.L, LK.hall.busy]"))
        following(pg)
        answer(pg)
        eased = ev(pg, dread)
        check("a right answer takes a third of it away or more", eased < calm * 0.7, (calm, eased))
        pg.keyboard.press("1")
        pg.wait_for_timeout(200)
        check("not knowing the meaning adds nothing", ev(pg, dread) == eased)
        till(pg, READY)
        weighs = "Game._state.dread._base(performance.now() / 1000 + 1500)"
        near = lambda x, y: abs(x - y) < 1e-3  # noqa: E731  (the clock runs a little on)
        was = ev(pg, weighs)
        answer(pg, "ぬぬぬぬ")
        more = ev(pg, weighs)
        pg.keyboard.press("v")
        pg.wait_for_timeout(80)
        # the answer taken back is a right one now, and weighs like one
        check("“My reading is also valid” takes the miss back, weight and all", more > was and ev(pg, weighs) <= was + 1e-3, (was, more, ev(pg, weighs)))
        following(pg)
        was = ev(pg, weighs)
        answer(pg, "ぬぬぬぬ")
        following(pg)
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(200)
        check("so does an undo", near(ev(pg, weighs), was), (was, ev(pg, weighs)))

        # ---- the seldom things: seen, over with their card, and never in the card's way
        till(pg, READY)
        ids = ev(pg, "Object.keys(LK.MOVES)")
        check("the picture knows every one that can be chosen", ev(pg, "Object.keys(Dread.MOMENTS).sort().join() === Object.keys(LK.MOVES).sort().join()"))
        inked = "() => { const g = LK.gl, u = g.uniform1f, seen = []; g.uniform1f = function (l, v) { if (v === .93 || v === .42) seen.push(v); return u.call(g, l, v); }; LK.step(.05, 1); delete g.uniform1f; return seen.filter(v => v === .93).length + Math.max(0, seen.filter(v => v === .42).length - 2); }"
        hidden, over, untouched, told = [], [], [], []
        card = "() => { const e = document.querySelector('.encounter'), r = e.getBoundingClientRect(); return e.innerHTML + [r.left, r.top, r.width, getComputedStyle(e).opacity, document.activeElement.id].join(); }"
        pg.wait_for_timeout(900)  # the card itself has come to rest
        for k in ids:
            pg.evaluate("Reflection.beside(Game._state.card.nid, { secret: true, again: true })")
            till(pg, READY)
            was = pg.evaluate(card)
            pg.evaluate("(k) => { window.__seen = null; Reflection.moment(k, { wait: 0, name: 'ルーク', voice: '', seen: (x) => { __seen = x; } }); }", k)
            go(pg, 3.5)
            if ev(pg, "__seen") != k:
                told.append(k)
            if pg.evaluate(inked) != 0:
                hidden.append(k)
            if pg.evaluate(card) != was:
                untouched.append((k, [(a, b) for a, b in zip(was.split('<'), pg.evaluate(card).split('<')) if a != b][:3]))
            pg.evaluate("Reflection.beside(Game._state.card.nid, { secret: false, again: true })")
            till(pg, READY)
            go(pg, 0.1)
            if not ev(pg, "(() => { const X = LK.hall; return !X.m && !X.behind && !X.melt && !X.fail && !(X.fig && !X.arc) && X.exp === 1 && LK.place.ink.has[LK.side.w.at % 36] === LK.place.p.words[LK.side.w.at]; })()"):
                over.append(k)
        check("each of them can be seen, and says so once", told == [], told)
        check("none writes anything while a card asks for its word", hidden == [], hidden)
        check("none changes the card", untouched == [], untouched)
        check("each is over the moment the next card is there", over == [], over)
        # ---- the small things: the same, and the shy ones are gone when one looks
        small = ev(pg, "Object.keys(LK.TRACES)")
        check("somebody shows or sounds every small thing that can be chosen", ev(pg, "Object.keys(Dread.TRACES).sort().join() === Object.keys(LK.TRACES).concat(Object.keys(Halls.HEARD)).sort().join()"))
        begun, hidden, untouched, stays, over = [], [], [], [], []
        for k in small:
            pg.evaluate("LK.hall.tr = null; Reflection.beside(Game._state.card.nid, { secret: true, again: true })")
            till(pg, READY)
            was = pg.evaluate(card)
            if not pg.evaluate("(k) => { window.__seen = null; return Reflection.trace(k, { far: 5, side: 1, n: .3, depth: .6, seen: (x) => { __seen = x; } }); }", k):
                begun.append(k)
            go(pg, 2)
            if ev(pg, "__seen") != k:
                begun.append(k + " unseen")
            if pg.evaluate(inked) != 0:
                hidden.append(k)
            if pg.evaluate(card) != was:
                untouched.append(k)
            shy = ev(pg, f"!!LK.TRACES.{k}.shy && {'false' if k == 'stay' else 'true'}")
            pg.keyboard.press("k")
            go(pg, 0.5)
            if shy and ev(pg, "!!LK.hall.tr"):
                stays.append(k)
            pg.evaluate("document.querySelector('#answer').value = ''; Reflection.beside(Game._state.card.nid, { secret: false, again: true })")
            till(pg, READY)
            if ev(pg, "!!LK.hall.tr && !LK.TRACES[LK.hall.tr.id].goes || LK.hall.frost > 0 || LK.place.ink.has[(LK.side.w.at + 2) % 36] === ' '"):
                over.append(k)
        check("each small thing begins, and is counted once it could be noticed", begun == [], begun)
        check("none of them writes anything while a card asks for its word", hidden == [], hidden)
        check("none of them changes the card", untouched == [], untouched)
        check("what is shy is gone half a second after a key", stays == [], stays)
        check("and all but a walk through the halls ends with its card", over == [], over)
        pg.evaluate("LK.hall.tr = null; Game._state.card.word_audio = []; Reflection.trace('come', { far: 5, side: 1, n: .3, depth: .6 })")
        go(pg, 8)
        far = ev(pg, "LK.hall.tr.now")
        answer(pg)
        go(pg, 0.3)
        check("a right answer sends back whoever is on his way", ev(pg, "LK.hall.tr.at") > far, (far, ev(pg, "LK.hall.tr.at")))
        following(pg)
        check("the lamps go on coming when the next card is there", ev(pg, "LK.hall.tr && LK.hall.tr.id === 'come'"))
        go(pg, 40)
        check("and in the end they go out again", ev(pg, "!LK.hall.tr"))
        # the clock: something comes also when nobody answers anything, and nothing while something else is open
        pg.evaluate("window.__beg = []; ['trace', 'moment'].forEach(n => { const f = Reflection[n]; Reflection[n] = (k, o) => { __beg.push(k); return f(k, o); }; const g = Halls.trace; Halls.trace = (k, o) => { if (n === 'trace') __beg.push(k); return g(k, o); }; }); Game._state.dread._soon(); Game._state.touched = performance.now() / 1000 - 5; Game._state.overlay = 'x'; Game._tick(); window.__none = __beg.length; Game._state.overlay = null; for (let i = 0; i < 40 && !__beg.length; i++) { Game._state.dread._soon(); Game._tick(); }")
        check("it comes by its own clock, while a card is only being thought about", ev(pg, "__beg.length > 0 && Game._state.phase === 'prompt'"), ev(pg, "__beg"))
        check("and never behind an open window", ev(pg, "__none") == 0)
        check("no key is ever kept from the card", pg.evaluate("(() => { const e = new KeyboardEvent('keydown', { key: 'a', bubbles: true, cancelable: true }); document.querySelector('#answer').dispatchEvent(e); return !e.defaultPrevented; })()"))
        pg.evaluate("LK.hall.tr = null; Reflection.beside(Game._state.card.nid, { again: true })")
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

        # ---- how right and wrong sound: a theme for the session (answers.js, D115)
        pg = page("state=siege&endless=1&sound=1")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(400)
        for _ in range(80):
            if ev(pg, "Answers._state().ready >= (Answers.theme === 'tape' ? 26 : Answers._state().of)"):
                break
            pg.wait_for_timeout(100)
        first = ev(pg, "Answers.theme")
        check("a session has a theme, and its sounds are unpacked", first and ev(pg, "Answers._state().ready >= 23"), ev(pg, "Answers._state()"))
        answer(pg)
        at = ev(pg, "[Answers._state().now, Answers.wait(), Sfx.lastHit()[0]]")
        check("a right answer is said by the theme, and the word waits for it", at[0].startswith("right_1") and at[1] == .6 and at[2] == "answers", at)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(250)
        check("on the next card it lets go", ev(pg, "Answers._state().now") is None)
        answer(pg, "ちがいます")
        check("so is a wrong one", str(ev(pg, "Answers._state().now")).startswith("wrong_"), ev(pg, "Answers._state()"))
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(250)
        pg.evaluate("Game._state.momentum = 9")
        answer(pg)
        check("and the tenth in a row", str(ev(pg, "Answers._state().now")).startswith("tenth_") and ev(pg, "Answers.wait()") == 1.2, ev(pg, "Answers._state()"))
        check("three crates take turns", ev(pg, "(() => { const k = []; for (let i = 0; i < 40; i++) { Sfx.charge(); k.push(Sfx._crate()); } return k.every((x, i) => !i || x !== k[i - 1]) && new Set(k).size === 3; })()"))
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        pg.click("[data-action=fall-back]")
        pg.wait_for_timeout(300)
        check("the theme ends with the session, and is remembered", ev(pg, "!Answers.theme && Game._state.settings.answers_last.slice(-1)[0]") == first, ev(pg, "Game._state.settings.answers_last"))
        pg.close()

        # ---- beyond the cards: Reflection, the lights after a session, the camp
        pg = page("state=siege&lamp=1&lights=1&endless=1&deep=.9")
        pg.evaluate("window.__steps = []; Hush.tread = (v, back) => { __steps.push(!!back); }; Game._state.settings.horror_effects = 'full'; Reflection.options(Game._state.settings); Reflection.deep(.9)")
        begin(pg)
        for _ in range(3):
            answer(pg)
            following(pg)
        told = ev(pg, "LK.W.map(w => w.L).join()")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        pg.evaluate("Math.random = () => .05")
        pg.click("[data-action=fall-back]")
        pg.wait_for_timeout(300)
        till(pg, "LK.end && LK.end.all > 0", 20)
        extra = ev(pg, "(() => { const w = LK.end.other; return w ? [w.st, LK.end.list.indexOf(w)] : null; })()")
        go(pg, 1.8)
        shown = ev(pg, "LK.end.other && LK.end.other.shown")
        words = ev(pg, "document.querySelector('.mn-cap').textContent")
        go(pg, 1.4)
        check("one more than was lit may come on after a session; the words under it stay true", extra and extra[0] in "nl" and extra[1] == -1 and (shown or 0) > 0.05 and "4 lamps are lit" in words, (extra, shown, words))
        till(pg, "LK.mode === 'off'", 10)
        check("and then every light is as Anki has it", ev(pg, "LK.W.every(w => w.shown == null)") and len(told) > 0)
        pg.evaluate("Reflection.open(); 0")
        pg.wait_for_timeout(600)
        pg.evaluate("LK.sink(LK.P.findIndex(p => p.words.length > 12))")
        till(pg, "LK.mode === 'place'")
        pg.evaluate("LK.place.p.words.forEach(i => { LK.W[i].st = 'l'; LK.W[i].L = 0; }); 0")
        for _ in range(4):
            pg.evaluate("Reflection.key({ key: 'ArrowRight', repeat: false, target: {}, preventDefault: () => {} })")
            pg.wait_for_timeout(130)
        go(pg, 6)
        steps = ev(pg, "__steps")
        check("one walks with one's own steps, and in the dark there may be one more", len(steps) >= 9 and steps.count(True) == 1 and steps[-1] is True, steps)
        look = "(() => { const w = LK.W[LK.place.p.words[6]]; for (let j = 1; j < 9000 && !LK.taken(w); j++) w.id = j; return LK.taken(w); })()"
        check("whoever lives behind a lost word is gone once it is known", ev(pg, look) and ev(pg, "(() => { const w = LK.W[LK.place.p.words[6]]; w.st = 'h'; return !LK.taken(w); })()"))
        pg.close()

        # ---- nothing flashes
        pg = page("state=siege&lamp=1&lights=1&endless=1", 480, 270)
        begin(pg)
        bad, calm_ = {}, "Reflection.beside(Game._state.card.nid, { again: true })"
        cases = {"right": "Reflection.show(true, false, { reach: 6 })", "tenth": "Reflection.show(true, false, { reach: 99, run: true })"}
        cases.update({"fails: " + f: "Reflection.show(false, true, { how: '%s' })" % f for f in ev(pg, "Dread.FAILS.map(f => f[0])")})
        cases.update({"seldom: " + k: "Reflection.show(false, true, { how: 'snap' }); Reflection.moment('%s', { wait: 0 })" % k for k in ids})
        cases.update({"small: " + k: "Reflection.trace('%s', { far: 5, side: 1, n: .3, depth: .6 })" % k for k in small})
        for lamp, state in (("dark", "['l', 0, 0, 0]"), ("lit", "['h', 24, 0, 0.154]")):
            pg.evaluate("(s) => LK.place.p.words.forEach((i, n) => { if (n % 3) return; const w = LK.W[i]; w.st = s[0]; w.S = s[1]; w.ago = s[2]; w.dec = s[3] || .154; w.L = s[0] === 'h' ? 1 : 0; })", pg.evaluate(state))
            for name, js in cases.items():
                if lamp == "lit" and name.startswith("seldom") or name[7:] in ("prints", "coat", "blank"):
                    continue
                pg.evaluate(f"LK.hall.tr = null; Reflection.mood({{ dread: .5, warm: .2, arc: 0, now: true }}); {calm_}")
                till(pg, READY)
                go(pg, 4)
                pg.evaluate(js)
                fps = 15 if name.startswith(("seldom", "small")) else 30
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
