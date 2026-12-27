"""Three clearly different ways to say yes and no behind the cards of the Siege and the watch, for the player's ear to choose from
(the test page is tools/preview/answers). Nothing here is in the game until he has chosen.

    python tools/sounds/make_answers.py OUT_FOLDER [a,b,c]

What he asked for (27 Dec 2026): eyes closed, he knows at once. Right is bright, warm and rising, and better with every one in
a row; the tenth is a reward. Wrong is low, dull, sour and falling, short, and nothing to dread. Still the empty halls.

  a   bells     struck glass and a warm ring under it            wrong: a cracked, muffled pair, sinking
  b   voices    a choir takes the light up a step                wrong: a low hum out of tune with itself, closed off
  c   current   a switch, current rising, an electric piano      wrong: the current dies

In all three: right 1 to 9 climbs the five notes of the halls (B flat), 5 is a small arrival, 9 stops on the chord that wants
to go home, 10 goes home. Wrong lies more than an octave below, a half tone against itself, and falls. What a small laptop
can't play (below 180 Hz) never carries the meaning alone. Times: a right answer has said it in 0.45 s, the tenth in 1.1 s.
"""
import os
import sys

import numpy as np

OUT, SETS = sys.argv[1], (sys.argv[2].split(",") if len(sys.argv) > 2 else ["a", "b", "c"])
os.makedirs(OUT, exist_ok=True)
sys.argv = [sys.argv[0], OUT, "none"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_halls as H  # noqa: E402  (its helpers; "none" makes nothing)

SR, T, zeros, put, filt, noise, fade, room, key, swell, tick, clunk, hum, air = H.SR, H.T, H.zeros, H.put, H.filt, H.noise, H.fade, H.room, H.key, H.swell, H.tick, H.clunk, H.hum, H.air
rng = H.rng
Bb = 233.082  # B flat 3
N = {"Bb2": Bb / 2, "D3": 146.832, "F3": 174.614, "G3": 195.998, "Bb3": Bb, "C4": 261.626, "D4": 293.665, "Eb4": 311.127, "F4": 349.228, "G4": 391.995, "A4": 440.0, "Bb4": 2 * Bb, "C5": 523.251, "D5": 587.33, "Eb5": 622.254,
     "F5": 698.456, "G5": 783.991, "A5": 880.0, "Bb5": 4 * Bb, "C6": 1046.502, "D6": 1174.659, "Eb6": 1244.508, "F6": 1396.913, "G6": 1567.982, "A6": 1760.0, "Bb6": 8 * Bb, "D7": 2349.318, "F7": 2793.826}
# what each one in a row plays: quick notes upwards, the last of them is where it lands; and what lies warm beneath
CLIMB = [("Bb4 F5", "Bb3 F4"), ("C5 G5", "C4 G4"), ("D5 F5 Bb5", "Bb3 D4 F4"), ("F5 Bb5 C6", "G3 D4 Bb4"), ("Bb4 D5 F5 Bb5", "Bb3 F4 D4 Bb4"),
         ("F5 Bb5 D6", "Bb3 F4 D4"), ("G5 C6 Eb6", "C4 G4 Eb4"), ("Bb5 D6 F6", "G3 D4 Bb4"), ("F5 A5 C6 F6", "F3 C4 A4 Eb4")]


def notes(s):
    return [N[x] for x in s.split()]


# a register of its own for the glass: a small, high fourth upwards is the plainest yes there is
GLASS = [("F5 Bb5", "Bb3 F4"), ("Bb5 D6", "Bb3 D4"), ("F5 Bb5 D6", "G3 D4"), ("Bb5 D6 F6", "Bb3 F4"), ("F5 Bb5 D6 F6", "Bb3 D4 F4"),
         ("Bb5 F6 G6", "C4 G4"), ("D6 F6 Bb6", "Bb3 F4 D4"), ("F5 Bb5 F6 Bb6", "G3 D4 Bb4"), ("A5 C6 Eb6 F6", "F3 C4 Eb4")]


def weigh(x):
    """How loud its loudest 0.3 s are, in LUFS: on a small laptop's speakers (nothing under 200 Hz), or on headphones if that is
    more than 3 dB above it, so that nothing low is ever a blow."""
    return max(_weigh(x, 200, 4), _weigh(x, 60, 2) - 3)


def _weigh(x, lowest, order):
    y = filt(x, "high", lowest, order)
    y = y + .6 * filt(y, "high", 1500, 1)
    n = int(.3 * SR)
    p = np.cumsum((y ** 2).sum(axis=1))
    k = np.arange(0, max(1, min(len(p) - n, int(1.4 * SR))), 400)
    return -.691 + 10 * np.log10((p[k + n - 1] - p[k]).max() / n + 1e-12)


def save(name, x, loud):
    """Silence before, a soft end, a set loudness; what would clip is bent, not cut."""
    x = x / np.abs(x).max()
    for _ in range(4):
        x = x * 10 ** ((loud - weigh(x)) / 20)
        x = np.where(np.abs(x) > .6, np.sign(x) * (.6 + .3 * np.tanh((np.abs(x) - .6) / .3)), x)
    H.done(name, 1, x, min(.92, np.abs(x).max()))
    os.replace(os.path.join(OUT, name + "_01.ogg"), os.path.join(OUT, name + ".ogg"))


# ---------------------------------------------------------------- a: bells
def bell(f, sec=1.8, v=1.0, bright=1.0):
    n = int(sec * SR)
    t = T(n)
    x = np.zeros(n)
    for r, g, d in ((1, 1, 1), (2.002, .42, .62), (3.01, .20 * bright, .40), (4.17, .17 * bright, .22), (5.43, .11 * bright, .13), (8.1, .05 * bright, .07)):
        if f * r < 13000:
            x += g * (np.sin(2 * np.pi * f * r * t) + .45 * np.sin(2 * np.pi * f * r * 1.0012 * t + 1)) * np.exp(-t / (.30 * sec * d))
    c = filt(noise(.006), "band", [2600, 9000]) * np.linspace(1, 0, int(.006 * SR))
    x[:len(c)] += .20 * c * bright
    x[:int(.0015 * SR)] *= np.linspace(0, 1, int(.0015 * SR))
    return v * fade(x, .0003, .2 * sec)


def a_right(i):
    up, low = notes(GLASS[i][0]), notes(GLASS[i][1])
    x = zeros(3.0)
    gap = .082 if len(up) < 4 else .064
    for k, f in enumerate(up):
        last = k == len(up) - 1
        put(x, bell(f, 2.2 if last else 1.2, .62 if last else .40, 1.0 + .06 * i), k * gap)
        if last:
            put(x, bell(2 * f, 1.1, .10 + .012 * i), k * gap + .004)
    land = (len(up) - 1) * gap
    for k, f in enumerate(low):  # the warmth comes with the note it lands on
        put(x, key(f, 2.2, .13 + .008 * i, 1.0, .008), land + .006 * k)
        put(x, swell(f, 1.9, .016 + .006 * i, .22), land - .02)
    if i >= 5:  # a glitter over it, more every time
        for k in range(i - 3):
            put(x, bell(N["Bb6"] * [1, 1.122, 1.26, 1.498, .749, .84][k % 6], .5, .045), (len(up) - 1) * gap + .05 + .045 * k)
    save(f"a_right_{i + 1:02d}", room(x, .22 + .012 * i, "near", 0, 1.3), -14.6 + .28 * i)


def a_tenth():
    x = zeros(7.0)
    for k, f in enumerate(notes("Bb4 D5 F5 Bb5 D6 F6")):
        put(x, bell(f, 1.8, .36 + .03 * k), .068 * k)
    at = .068 * 6
    for k, f in enumerate(notes("Bb4 D5 F5 Bb5 D6 F6 Bb6")):
        put(x, bell(f, 4.4 - .2 * k, .44 - .035 * k), at + .010 * k)
    for k, f in enumerate(notes("Bb2 F3 Bb3 D4 F4 Bb4")):
        put(x, key(f, 4.6, .32, .9, .008), at + .006 * k)
        put(x, swell(f, 6.0, .105 - .008 * k, .30), at - .10)
    r = np.random.default_rng(10)
    for k in range(30):  # and it goes on glittering, down the whole hall
        f = notes("Bb5 C6 D6 F6 G6 Bb6 D7 F7")[r.integers(0, 8)]
        put(x, bell(f, .9, .085 * (1 - k / 34)), at + .20 + .105 * k + r.uniform(-.02, .02))
    # afterwards, when the word has been said: the last two bars of a tune one half knows
    for f, t0, v in ((N["F5"], 2.15, .20), (N["G5"], 2.45, .20), (N["Bb5"], 2.75, .26), (N["D6"], 3.05, .26), (N["Bb5"], 3.65, .24)):
        put(x, bell(f, 2.6, v), t0)
    save("a_tenth", room(x, .42, "long", 0, 1.8), -10.6)


def a_wrong(i):
    x = zeros(1.0)
    n = int(.62 * SR)
    t = T(n)
    for k, (f, t0, v) in enumerate((((233.1, 0, .8), (246.9, .0, .62), (174.6, .125, .95), (185.0, .125, .75)), ((220.0, 0, .8), (233.1, 0, .62), (155.6, .125, .95), (164.8, .125, .75)), ((207.7, 0, .8), (220.0, 0, .62), (146.8, .125, .95), (155.6, .125, .75)))[i]):
        sag = 1 - (.06 if t0 else .02) * np.clip(t / .35, 0, 1)
        ph = 2 * np.pi * np.cumsum(f * sag) / SR
        y = (np.sin(ph) + .55 * np.sin(2.0 * ph + 1) + .30 * np.sin(2.94 * ph) + .13 * np.sin(4.1 * ph)) * np.exp(-t / (.15 if t0 else .07))
        put(x, fade(y, .002, .1), t0, v * .5)
    d = filt(noise(.05), "low", 420) * np.exp(-T(int(.05 * SR)) / .012)  # a hand laid on it
    put(x, d, 0, .8)
    put(x, d, .125, 1.0)
    save(f"a_wrong_{i + 1}", room(filt(x, "low", 950, 3), .10, "near", 0, .35), -18.0)


# ---------------------------------------------------------------- b: voices
def ah(f, sec, v=1.0, vowel="ah", glide=0.0, at=.10, people=5, up=.05, down=.5):
    """A few people sing one note. glide: how many half tones below it they begin; at: when they have arrived."""
    n = int(sec * SR)
    t = T(n)
    form = {"ah": ((760, 130, 1), (1220, 160, .62), (2700, 260, .30), (3500, 300, .16)), "oh": ((480, 110, 1), (860, 130, .42), (2500, 260, .10)), "mm": ((230, 90, 1), (700, 200, .07))}[vowel]
    x = np.zeros(n)
    for p in range(people):
        cents = rng.uniform(-9, 9)
        vib = 1 + .0042 * np.sin(2 * np.pi * rng.uniform(4.9, 5.9) * t + rng.uniform(0, 6)) * np.clip(t / .5, 0, 1)
        g = 2 ** ((-glide * np.clip(1 - t / at, 0, 1) ** 1.6 + cents / 100) / 12)
        ph = 2 * np.pi * np.cumsum(f * g * vib) / SR + rng.uniform(0, 6)
        for h in range(1, int(min(26, 5200 / f)) + 1):
            hz = f * h
            e = sum(a * np.exp(-.5 * ((hz - c) / w) ** 2) for c, w, a in form) + .05 / h
            x += e * h ** -.35 * np.sin(h * ph + p * h)
    x /= people * .8
    br = filt(noise(sec), "band", [900, 4200]) * .035
    e = np.sin(np.clip(t / up, 0, 1) * np.pi / 2) ** 2 * np.exp(-np.clip(t - .12, 0, None) / down)
    return v * fade((x + br) * e, .001, .15 * sec)


def harp(f, sec=1.4, v=1.0):
    n = int(sec * SR)
    t = T(n)
    x = sum(np.sin(2 * np.pi * f * h * (1 + .00012 * h * h) * t + h) * h ** -1.25 * np.exp(-t * (2.4 + 1.6 * h) / sec) for h in range(1, 12) if f * h < 9000)
    return v * fade(x, .0012, .2 * sec)


def b_right(i):
    up, low = notes(CLIMB[i][0]), notes(CLIMB[i][1])
    x = zeros(3.2)
    gap = .078 if len(up) < 4 else .062
    for k, f in enumerate(up):
        put(x, harp(f, 1.3, .30), k * gap)
    land = (len(up) - 1) * gap
    put(x, ah(up[-1] if up[-1] < 1100 else up[-1] / 2, 2.4, .50, "ah", 4, .13, 6, .05, .50 + .03 * i), max(0, land - .06))
    put(x, ah(up[0], 2.4, .38, "ah", 2, .12, 5, .05, .48 + .03 * i), .01)
    for k, f in enumerate(low):
        put(x, ah(f, 2.3, .20 + .010 * i, "oh", 2, .10, 4, .05, .50 + .03 * i), land - .03 + .008 * k)
    if i >= 4:
        put(x, ah(up[-1] if up[-1] < 1100 else up[-1] * .75, 2.4, .10 + .03 * (i - 3), "ah", 5, .16, 6, .08, .7), land)
    save(f"b_right_{i + 1:02d}", room(x, .42 + .02 * i, "long", 0, 1.4), -14.6 + .28 * i)


def b_tenth():
    x = zeros(8.5)
    for k, f in enumerate(notes("Bb4 D5 F5 Bb5 D6 F6 Bb6")):
        put(x, harp(f, 2.2, .26), .055 * k + .50)
    for ch, t0, sec, d in (("Eb4 G4 Bb4 Eb5 G5", 0, .60, .5), ("F4 A4 C5 F5 A5", .27, .60, .5), ("Bb3 D4 F4 Bb4 D5 F5 Bb5", .54, 7.4, 2.2)):
        for k, f in enumerate(notes(ch)):
            put(x, ah(f, sec, .34, "ah" if f > 400 else "oh", 2 if t0 else 3, .10, 6, .05, d), t0 + .006 * k)
    for f in notes("Bb2 F3 Bb3"):
        put(x, ah(f, 7.0, .42, "oh", 0, .1, 5, .12, 2.4), .54)
        put(x, swell(f, 6.5, .10, .3), .50)
    # after the word: they go on by themselves
    for ch, t0 in (("D4 F4 Bb4 D5 F5", 2.30), ("Eb4 G4 Bb4 Eb5 G5", 3.05), ("F4 Bb4 D5 F5 Bb5", 3.95)):
        for k, f in enumerate(notes(ch)):
            put(x, ah(f, 3.6, .20, "ah", 1, .18, 5, .30, 1.3), t0 + .01 * k)
    save("b_tenth", room(x, .55, "long", 0, 1.8), -10.6)


def b_wrong(i):
    x = zeros(1.1)
    n = int(.70 * SR)
    t = T(n)
    lo = ((155.6, 164.8, 220.0), (146.8, 155.6, 207.7), (164.8, 174.6, 233.1))[i]
    y = np.zeros(n)
    for f, v in zip(lo, (1, .85, .45)):  # they start together and let go of the note
        for p in range(3):
            fall = 2 ** ((-4.2 * np.clip((t - .07) / .36, 0, 1) ** 1.15 + rng.uniform(-.18, .18)) / 12)
            ph = 2 * np.pi * np.cumsum(f * fall) / SR + rng.uniform(0, 6)
            y += v / 3 * sum(np.sin(h * ph + p) * a for h, a in ((1, 1), (2, .85), (3, .55), (4, .26), (5, .10)))
    y *= np.sin(np.clip(t / .022, 0, 1) * np.pi / 2) ** 2 * np.clip(1 - t / .50, 0, 1) ** 1.1
    put(x, y, 0, .5)
    put(x, filt(noise(.09), "low", 300) * np.exp(-T(int(.09 * SR)) / .02), .36, .9)  # a mouth, a door: shut
    save(f"b_wrong_{i + 1}", room(filt(x, "low", 780, 3), .12, "near", 0, .4), -18.0)


# ---------------------------------------------------------------- c: current
def piano(f, sec=1.8, v=1.0, bite=1.0):
    n = int(sec * SR)
    t = T(n)
    ix = bite * (1.5 * np.exp(-t / .10) + .35 * np.exp(-t / .7))
    x = np.sin(2 * np.pi * f * t + ix * np.sin(2 * np.pi * f * t))
    x += .16 * np.exp(-t / .05) * np.sin(2 * np.pi * f * 7.0 * t if f * 7 < 12000 else 0 * t)
    x *= np.exp(-t / (.36 * sec)) * (1 - .16 * (1 + np.sin(2 * np.pi * 5.6 * t - 1.2)) * np.clip(t / .3, 0, 1))
    return v * fade(x, .0012, .2 * sec)


def rise(f, sec, v=1.0, low=.35):
    """Current comes up: a tone that runs up to its note and stays a moment."""
    n = int((sec + .22) * SR)
    t = T(n)
    u = np.clip(t / sec, 0, 1)
    g = low + (1 - low) * u ** 1.7
    ph = 2 * np.pi * np.cumsum(f * g) / SR
    x = np.sin(ph) + .42 * np.sin(2 * ph) + .22 * np.sin(3 * ph) + .10 * np.sin(5 * ph)
    return v * fade(x * (.15 + .85 * u ** 1.4) * np.where(t < sec, 1, np.exp(-(t - sec) / .05)), .004, .05)


def c_right(i):
    up, low = notes(CLIMB[i][0]), notes(CLIMB[i][1])
    x = zeros(3.0)
    gap = .070 if len(up) < 4 else .056
    put(x, tick(2100, .34), 0)
    put(x, filt(clunk(.42, .5), "band", [140, 3200]), .002)
    put(x, rise(up[-1], .11 + .006 * i, .17), .004)
    land = .105
    for k, f in enumerate(up):
        put(x, piano(f, 2.0, .34 if k < len(up) - 1 else .52, .9 + .05 * i), land + (k - len(up) + 1) * gap if land + (k - len(up) + 1) * gap > 0 else .0)
    put(x, tick(3300, .13 + .01 * i), land)
    for k, f in enumerate(low):
        put(x, piano(f, 2.2, .16 + .008 * i, .6), land + .004 * k)
        put(x, swell(f, 2.0, .022 + .007 * i, .2), .06)
    for k in range(max(0, i - 2)):  # more lamps, each a little higher
        t0 = land + .055 + .05 * k
        put(x, tick(2600 + 260 * k, .11), t0)
        put(x, piano(notes("Bb5 D6 F6 G6 Bb6 D7")[k % 6], .8, .055), t0 + .006)
    save(f"c_right_{i + 1:02d}", room(x, .20 + .012 * i, "near", 0, 1.2), -14.6 + .28 * i)


def c_tenth():
    x = zeros(7.2)
    y = np.zeros((int(9 * SR), 2))
    seq = notes("Bb4 D5 F5 Bb5 D6 F6")
    for k, f in enumerate(seq):  # switch after switch, each lights a higher note
        t0 = .092 * k
        put(x, tick(1900 + 220 * k, .34), t0)
        put(x, filt(clunk(.40, .6), "band", [140, 3400]), t0)
        put(x, piano(f, 1.6, .36, 1.1), t0 + .012)
    put(x, rise(N["Bb5"], .55, .20, .22), .0)
    at = .092 * 6 + .01
    put(x, clunk(.9), at)
    put(x, tick(3400, .3), at)
    for k, f in enumerate(notes("Bb3 D4 F4 Bb4 D5 F5 Bb5 D6")):
        put(x, piano(f, 5.0 - .25 * k, .40 - .022 * k, 1.0), at + .008 * k)
    for k, f in enumerate(notes("Bb2 F3 Bb3 D4 F4")):  # the mains itself is in tune now
        put(x, swell(f, 6.2, .13 - .012 * k, .28), at - .05)
    r = np.random.default_rng(12)
    for k in range(22):  # the rest of the building
        t0 = at + .16 + .10 * k + r.uniform(-.02, .02)
        put(x, tick(r.uniform(2300, 4200), .12 * (1 - k / 26)), t0)
        put(x, piano(notes("Bb5 C6 D6 F6 G6 Bb6 D7")[r.integers(0, 7)], .9, .075 * (1 - k / 26)), t0 + .006)
    for f, t0, v in ((N["D5"], 2.25, .22), (N["F5"], 2.45, .22), (N["G5"], 2.65, .22), (N["Bb5"], 2.85, .28), (N["F6"], 3.25, .20), (N["D6"], 3.45, .24)):
        put(x, piano(f, 2.6, v, .8), t0)
    z = room(x, .40, "long", 0, 1.8)
    n = min(len(z), len(y))
    y[:n] += z[:n]
    save("c_tenth", y, -10.6)


def c_wrong(i):
    x = zeros(1.0)
    n = int(.60 * SR)
    t = T(n)
    f = (164.8, 155.6, 174.6)[i]
    fall = np.where(t < .10, 1.0, 2 ** (-(13 * np.clip((t - .10) / .34, 0, 1) ** 1.2) / 12))
    y = np.zeros(n)
    for m, v in ((1, 1), (1.0595, .8), (1.498 * .944, .35)):  # a half tone and a tritone against itself
        ph = 2 * np.pi * np.cumsum(f * m * fall) / SR
        y += v * np.tanh(2.2 * (np.sin(ph) + .35 * np.sin(2 * ph + .6)))
    y *= np.clip(t / .003, 0, 1) * np.where(t < .11, 1, np.clip(1 - (t - .11) / .36, 0, 1) ** .9) * np.where((t > .055) & (t < .078), .25, 1)  # it catches once, and dies
    put(x, y, .006, .42)
    put(x, tick(520, .34, .3), 0)
    put(x, filt(clunk(.35), "low", 500), .43)
    save(f"c_wrong_{i + 1}", room(filt(filt(x, "low", 900, 3), "high", 125, 3), .10, "near", 0, .35), -18.6)


for s in SETS:
    g = globals()
    for k in range(9):
        g[s + "_right"](k)
    g[s + "_tenth"]()
    for k in range(3):
        g[s + "_wrong"](k)
