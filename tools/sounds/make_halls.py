"""The sounds of the Siege and the watch (D108): the empty halls behind the words, instead of a battle.

Player: some of what is heard down there is described in here. Don't read it if you want to meet it yourself.

    python tools/sounds/make_halls.py OUT_FOLDER [kind,kind]

Everything is made here, from nothing, with one room and one key (B flat, the five notes Reflection's lights already use:
B flat, C, D, F, G), so any two of these can sound at once. What answers a card says what it has to say in its first
0.3 seconds, because the word's own recording begins 0.32 seconds after the answer; what rings on after that is
soft, and sfx.js holds it down while the word is spoken. tests/test_sounds.py measures it.

  hit 1-10     a lamp catches: two ticks, the hum, and a note that settles onto the next one. Played in order as a streak
               grows, the ten make a tune
  heavy        every fifth: more lamps, a whole chord
  rally        every tenth: the breakers of the whole hall, one behind the other
  miss, fall   a lamp goes; and a word lost in the Siege, where something below gives a little too
  guard        the shield: the light falters and holds
  charge       a bundle: a door opens on a lit room, and closes again
  charge_big   the Siege broken: every door
  complete     the end of a session: out into the open air
  ambience_halls, halls_music, halls_weight   loops: the air, music from a room one never finds, and what presses
  far, deep    things that are heard, now and then, and seldom
  tread, latch, home, mutter, tune, sough, tap, spark   small things, each of one sound, in one channel: halls.js puts them
               where they come from, beside, above or behind (D109)
"""
import os
import subprocess
import sys

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt

SR = 44100
PRE = 0.026  # a moment of silence first: a sound card waking up swallows an edge
OUT = sys.argv[1]
ONLY = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None
rng = np.random.default_rng(108)
B, C, D, Eb, F, G, A = 116.541, 130.813, 146.832, 155.563, 174.614, 195.998, 220.0  # B flat 2 and up


# ---------------------------------------------------------------- basics: mono in, stereo out of the room
def zeros(sec):
    return np.zeros(int(sec * SR))


def T(n):
    return np.arange(n) / SR


def put(x, y, at, gain=1.0):
    i = int(at * SR)
    n = min(len(y), len(x) - i)
    if n > 0:
        x[i:i + n] += gain * y[:n]
    return x


def filt(x, kind, hz, order=2, axis=0):
    return sosfilt(butter(order, np.array(hz) / (SR / 2), kind, output="sos"), x, axis=axis)


def noise(sec):
    return rng.standard_normal(int(sec * SR))


def slow(sec, hz, lo=0.0, hi=1.0):
    """A curve that wanders between lo and hi, about hz times a second."""
    p = rng.random(int(sec * hz) + 4)
    u = np.arange(int(sec * SR)) / SR * hz
    i = u.astype(int)
    f = u - i
    f = f * f * (3 - 2 * f)
    p = p[i] * (1 - f) + p[i + 1] * f
    return lo + (hi - lo) * p


def fade(x, a=0.002, r=0.02):
    n, m = min(len(x), int(a * SR)), min(len(x), int(r * SR))
    x = x.copy()
    if n:
        x[:n] *= np.linspace(0, 1, n)
    if m:
        x[-m:] *= np.linspace(1, 0, m) ** 2
    return x


def hall(rt=2.4, bright=1.0, seed=3):
    """A long tiled corridor: a few hard early returns, then a tail that loses its top first."""
    r = np.random.default_rng(seed)
    n = int(rt * 1.25 * SR)
    ir = np.zeros((n, 2))
    for lo, hi, k, g in ((40, 260, 1.1, 0.75), (260, 1000, 1.0, 1.0), (1000, 3000, 0.62, 0.75 * bright), (3000, 9000, 0.34, 0.45 * bright)):
        x = r.standard_normal((n, 2)) * np.exp(-6.9 * T(n) / (rt * k))[:, None]
        ir += g * filt(x, "band", [lo, hi], 2)
    grow = 1 - np.exp(-T(n) / 0.030)
    ir *= grow[:, None]
    ir /= np.sqrt((ir ** 2).sum())
    for t, g, c in ((0.011, .20, 0), (0.017, .18, 1), (0.029, .14, 0), (0.037, .12, 1), (0.058, .08, 0)):
        ir[int(t * SR), c] += g
    return ir


ROOMS = {"near": hall(1.7, 1.0, 3), "long": hall(3.0, .8, 4), "far": hall(3.6, .35, 5)}


def room(x, wet=0.3, where="near", pan=0.0, tail=None):
    """mono (or stereo) -> stereo with the hall around it."""
    if x.ndim == 1:
        a = (pan + 1) * np.pi / 4
        x = np.stack([x * np.cos(a), x * np.sin(a)], axis=1) * 1.2
    ir = ROOMS[where]
    m = x.mean(axis=1)
    w = np.stack([fftconvolve(m, ir[:, c]) for c in range(2)], axis=1)
    y = np.zeros_like(w)
    y[:len(x)] = x
    y += wet * 2.2 * w
    if tail:
        n = min(len(y), len(x) + int(tail * SR))
        y = y[:n] * np.minimum(1, np.linspace(1, 0, n) * n / (0.3 * SR) if n > 0.3 * SR else 1)[:, None]
    return y


def done(kind, i, x, peak=0.7, quiet=0.0):
    """Silence before, a soft end, a set loudness, and out it goes."""
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    x = filt(x, "high", 28)
    x = x / (np.abs(x).max() + 1e-9) * peak
    end = np.nonzero(np.abs(x).max(axis=1) > 10 ** (-66 / 20))[0]
    x = x[:min(len(x), (end[-1] if len(end) else len(x)) + int(.05 * SR))]
    x[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR))[:, None]
    write(f"{kind}_{i:02d}", np.concatenate([np.zeros((int(PRE * SR), 2)), x]))


def write(name, x, q=4):
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[1]), "-i", "-", "-c:a", "libvorbis", "-q:a", str(q), os.path.join(OUT, name + ".ogg")],
                       input=np.clip(x, -1, 1).astype(np.float32).tobytes())
    assert p.returncode == 0
    print(f"{name:20s} {len(x) / SR:5.2f} s  peak {np.abs(x).max():.2f}", flush=True)


def want(kind):
    return ONLY is None or kind in ONLY


# ---------------------------------------------------------------- what things are made of
def modes(freqs, decays, amps, sec=None):
    n = int((sec or max(decays) * 6) * SR)
    t = T(n)
    return sum(a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / d) for f, d, a in zip(freqs, decays, amps))


def tick(f=1500, v=1.0, hard=1.0):
    """The starter of a tube: a bit of metal letting go."""
    r = np.array([1, 1.47, 2.09, 2.56, 3.42]) * f * rng.uniform(.97, 1.03, 5)
    x = modes(r, np.array([.020, .013, .009, .007, .005]), [1, .6, .5, .3, .2 * hard], .12)
    c = noise(.0012) * hard
    x[:len(c)] += c * .8
    return v * fade(x, .0004, .03)


def hum(sec, f0=100.0, curve=None, buzz=.5):
    """Mains in a ballast. curve: how the pitch runs (1 = as it is)."""
    n = int(sec * SR)
    ph = 2 * np.pi * np.cumsum(np.full(n, f0) * (1 if curve is None else curve[:n])) / SR
    x = np.sin(ph) + .55 * np.sin(2 * ph + .4) + .30 * np.sin(3 * ph + 1.1) + buzz * (.22 * np.sin(4 * ph) + .16 * np.sin(5 * ph + .7) + .12 * np.sin(7 * ph) + .09 * np.sin(9 * ph) + .06 * np.sin(12 * ph))
    return x


def key(f, sec=1.6, v=1.0, soft=1.0, a=.010):
    """A felt-covered key somewhere: round, a little out with itself."""
    v *= min(1.0, (400 / f) ** .8)  # the high ones would sit where a voice sits
    n = int(sec * SR)
    t = T(n)
    x = np.zeros(n)
    for k, g, d in ((1, 1, 1), (2, .34 / soft, .62), (3, .13 / soft, .42), (4.01, .06 / soft, .28), (5.03, .03 / soft, .2)):
        if f * k < 9000:
            x += g * (np.sin(2 * np.pi * f * k * t) + .5 * np.sin(2 * np.pi * f * k * 1.0016 * t + 1)) * np.exp(-t / (.42 * sec * d))
    th = filt(noise(.02), "low", 900) * np.exp(-T(int(.02 * SR)) / .005)
    x[:len(th)] += .12 * th
    x[:int(a * SR)] *= np.sin(np.linspace(0, np.pi / 2, int(a * SR))) ** 2
    return v * fade(x, .0005, .15 * sec)


def swell(f, sec, v=1.0, up=.35):
    """The same note held by nobody: comes and goes."""
    n = int(sec * SR)
    t = T(n)
    x = sum(g * np.sin(2 * np.pi * f * k * t * (1 + d) + p) for k, g, d, p in ((1, 1, 0, 0), (1, .7, .0021, 2), (2, .22, .0008, 1), (3, .07, 0, 0)))
    e = np.sin(np.clip(t / (up * sec), 0, 1) * np.pi / 2) ** 2 * np.cos(np.clip((t - up * sec) / ((1 - up) * sec), 0, 1) * np.pi / 2) ** 1.6
    return v * x * e


def clunk(v=1.0, low=1.0):
    """A breaker thrown: a thump, a knock, a bit of iron."""
    n = int(.4 * SR)
    t = T(n)
    f = 62 + 46 * np.exp(-t / .018)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .075) * low
    x += .55 * modes([212, 341, 523, 787, 1210], [.045, .034, .026, .016, .010], [1, .8, .55, .3, .2], .4)[:n]
    c = noise(.002)
    x[:len(c)] += .5 * c
    return v * fade(x, .0006, .05)


def air(sec, lo, hi, v=1.0):
    return v * filt(noise(sec), "band", [lo, hi], 2)


# ---------------------------------------------------------------- a lamp catches
# the note it settles onto, the one it comes from, what lies under it
TUNE = [(2 * F, 2 * G, B), (2 * D, 2 * F, G), (2 * G, 4 * B, D), (2 * F, 2 * G, B), (4 * B, 4 * C, G), (2 * G, 4 * B, C), (4 * C, 4 * D, F), (4 * B, 4 * C, G), (4 * D, 4 * F, B), (4 * B, 4 * C, B)]


def catches(x, at, v=1.0):
    put(x, tick(1500 * rng.uniform(.9, 1.12), .30 * v), at)
    put(x, tick(2250 * rng.uniform(.9, 1.1), .17 * v), at + rng.uniform(.045, .06))
    n = int(.9 * SR)
    t = T(n)
    e = (1 - np.exp(-t / .012)) * np.exp(-t / .16)
    put(x, filt(hum(.9), "low", 1500) * e, at + .085, .17 * v)


if want("hit"):
    for i, (to, frm, low) in enumerate(TUNE):
        x = zeros(2.2)
        catches(x, 0)
        put(x, key(frm, .35, .16, 1.3), .085)
        put(x, key(to, 1.7, .38, 1.2), .155)
        put(x, key(to / 2, 1.9, .20, 1.4), .160)
        put(x, key(low, 2.0, .30, 1.2, .02), .100)
        done("hit", i + 1, room(x, .20, "near", 0, 1.0), .50 + .012 * i)

if want("heavy"):
    for i, ch in enumerate(([B, 2 * D, 2 * F, 4 * B], [G, 2 * D, 2 * G, 4 * B], [C, 2 * C, 2 * G, 4 * C], [B, 2 * F, 4 * B, 4 * D])):
        x = zeros(3.4)
        catches(x, 0, 1.0)
        put(x, tick(1800, .14), .13)
        put(x, tick(2500, .10), .19)
        for k, f in enumerate(ch):
            put(x, key(f, 2.8 - .2 * k, .34 - .03 * k, 1.1), .09 + .045 * k)
        for f in (ch[0], ch[1], ch[2]):
            put(x, swell(f, 3.0, .055), .15)
        done("heavy", i + 1, room(x, .30, "near", 0, 1.6), .60)

if want("rally"):
    for i in range(3):
        y = np.zeros((int(7 * SR), 2))
        # the breakers go away from you, each farther and duller than the last
        gaps = np.cumsum([0, .24, .23, .21, .20, .18, .17, .16, .15, .14])
        for k, t in enumerate(gaps):
            far = k / (len(gaps) - 1)
            c = clunk(1.0 - .72 * far, 1 - .5 * far)
            c = filt(c, "low", 2600 * (1 - far) ** 1.5 + 420)
            z = room(c, .25 + 1.1 * far, "long", (-1) ** k * .35 * (1 - far))
            put_ = min(len(z), len(y) - int(t * SR))
            y[int(t * SR):int(t * SR) + put_] += z[:put_] * (1 if k == 0 else .55)
        x = zeros(5.5)
        catches(x, .02, .9)
        roots = ([B, 2 * F, 4 * B, 4 * D, 4 * F], [G, 2 * D, 4 * B, 4 * D, 4 * G], [B, 2 * D, 2 * G, 4 * C, 4 * F])[i]
        for k, f in enumerate(roots):
            put(x, key(f, 3.6, .32 - .03 * k), .10 + .05 * k)
            put(x, swell(f, 5.0, .060 - .006 * k, .30), .20)
        z = room(x, .45, "long", 0, 1.5)
        n = min(len(z), len(y))
        y[:n] += z[:n]
        done("rally", i + 1, y[:int(6.4 * SR)], .72)

# ---------------------------------------------------------------- a lamp goes
def goes(x, how, v=1.0):
    n = int(.5 * SR)
    t = T(n)
    droop = 1 - .46 * np.clip(t / .24, 0, 1) ** 1.3
    body = filt(hum(.5, 100, droop, .8), "low", 1100) * np.exp(-t / .085) * (1 - np.exp(-t / .002))
    put(x, tick(rng.uniform(560, 720), .42 * v, .5), 0)
    put(x, body, .004, .30 * v)
    put(x, modes([168 * rng.uniform(.95, 1.06), 92], [.07, .11], [1, .8], .5), .002, .20 * v)
    if how == "crackle":
        for k in range(7):
            put(x, tick(rng.uniform(1800, 3600), .12 * rng.uniform(.4, 1)), rng.uniform(.01, .21))
    elif how == "glass":
        put(x, modes([3120, 4390, 5870], [.030, .018, .012], [1, .5, .3], .2), .03, .10)
    elif how == "gasp":
        s = air(.21, 300, 2600)
        s *= np.linspace(0, 1, len(s)) ** 3
        put(x, fade(s, .002, .004), 0, .50)
    elif how == "relay":
        put(x, filt(clunk(.4, .5), "low", 1400), .075)
    elif how == "sag":
        m = int(.9 * SR)
        put(x, filt(hum(.9, 100, 1 - .60 * np.clip(T(m) / .7, 0, 1)), "low", 420) * np.exp(-T(m) / .22), .01, .30)
    elif how == "sigh":
        s = air(.5, 200, 900) * np.exp(-T(int(.5 * SR)) / .09)
        put(x, s, .02, .45)
    elif how == "thud":
        put(x, filt(clunk(.7), "low", 260), .10)
    elif how == "twice":
        put(x, tick(rng.uniform(1300, 1500), .16), .12)
        put(x, tick(rng.uniform(560, 640), .24, .4), .19)


HOW = ["plain", "crackle", "glass", "gasp", "relay", "sag", "sigh", "thud", "twice", "plain"]
if want("miss"):
    for i, how in enumerate(HOW):
        x = zeros(1.4)
        goes(x, how)
        done("miss", i + 1, room(x, .16, "near", rng.uniform(-.2, .25), .7), .42)

if want("fall"):
    for i, how in enumerate(HOW[:8]):
        x = zeros(2.0)
        goes(x, how)
        n = int(.95 * SR)
        t = T(n)
        f = 31 + 38 * np.exp(-t / .22)
        put(x, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .26) * (1 - np.exp(-t / .02)), .03, .55)  # under the floor
        put(x, filt(air(.8, 90, 300) * np.exp(-T(int(.8 * SR)) / .16), "low", 260), .04, .50)
        done("fall", i + 1, room(x, .24, "long", rng.uniform(-.2, .25), .9), .50)

if want("guard"):
    for i, f in enumerate((2 * F, 2 * D)):
        x = zeros(2.6)
        put(x, tick(900, .30, .6), 0)
        n = int(2.2 * SR)
        t = T(n)
        dip = 1 - .88 * np.exp(-((t - .17) / .055) ** 2) - .35 * np.exp(-((t - .33) / .04) ** 2)
        put(x, (key(f, 2.2, .34) + key(f / 2, 2.2, .30) + key(f * 1.5 if i else f * 4 / 3, 2.2, .16)) * dip, .01)
        put(x, filt(hum(1.2), "low", 1200) * np.exp(-T(int(1.2 * SR)) / .4) * dip[:int(1.2 * SR)], .01, .09)
        put(x, tick(1900, .16), .24)
        done("guard", i + 1, room(x, .25, "near", 0, 1.0), .52)

# ---------------------------------------------------------------- music from a room one never finds
BEAT = 60 / 74
SONG = [  # bar by bar: the bass, two notes over it, the tune (beat, note, how long)
    (B / 2, (D, F), [(0, 2 * F, 2), (2, 2 * G, 1)]), (B / 2, (D, F), [(0, 2 * F, 1.5), (1.5, 2 * D, 1.5)]), (G / 2, (B, D), [(0, 2 * D, 2), (2, 2 * F, 1)]), (G / 2, (B, D), [(0, 4 * B / 2, 3)]),
    (Eb / 2, (B, G), [(0, 2 * G, 2), (2, 4 * B, 1)]), (F / 2, (C, A), [(0, 2 * A, 1.5), (1.5, 2 * F, 1.5)]), (D / 2, (A / 2 * 2, F), [(0, 2 * F, 2), (2, 2 * D, 1)]), (G / 2, (B, D), [(0, 2 * G, 3)]),
    (Eb / 2, (B, G), [(0, 4 * B, 2), (2, 2 * G, 1)]), (C / 2, (G / 1, Eb), [(0, 2 * G, 1), (1, 2 * F, 1), (2, 2 * Eb, 1)]), (F / 2, (C, Eb), [(0, 2 * F, 2), (2, 2 * C, 1)]), (F / 2, (C, Eb), [(1, 2 * C, 2)]),
    (B / 2, (D, F), [(0, 2 * D, 2), (2, 2 * F, 1)]), (G / 2, (B, D), [(0, 4 * B, 1.5), (1.5, 2 * G, 1.5)]), (F / 2, (C, Eb), [(0, 2 * F, 1), (1, 2 * Eb, 1), (2, 2 * C, 1)]), (B / 2, (D, F), [(0, 2 * B, 3)]),
]


def play(bars, tone, tail=4.0, drums=False):
    x = zeros(len(bars) * 3 * BEAT + tail)
    for b, (bass, two, tune) in enumerate(bars):
        t0 = b * 3 * BEAT
        late = lambda: rng.uniform(-.012, .018)  # noqa: E731
        put(x, tone(bass * 2, 2.4, .42), max(0, t0 + late()))
        for q in (1, 2):
            for f in two:
                put(x, tone(f, .9, .15), t0 + q * BEAT + late())
        for q, f, d in tune:
            put(x, tone(f, d * BEAT * 1.5 + .5, .40), t0 + q * BEAT + late() + .01)
    return x


def worn(x, wow=.0045, flutter=.0007):
    """An old machine plays it: the speed is never quite the same twice, and always comes back to where it was."""
    n = len(x)
    t = T(n)
    sec = n / SR
    d = wow * np.sin(2 * np.pi * t * round(sec * .34) / sec) / (2 * np.pi * .34) + wow * .6 * np.sin(2 * np.pi * t * round(sec * .81) / sec + 1) / (2 * np.pi * .81) + flutter * np.sin(2 * np.pi * t * round(sec * 6.3) / sec) / (2 * np.pi * 6.3)
    return np.interp(t + d - d[0], t, x, period=sec)


def ring(x, n):
    """Folds what runs over the end back onto the beginning: a loop without a seam."""
    y = x[:n].copy()
    k = n
    while k < len(x):
        m = min(n, len(x) - k)
        y[:m] += x[k:k + m]
        k += n
    return y


if want("halls_music"):
    x = play(SONG, lambda f, s, v: key(f, s, v, .9, .014))
    n = int(len(SONG) * 3 * BEAT * SR)
    x = worn(ring(x, n))
    wet = np.stack([ring(fftconvolve(x, ROOMS["long"][:, c]), n) for c in range(2)], axis=1)
    y = .34 * np.stack([x, x], axis=1) + 1.0 * wet
    c = np.zeros(n)  # dust in the groove
    for k in rng.integers(0, n, int(n / SR * 5)):
        c[k] += rng.uniform(-1, 1) ** 3
    y += .05 * ring(filt(c, "band", [900, 4200]), n)[:, None]
    y = filt(np.concatenate([y[-SR:], y]), "band", [90, 5200])[SR:]
    write("halls_music", y / np.abs(y).max() * .62, 2)

# ---------------------------------------------------------------- the air of the place, and what presses
def loop(make, sec, over=3.0):
    x = make(sec + over)
    k, n = int(over * SR), int(sec * SR)
    a = np.linspace(0, np.pi / 2, k)[:, None]
    y = x[:n].copy()
    y[:k] = x[:k] * np.sin(a) + x[n:n + k] * np.cos(a)
    return y


if want("ambience_halls"):
    def breath_of_it(sec):
        n = int(sec * SR)
        y = np.zeros((n, 2))
        for c in range(2):
            duct = air(sec, 70, 240) * slow(sec, .10, .5, 1.0) * 1.0 + air(sec, 240, 620) * slow(sec, .16, .12, .55) * .75 + air(sec, 620, 1700) * slow(sec, .12, .0, .28) * .5
            y[:, c] = duct * .5
        t = T(n)
        drone = (np.sin(2 * np.pi * 58.27 * t) * .5 + np.sin(2 * np.pi * 116.54 * t) * .34 * slow(sec, .08, .3, 1) + np.sin(2 * np.pi * 174.8 * t) * .15 * slow(sec, .07, .0, 1) + np.sin(2 * np.pi * 233.1 * t + 1) * .09 * slow(sec, .11, .0, 1))
        tubes = filt(hum(sec, 100, None, .9), "band", [180, 1300]) * slow(sec, .13, .0, 1.0) ** 2 * .030
        return y + (.055 * drone + tubes)[:, None]
    y = loop(breath_of_it, 27)
    write("ambience_halls", y / np.abs(y).max() * .50, 2)

if want("halls_weight"):
    def weight(sec):
        n = int(sec * SR)
        t = T(n)
        y = np.zeros((n, 2))
        for c in range(2):
            low = sum(np.sin(2 * np.pi * f * t + c * p) * slow(sec, .2, .4, 1) for f, p in ((49.0, .4), (51.9, 1.1), (98.6, .7), (104.0, 1.9)))
            cluster = sum(np.sin(2 * np.pi * f * t + c * 1.3 * k) * slow(sec, .17, 0, 1) ** 2 for k, f in enumerate((311.1, 329.6, 349.9, 622.9, 659.0)))
            teeth = air(sec, 380, 900) * slow(sec, .3, .1, 1) ** 2
            y[:, c] = .30 * low + .085 * cluster + .16 * teeth
        return y
    y = loop(weight, 19)
    write("halls_weight", y / np.abs(y).max() * .50, 2)

# ---------------------------------------------------------------- larger things
if want("charge"):
    for i, bars in enumerate((SONG[0:2], SONG[4:6], SONG[8:10], SONG[12:14])):
        tune = play(bars, lambda f, s, v: key(f, s, v, .8), 1.0)
        x = zeros(4.3)
        put(x, tune[:int(3.9 * SR)], .30)
        for f, v in ((B, .10), (2 * D, .075), (2 * F, .07), (4 * B, .04)):  # and the warmth of a room with people in it: there from the first crack
            put(x, swell(f, 3.9, v, .16), .16)
        n = len(x)
        t = T(n)
        wet = room(x, .35, "near")[:n]
        shut, open_ = filt(wet, "low", 260), filt(wet, "low", 5200)
        k = np.clip((t - .16) / .5, 0, 1) ** 1.5 * np.clip((3.15 - t) / .55, 0, 1) ** 1.2  # how far the door stands open
        y = shut * (.35 * np.clip(t / .1, 0, 1) * np.clip((4.2 - t) / .8, 0, 1))[:, None] + open_ * k[:, None]
        z = zeros(4.6)
        put(z, tick(980, .40, .8), 0)
        put(z, filt(clunk(.60), "low", 2400), .055)
        put(z, air(1.1, 260, 1500) * np.sin(np.linspace(0, np.pi, int(1.1 * SR))) ** 2, .10, .10)
        put(z, filt(clunk(.55), "low", 900), 3.18)
        put(z, tick(760, .18, .4), 3.24)
        z = room(z, .35, "long", .15, 1.5)
        m = max(len(z), n)
        o = np.zeros((m, 2))
        o[:len(z)] += z
        o[:n] += y / np.abs(y).max() * .75
        done("charge", i + 1, o[:int(5.2 * SR)], .62)

if want("charge_big"):
    x = zeros(13)
    y = np.zeros((int(15 * SR), 2))
    for k in range(9):  # every door in the hall
        c = filt(clunk(1.0 - .05 * k), "low", 2800 - 190 * k)
        z = room(c, .4 + .09 * k, "long", (-1) ** k * .5)
        i0 = int((.02 + .33 * k ** .92) * SR)
        y[i0:i0 + len(z)] += .55 * z[:len(y) - i0]
    for bar, (ch, at) in enumerate((([B, 2 * D, 2 * F, 4 * B, 4 * D], .5), ([G, 2 * D, 2 * G, 4 * B, 4 * D], 2.9), ([Eb, 2 * Eb, 2 * G, 4 * B, 4 * Eb], 5.1), ([B / 2, B, 2 * F, 4 * B, 4 * D, 4 * F], 7.3))):
        for k, f in enumerate(ch):
            put(x, key(f, 4.2, .30), at + .055 * k)
            put(x, swell(f, 4.4 if bar < 3 else 5.6, .085, .42), at - .2)
    wind = air(12, 200, 1400) * slow(12, .3, .2, 1) * np.clip(T(int(12 * SR)) / 5, 0, 1) * np.clip((12 - T(int(12 * SR))) / 3, 0, 1)
    put(x, wind, .5, .10)
    z = room(x, .55, "long")
    n = min(len(z), len(y))
    y[:n] += z[:n]
    done("charge_big", 1, y[:int(14 * SR)], .75)

if want("complete"):
    for i, ch in enumerate((([F, 2 * C, 2 * G], [B, 2 * D, 2 * F, 4 * B]), ([G, 2 * D, 2 * F], [B, 2 * F, 4 * B]), ([C, 2 * C, 2 * F], [B, 2 * D, 2 * F, 4 * C]))):
        x = zeros(6.5)
        put(x, filt(clunk(.7), "low", 1500), 0)  # a bar lifted, then the open air
        put(x, tick(840, .22, .5), .05)
        w = air(5.2, 160, 1100) * slow(5.2, .5, .35, 1) * np.sin(np.linspace(0, np.pi, int(5.2 * SR))) ** 1.2
        put(x, w, .15, .16)
        for k, f in enumerate(ch[0]):
            put(x, key(f, 1.8, .30), .30 + .06 * k)
        for k, f in enumerate(ch[1]):
            put(x, key(f, 3.6, .34), 1.35 + .07 * k)
            put(x, swell(f, 4.0, .050, .3), 1.35)
        done("complete", i + 1, room(x, .35, "long", 0, 1.8), .60)

# ---------------------------------------------------------------- heard now and then, a long way off
def far(i, x, cut=900, peak=.30, pan=0.0):
    done("far", i, room(filt(x, "low", cut), 2.2, "far", pan), peak)


if want("far"):
    x = zeros(1.2); put(x, clunk(1), 0); put(x, clunk(.5), .16); far(1, x, 700, .30, -.5)  # noqa: E702  a door
    x = zeros(2.2); [put(x, modes([402, 655, 1130], [.12, .07, .04], [1, .6, .3], .8), t, g) for t, g in ((0, 1), (.31, .6), (.55, .8))]; far(2, x, 1300, .20, .6)  # noqa: E702  a pipe
    x = zeros(3.4)  # a telephone nobody picks up
    for t in (0, 1.0):
        n = int(.72 * SR)
        r = (np.sin(2 * np.pi * 932 * T(n)) + np.sin(2 * np.pi * 1108 * T(n))) * (.5 + .5 * np.sign(np.sin(2 * np.pi * 19 * T(n))))
        put(x, fade(filt(r, "low", 2600), .004, .06), t, .5)
    far(3, x, 1150, .16, .4)
    x = zeros(3.2); put(x, key(4 * D, 2.0, .9, .6), 0); put(x, key(4 * B, 2.4, .9, .6), .62); far(4, x, 1500, .20, -.3)  # noqa: E702  a chime, for whom
    x = zeros(1.6)  # a chair
    s = np.zeros(SR)
    at = 0.0
    while at < .74:
        k = int(at * SR)
        s[k] = rng.uniform(.6, 1)
        at += rng.uniform(.006, .011)
    put(x, fftconvolve(s, modes([310, 520, 890, 1340], [.012, .010, .007, .005], [1, .9, .6, .4], .08))[:int(.9 * SR)] * np.interp(np.arange(int(.9 * SR)), [0, .2 * SR, .8 * SR, .9 * SR], [0, 1, .7, 0]), 0)
    far(5, x, 1300, .22, .2)
    x = zeros(4.5); [put(x, filt(clunk(.7 + .06 * k, .8), "low", 600), .62 * k + rng.uniform(0, .04)) for k in range(6)]; far(6, x, 560, .22, -.7)  # noqa: E702  somebody walking
    x = zeros(3.0); [put(x, tick(rng.uniform(1200, 2600), rng.uniform(.3, 1)), t) for t in np.sort(rng.uniform(0, 1.6, 13))]; far(7, x, 2600, .16, .7)  # noqa: E702  a tube that won't
    n = int(4.2 * SR)  # a lift: it comes, it stands
    c = np.interp(T(n), [0, .9, 3.1, 3.9, 4.2], [.45, 1, 1, .5, .4])
    x = zeros(5.2); put(x, filt(hum(4.2, 74, c, .9), "band", [120, 900]) * np.interp(T(n), [0, .5, 3.2, 4.1], [0, 1, .9, 0]), 0, .5); put(x, clunk(.8), 4.15)  # noqa: E702
    far(8, x, 760, .24, -.2)

# ---------------------------------------------------------------- seldom
if want("deep"):
    def hush(sec, a, b, v):  # breath: noise through a mouth
        n = int(sec * SR)
        s = noise(sec)
        x = filt(s, "band", [a * .8, a * 1.25]) + .55 * filt(s, "band", [b * .85, b * 1.2]) + .2 * filt(s, "band", [2500, 4200])
        return v * x * np.sin(np.linspace(0, np.pi, n)) ** 1.5

    # 1: the room breathes, twice in and out
    x = zeros(13.5)
    for k in range(3):
        put(x, hush(1.7, 700, 1900, .75), .2 + 4.4 * k)
        put(x, hush(2.3, 480, 1150, 1.0), 2.1 + 4.4 * k)
        n = int(2.3 * SR)
        put(x, np.sin(2 * np.pi * 47 * T(n)) * np.sin(np.linspace(0, np.pi, n)) ** 2, 2.1 + 4.4 * k, .7)
    done("deep", 1, room(filt(x, "low", 2400), .55, "long"), .26)

    # 2: from inside the door, three times, politely; and once more
    x = zeros(5.0)
    for t, g in ((0, .9), (.46, 1), (.93, .82), (3.4, .42)):
        k = modes([172, 296, 451, 733, 1180], [.060, .046, .034, .020, .012], [1, .9, .6, .35, .2], .4) + .0
        k[:60] += noise(1)[:60] * .3
        put(x, fade(k, .0008, .05), t, g)
    done("deep", 2, room(filt(x, "low", 2000), .22, "near", .55), .40)

    # 3: bare feet on a wet floor, coming, and then not
    x = np.zeros((int(9 * SR), 2))
    for k in range(7):
        n = int(.3 * SR)
        s = filt(noise(.3), "band", [260, 1500]) * np.exp(-T(n) / .028) + .7 * filt(noise(.3), "band", [1400, 3600]) * np.exp(-((T(n) - .05) / .03) ** 2) + modes([118, 190], [.05, .03], [1, .6], .3)[:n] * .9
        near = (k / 6) ** 1.4
        z = room(filt(s, "low", 700 + 2300 * near), 1.7 - 1.4 * near, "long", -.75 + .2 * near) * (.16 + .84 * near)
        i0 = int((.86 * k + rng.uniform(0, .06)) * SR)
        x[i0:i0 + len(z)] += z[:len(x) - i0]
    done("deep", 3, x, .34)

    # 4: somebody hums what the music plays, a little flat, close by
    x = zeros(13.5)
    ph = 0.0
    tune = [(b * 3 + q, f / 2, d) for b, (_, _, tn) in enumerate(SONG[:4]) for q, f, d in tn]
    n = len(x)
    f0, amp = np.zeros(n), np.zeros(n)
    beat = BEAT * 1.12
    for q, f, d in tune:
        a, b = int(q * beat * SR), min(n, int((q + d) * beat * SR))
        f0[a:b] = f
        m = b - a
        amp[a:b] = np.minimum(1, np.minimum(np.arange(m) / (.09 * SR), (m - np.arange(m)) / (.16 * SR))) * rng.uniform(.8, 1)
    f0[f0 == 0] = f0[f0 > 0][-1]
    w = int(.07 * SR) | 1
    f0 = fftconvolve(np.pad(f0, w, mode="edge"), np.ones(w) / w, "same")[w:-w]
    f0 *= 2 ** ((-34 - 22 * np.linspace(0, 1, n) + 13 * np.sin(2 * np.pi * 4.9 * T(n)) * slow(13.5, .7, .2, 1)) / 1200)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    v = sum(np.sin(k * ph + .3 * k) / k ** 1.7 for k in range(1, 9))
    v = v + .5 * filt(v, "band", [210, 330]) + .35 * filt(v, "band", [900, 1200])
    x = filt((v + .05 * filt(noise(13.5), "band", [500, 2500])) * amp, "low", 1500)
    done("deep", 4, room(x, .30, "near", -.45), .30)

    # 5: a hand on the other side of the glass
    x = zeros(2.6)
    put(x, modes([96, 164, 243], [.07, .05, .03], [1, .7, .4], .4), 0, .9)
    n = int(1.3 * SR)
    t = T(n)
    sq = np.sin(2 * np.pi * np.cumsum(760 + 140 * np.sin(2 * np.pi * 1.1 * t) - 90 * t) / SR) * (.5 + .5 * np.sign(np.sin(2 * np.pi * np.cumsum(38 + 30 * t) / SR)))
    put(x, filt(sq, "band", [500, 2600]) * np.sin(np.linspace(0, np.pi, n)) ** 2 * slow(1.3, 5, .1, 1), .5, .22)
    done("deep", 5, room(x, .28, "near", .55), .26)

    # 6: it lets go: what was pressing leaves, and the hall is only a hall
    x = zeros(4.6)
    w = air(1.5, 180, 1600) * np.exp(-T(int(1.5 * SR)) / .32) * (1 - np.exp(-T(int(1.5 * SR)) / .03))
    put(x, w, 0, .42)
    for k, f in enumerate((B, 2 * D, 2 * F, 4 * C, 4 * F)):
        put(x, key(f, 3.4, .28 - .02 * k), .06 + .06 * k)
        put(x, swell(f, 4.0, .055, .25), .05)
    done("deep", 6, room(x, .40, "long", 0, 1.5), .55)

    # 7: the light is drawn out of everything
    x = zeros(3.4)
    n = int(2.6 * SR)
    t = T(n)
    put(x, filt(noise(2.6), "band", [150, 1300]) * (t / 2.6) ** 3.2, 0, .5)
    put(x, sum(np.sin(2 * np.pi * np.cumsum(f * (1 + .035 * (t / 2.6) ** 2)) / SR) for f in (155.6, 164.8, 311.1, 329.6)) * (t / 2.6) ** 2.6, 0, .16)
    x[n:] = 0
    done("deep", 7, room(fade(x[:n], .01, .006), .35, "long"), .30)

# ---------------------------------------------------------------- small things, in one channel: halls.js says from where (D109)
def small(kind, i, x, wet=.35, where="long", cut=None, peak=.5):
    """One sound with the hall it is in, folded into one channel."""
    if cut:
        x = filt(x, "low", cut)
    done(kind, i, room(x, wet, where, 0, 1.6).mean(axis=1, keepdims=True).repeat(2, 1), peak)
    # one channel is enough, and half the size
    p = os.path.join(OUT, f"{kind}_{i:02d}.ogg")
    q = p + ".tmp.ogg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-ac", "1", "-c:a", "libvorbis", "-q:a", "3", q], check=True)
    os.replace(q, p)


if want("tread"):  # a soft sole on boards: the heel, a little of the ball after it
    for i in range(4):
        n = int(.42 * SR)
        t = T(n)
        x = zeros(.6)
        h = modes([92 + 9 * i, 151 + 6 * i, 236], [.050, .032, .020], [1, .7, .35], .4)
        put(x, h, 0, .9)
        put(x, filt(noise(.06), "band", [180, 900]) * np.exp(-T(int(.06 * SR)) / .012), 0, .5)
        put(x, filt(noise(.20), "band", [500, 2600]) * np.sin(np.linspace(0, np.pi, int(.20 * SR))) ** 2, .085 + .01 * i, .10)
        put(x, h, .118 + .008 * i, .30)
        small("tread", i + 1, x, .22, "near", 2400, .42)

if want("latch"):
    for i in range(3):
        x = zeros(1.8)
        if i == 0:  # a door drawn to, with care
            put(x, filt(clunk(.55, .6), "low", 900), .34)
            put(x, tick(980, .30, .5), .36)
            put(x, air(.36, 140, 700) * np.linspace(0, 1, int(.36 * SR)) ** 2, 0, .12)
        elif i == 1:  # a handle tried: down, and up again
            put(x, tick(1240, .26, .4), 0)
            put(x, modes([420, 660, 1010], [.03, .02, .014], [1, .6, .4], .2), .012, .28)
            put(x, tick(1080, .20, .4), .62)
            put(x, modes([400, 640, 980], [.03, .02, .014], [1, .6, .4], .2), .63, .20)
        else:  # a hinge, a hand's breadth
            n = int(1.0 * SR)
            f = 310 + 70 * np.sin(np.linspace(0, 2.6, n)) + 12 * rng.standard_normal(n).cumsum() / 90
            y = np.sign(np.sin(2 * np.pi * np.cumsum(f / 7) / SR))
            put(x, filt(y, "band", [280, 1500]) * np.sin(np.linspace(0, np.pi, n)) ** 1.5 * slow(1.0, 7, .1, 1), 0, .20)
        small("latch", i + 1, x, .40, "long", 1900, .34)

if want("home"):  # somebody lives here
    def cup():
        x = zeros(1.6)
        put(x, modes([1140, 2090, 3170, 4480], [.11, .07, .04, .02], [1, .6, .35, .2], .6), 0, .40)
        put(x, filt(clunk(.4, .3), "low", 900), 0)
        put(x, modes([1130, 2070, 3150], [.05, .03, .02], [1, .5, .3], .3), .13, .12)
        return x

    def pen():
        x = zeros(3.6)
        at = 0.0
        while at < 3.0:
            d = rng.uniform(.05, .16)
            put(x, filt(noise(d), "band", [1500, 5200]) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 1.2, at, rng.uniform(.18, .40))
            at += d + rng.uniform(.02, .07) + (.32 if rng.random() < .16 else 0)
        return x

    def page_():
        x = zeros(1.2)
        put(x, filt(noise(.34), "band", [900, 5200]) * np.sin(np.linspace(0, np.pi, int(.34 * SR))) ** 2 * slow(.34, 22, .2, 1), 0, .5)
        put(x, filt(noise(.05), "low", 1300) * np.exp(-T(int(.05 * SR)) / .012), .36, .5)
        return x

    def chair():
        x = zeros(1.4)
        s, at = np.zeros(int(.5 * SR)), 0.0
        while at < .38:
            s[int(at * SR)] = rng.uniform(.5, 1)
            at += rng.uniform(.008, .015)
        put(x, fftconvolve(s, modes([240, 410, 700], [.014, .011, .008], [1, .8, .5], .08))[:len(s)], 0, .6)
        put(x, clunk(.35), .46)
        return x

    def water():
        x = zeros(2.8)
        n = int(2.0 * SR)
        up = np.linspace(0, 1, n)
        y = np.zeros(n)
        for _ in range(150):
            k = int(rng.uniform(0, 1.9) * SR)
            f = rng.uniform(420, 900) * (1 + .7 * k / n)
            m = int(rng.uniform(.012, .035) * SR)
            put(y, np.sin(2 * np.pi * f * T(m) * (1 + 2.4 * T(m))) * np.exp(-T(m) / .009), k / SR, rng.uniform(.1, .5))
        y += filt(noise(2.0), "band", [700, 2600]) * .16
        put(x, y * np.minimum(1, up * 12) * np.minimum(1, (1 - up) * 9), 0, .7)
        return x

    def match_():
        x = zeros(2.6)
        put(x, filt(noise(.16), "high", 1700) * np.linspace(.2, 1, int(.16 * SR)), 0, .22)
        put(x, filt(noise(.9), "band", [500, 5000]) * np.exp(-T(int(.9 * SR)) / .22), .15, .42)
        put(x, air(.32, 400, 1700) * np.sin(np.linspace(0, np.pi, int(.32 * SR))) ** 2, 1.75, .35)  # and blown out
        return x
    for i, f in enumerate((cup, pen, page_, chair, water, match_)):  # through a door: the top is gone
        small("home", i + 1, f(), .30, "near", 1500, .34)


def says(sec, f0, plan, soft=1.0):
    """A man's voice behind a wall: the pitch and the pace of talk, and no words. plan: (when, how long, half tones, vowel)."""
    n = int(sec * SR)
    t = T(n)
    pitch, amp, f1, f2 = np.zeros(n), np.zeros(n), np.full(n, 420.0), np.full(n, 1100.0)
    for at, d, st, v in plan:
        a, b = int(at * SR), min(n, int((at + d) * SR))
        u = np.linspace(0, 1, b - a)
        pitch[a:b] = st + 1.1 * np.sin(u * np.pi) - .8 * u
        amp[a:b] = np.maximum(amp[a:b], np.sin(np.pi * np.clip(u, 0, 1)) ** .55 * rng.uniform(.75, 1))
        F = {"a": (640, 1150), "o": (430, 820), "i": (300, 1750), "u": (320, 780), "e": (470, 1500)}[v]
        f1[a:b], f2[a:b] = F
    w = int(.045 * SR) | 1
    k = np.hanning(w) / np.hanning(w).sum()
    pitch, amp, f1, f2 = (fftconvolve(np.pad(z, w, mode="edge"), k, "same")[w:-w] for z in (pitch, amp, f1, f2))
    ph = 2 * np.pi * np.cumsum(f0 * 2 ** (pitch / 12) * (1 + .006 * slow(sec, 9, -1, 1))) / SR
    y = np.zeros(n)
    for h in range(1, 22):
        hz = h * f0
        g = np.exp(-.5 * ((hz - f1) / 110) ** 2) + .55 * np.exp(-.5 * ((hz - f2) / 170) ** 2) + .10 / h
        y += g * h ** -.55 * np.sin(h * ph)
    return (y + .10 * filt(noise(sec), "band", [600, 2400]) * soft) * amp


if want("mutter"):
    for i, plan in enumerate((
        [(.0, .15, 2, "u"), (.17, .22, 4, "i"), (.62, .15, 3, "e"), (.80, .20, 1, "a"), (1.02, .18, 0, "u"), (1.28, .34, -2, "o")],
        [(.0, .20, 0, "e"), (.24, .14, 2, "i"), (.40, .16, 3, "a"), (.60, .15, 2, "o"), (.78, .28, 5, "e"), (1.75, .16, 1, "i"), (1.93, .18, 0, "a"), (2.14, .38, -3, "a")],
        [(.0, .24, 3, "a"), (.30, .32, 5, "a"), (1.10, .14, 0, "i"), (1.26, .16, 1, "o"), (1.46, .15, 0, "e"), (1.64, .20, 2, "a"), (1.88, .36, -2, "u")])):
        small("mutter", i + 1, np.concatenate([says(max(p[0] + p[1] for p in plan) + .2, 118, plan), zeros(.4)]), .45, "near", 620, .30)

# A tune that isn't the hall's own. Whose it is stands in the sealed bible (7.2); here it only ever comes in pieces
MILL = [[("F", .5), ("2B", 1), ("2B", 1), ("F", 1), ("2C", 1), ("2C", 1.6)],
        [("F", .5), ("2B", 1), ("2B", 1), ("F", 1), ("2C", 1), ("2C", 1), ("2C", .5), ("2D", 1), ("2C", .5), ("2B", 1), ("2C", .5), ("2D", 2)],
        [("2D", .5), ("2F", 1), ("2F", .5), ("2D", 1), ("2C", .5), ("2B", 1), ("2B", .5), ("2C", .5), ("2C", .5), ("2D", 1), ("2C", .5), ("2B", 1), ("G", .5), ("F", 2)],
        [("F", .5), ("G", 1), ("G", .5), ("G", 1), ("2B", .5), ("2C", 1.5), ("2C", 1), ("2C", .5), ("2D", 1), ("2D", .5), ("2C", 1.6)],
        [("F", .5), ("2B", 1), ("2B", .5), ("2C", 1), ("2C", .5), ("2D", 1.5), ("2D", 1), ("2D", .5), ("2C", 1), ("2B", .5), ("G", 1), ("F", .5), ("2B", 2.6)]]


def hums(line, beat=.44, flat=-24, whistle=False):
    hz = {"F": F, "G": G, "2B": 2 * B, "2C": 2 * C, "2D": 2 * D, "2F": 2 * F}
    sec = sum(d for _, d in line) * beat + .5
    n = int(sec * SR)
    f0, amp, at = np.zeros(n), np.zeros(n), .05
    for name, d in line:
        a, b = int(at * SR), min(n, int((at + d * beat * rng.uniform(.96, 1.05)) * SR))
        m = b - a
        f0[a:b] = hz[name] * (4 if whistle else 1)
        amp[a:b] = np.minimum(1, np.minimum(np.arange(m) / (.07 * SR), (m - np.arange(m)) / (.13 * SR))) * rng.uniform(.78, 1)
        at = b / SR
    f0[f0 == 0] = f0[f0 > 0][-1]
    w = int(.06 * SR) | 1
    f0 = fftconvolve(np.pad(f0, w, mode="edge"), np.ones(w) / w, "same")[w:-w] * 2 ** ((flat + 11 * np.sin(2 * np.pi * 4.7 * T(n)) * slow(sec, .8, .1, 1) + 14 * slow(sec, .5, -1, 1)) / 1200)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    if whistle:
        return (np.sin(ph) + .05 * np.sin(2 * ph) + .16 * filt(noise(sec), "band", [1100, 3000])) * amp
    v = sum(np.sin(k * ph + .3 * k) / k ** 1.8 for k in range(1, 9))
    v = v + .5 * filt(v, "band", [200, 320]) + .3 * filt(v, "band", [850, 1150])
    return (v + .05 * filt(noise(sec), "band", [500, 2200])) * amp


if want("tune"):
    for i, line in enumerate(MILL):
        small("tune", i + 1, np.concatenate([hums(line, .47), zeros(.5)]), .60, "long", 1100, .30)
    small("tune", 6, np.concatenate([hums(MILL[1], .40, -30, True), zeros(.5)]), 1.4, "far", 1800, .22)

if want("sough"):
    for i in range(3):
        if i < 2:  # one breath
            n = int((1.5 + .4 * i) * SR)
            s = noise(n / SR)[:n]
            x = (filt(s, "band", [420, 900]) + .6 * filt(s, "band", [1300, 2100])) * np.sin(np.linspace(0, np.pi, n)) ** 1.8
        else:  # cloth, going by
            n = int(1.3 * SR)
            x = filt(noise(1.3), "band", [500, 3400]) * np.sin(np.linspace(0, np.pi, n)) ** 2 * slow(1.3, 9, .15, 1)
        small("sough", i + 1, np.concatenate([x, zeros(.2)]), .14, "near", 2600, .26)

if want("tap"):
    for i in range(3):
        x = zeros(.3)
        put(x, modes([310 + 24 * i, 520 + 30 * i, 880], [.018, .013, .009], [1, .7, .4], .2), 0, .8)
        put(x, filt(noise(.004), "low", 2600), 0, .5)
        small("tap", i + 1, x, .22, "near", 2000, .30)

if want("spark"):  # a tube that catches, somewhere
    for i in range(3):
        x = zeros(1.5)
        catches(x, 0, .9)
        put(x, modes([2350, 3320], [.20, .11], [1, .4], .8), .16, .035)
        small("spark", i + 1, x, .45, "long", 5200, .30)
