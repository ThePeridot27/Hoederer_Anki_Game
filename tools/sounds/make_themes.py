"""Twenty-seven ways the empty halls could say yes and no, for the player's ear to choose from (test page: tools/preview/answers).
Nothing here is in the game until he has chosen.

    SAMPLES=/path/to/libraries python tools/sounds/make_themes.py OUT [theme,theme]

He asked for (27 Dec 2026): many more directions that belong to doors, reflections and a mind coming apart, darker ones too, and
none of them one tone beeping. So every right answer here has a figure of its own for each place in the row (1 to 9) in two
versions, the tenth in two, wrong in four; and each is made of several things that happen, most of them recorded ones.

What still holds from the first page: eyes closed, he knows at once. Right rises, opens and is in B flat; wrong falls, shuts and
grinds against itself. It has said so within 0.45 s, before the word begins. Wrong is short, and never louder than right.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from palette import ESC, IDX, MISC, S, SR, T, V, H, BED, THINGS, Mix, ah, bed, crush, cut, env, fade, filt, hz, inst, loud, m, noise, notes, opening, pick, r, save, seed, semis, small, speed, sweep, thud, tts, whisper  # noqa: E402

RPG, HIT, CAS, OGA = IDX + "rpg-audio/", IDX + "impact-sounds/", IDX + "casino-audio/", IDX + "oga-rpg-pack/RPG Sound Pack/"
STRUCK = V + "Idiophones/Struck Idiophones/"
# what the nine in a row play, twice over: quick notes up to where it lands; and what lies under it
FIG = ([("Bb4 F5", "Bb3 F4"), ("C5 G5", "C4 G4"), ("D5 F5 Bb5", "Bb3 D4 F4"), ("F5 Bb5 C6", "G3 D4 Bb4"), ("Bb4 D5 F5 Bb5", "Bb3 F4 D4 Bb4"),
        ("F5 Bb5 D6", "Bb3 F4 D4"), ("G5 C6 Eb6", "C4 G4 Eb4"), ("Bb5 D6 F6", "G3 D4 Bb4"), ("F5 A5 C6 F6", "F3 C4 A4 Eb4")],
       [("Bb4 D5", "Bb3 D4"), ("D5 F5", "Bb3 F4"), ("C5 Eb5 G5", "C4 G4 Eb4"), ("D5 F5 A5 Bb5", "G3 D4 Bb4"), ("F4 Bb4 D5 F5 Bb5", "Bb3 D4 F4"),
        ("G5 Bb5 C6", "Eb4 G4 Bb4"), ("Bb5 C6 D6", "Bb3 F4 D4"), ("C6 D6 Eb6", "C4 Eb4 G4"), ("Eb5 A5 C6 Eb6 F6", "F3 C4 A4")])
AFTER = (("F5", 0, 1), ("G5", .30, 1), ("Bb5", .60, 1.2), ("D6", .90, 1.2), ("Bb5", 1.50, 1.1))  # the last bars of a tune one half knows
THEMES = {}


def theme(key, group, name, right, wrong):
    def keep(c):
        THEMES[key] = dict(group=group, name=name, right=right, wrong=wrong, make=c)
        return c
    return keep


def fig(i, k, up=0):
    a, b = FIG[k][i]
    return notes(a, up), notes(b)


def gap(up):
    return .080 if len(up) < 4 else .062 if len(up) < 5 else .05


def steps(up, lo=0.0):
    g = gap(up)
    return [(lo + j * g, n, j == len(up) - 1) for j, n in enumerate(up)]


# ================================================================ doors and corridors
@theme("door", "Doors and corridors", "The right door", "A latch gives, a door swings open, and there is light in the room behind it. Every one in a row opens it wider.", "The handle rattles. Locked. Something shuts it from the other side.")
class Door:
    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.6)
        x.add(cut(RPG + "metalLatch.ogg", on=True, pitch=r(-2, 1)), 0, .34, -.2, .5)
        x.add(cut(RPG + pick("doorOpen_1.ogg", "doorOpen_2.ogg"), .10, .62, lp=5200, pitch=r(-1, 2)), .015, .42, -.25)
        x.add(cut(RPG + pick("creak1.ogg", "creak2.ogg", "creak3.ogg"), .08, .62, pitch=r(0, 4), hp=450), .06 + .1 * r(), .15 if i % 3 == k else .08, -.5)
        wide = .62 + .042 * i
        light = np.zeros(int(2.5 * SR))
        for t0, n, last in steps(up):
            H.put(light, inst("chime", n, 2.0 if last else 1.2, .55 if last else .40), t0 + .03)
            if last and i > 3:
                H.put(light, inst("vibes", n + 12, 1.2, .10 + .02 * i), t0 + .035)
        for n in low:
            H.put(light, inst("vibow", n, 1.9, .16 + .012 * i, .25, .05, .9), .05)
            H.put(light, bed(hz(n), 1.9, .05 + .006 * i, .2), .03)
        H.put(light, filt(noise(1.2), "band", [2500, 9000]) * env(int(1.2 * SR), .16, .30) * (.018 + .004 * i), .04)
        x.add(opening(light, .0, .20, 700, wide), 0, 1)
        return x.out(.24 + .015 * i)

    def tenth(k):
        x = Mix(6.5)
        for j in range(8):  # one after another, down both sides of the corridor
            t0 = .068 * j
            x.add(cut(RPG + pick("doorOpen_1.ogg", "doorOpen_2.ogg"), .12, .5, pitch=j * .7 - 2), t0, .40 - .02 * j, (-1) ** j * .75, .5 + .1 * j)
            x.add(inst("chime", notes("Bb4 D5 F5 G5 Bb5 D6 F6 Bb6")[j], 1.6, .34), t0 + .02, 1, (-1) ** j * .5)
        at = .54
        for j, n in enumerate(notes("Bb3 F4 Bb4 D5 F5 Bb5 D6" if k == 0 else "Bb3 F4 A4 D5 F5 C6 F6")):
            x.add(inst("chime", n, 4.5, .42 - .02 * j), at + .012 * j, 1, .12 * (j - 3))
            x.add(inst("vibow", n, 5.0, .16, .3, .08, 2.5), at)
            x.add(ah(n - 12 if n > 74 else n, 4.8, .10, "ah", 1, .1, 5, .12, 1.8), at)
        x.add(filt(noise(3.5), "band", [2500, 9000]) * env(int(3.5 * SR), .2, 1.0), at, .035)
        for n, t0, v in AFTER:
            x.add(inst("chime", n, 2.4, .22 * v), 2.25 + t0)
        return x.out(.42, "long", 1.8)

    def wrong(k):
        x = Mix(1.1)
        for j, t0 in enumerate((0, .062, .115)[:2 + k % 2]):
            x.add(cut(RPG + pick("metalLatch.ogg", "metalClick.ogg"), on=True, b=.12, pitch=-3 - 2 * j, lp=4200), t0, .55, .15)
        at = .13 + .03 * (k % 2)
        x.add(cut(RPG + ("doorClose_4.ogg", "doorClose_1.ogg", "doorClose_4.ogg", "doorClose_3.ogg")[k], pitch=-6, lp=1500, on=True), at, .9, .1)
        x.add(cut(ESC + "2-118624-A-*.wav", 0, .5, pitch=-1, lp=700, on=True), at, .8)
        x.add(thud(58, .09), at, .7)
        for n in (("Bb2", "B2", "E3"), ("A2", "Bb2", "Eb3"), ("Ab2", "A2", "D3"), ("B2", "C3", "Gb3"))[k]:  # what was sounding in there is shut away
            y = speed(inst("cbtrem", n, 1.2, .5, .1, .01, .3), np.linspace(1.0, .84, int(.62 * SR)))
            x.add(opening(y, at + .06, 0, 330), 0, .34)
        return x.out(.13, "near", .45)


@theme("lift", "Doors and corridors", "The lift", "A floor bell and a motor, one floor higher every time. Nobody else ever gets in.", "The cable groans, and the cabin drops.")
class Lift:
    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.6)
        x.add(H.clunk(.5), 0, .32, 0, .5)
        x.add(H.tick(1900 + 60 * i, .4), .005, .5)
        x.add(filt(sweep(hz(low[0]) * .62, hz(low[0]), .17, 1, .7, (1, .6, .4, .3, .2)), "low", 1800), .0, .30)
        x.add(filt(H.hum(1.6, hz(low[0]) / 2), "low", 1300) * env(int(1.6 * SR), .05, .5), .15, .10)
        ding, dong = up[-1], up[0]
        x.add(inst("vibhard", dong, 1.4, .42), .06, 1, -.1)
        x.add(inst("chime", dong, 1.4, .25), .06)
        for d, w in ((.17, 1), (.172, .5)):
            x.add(inst("vibhard" if w == 1 else "glock", ding + (0 if w == 1 else 12), 2.2, .58 * w), d, 1, .1)
        if len(up) > 3 or i > 5:
            x.add(inst("vibhard", up[1], 1.2, .30), .115)
        for j, n in enumerate(low):  # and the music they never switched off
            x.add(small(inst("fm", n + 12, 1.8, .5), 260, 3800), .19 + .055 * j, .13 + .012 * i, .5 - .2 * j)
        return x.out(.20 + .015 * i)

    def tenth(k):
        x = Mix(7)
        n = int(.62 * SR)
        x.add(filt(sweep(70, 233, .62, 1, .8, (1, .6, .4, .3, .2)), "low", 2200) * np.linspace(.3, 1, n), 0, .26)
        for j, nn in enumerate(notes("Bb4 C5 D5 F5 G5 Bb5" if k == 0 else "F4 Bb4 D5 F5 A5 C6")):  # floor after floor
            x.add(inst("vibhard", nn, 1.0, .36), .09 * j, 1, .3 * (-1) ** j)
            x.add(H.tick(1800 + 160 * j, .3), .09 * j, .6)
        x.add(H.clunk(.8), .56, .5)
        for t0, nn in ((.58, "D6"), (.74, "Bb5")):
            x.add(inst("vibhard", nn, 3.2, .60), t0)
            x.add(inst("chime", nn, 3.2, .35), t0)
        x.add(filt(noise(.75), "band", [500, 3200]) * np.sin(np.linspace(0, np.pi, int(.75 * SR))) ** 2, .70, .10)  # the doors
        chords = (("Eb4 G4 Bb4 D5", .92), ("F4 A4 C5 Eb5", 1.30), ("Bb3 F4 A4 D5", 1.68))
        for ch, t0 in chords:
            for j, nn in enumerate(notes(ch)):
                x.add(opening(inst("fm", nn, 3.0 if t0 > 1.5 else .5, .5), 0, .25, 900), t0 + .012 * j, .30, -.3 + .2 * j)
        for t0, nn in ((2.2, "F5"), (2.4, "G5"), (2.6, "Bb5"), (3.0, "A5"), (3.2, "F5"), (3.6, "D5")):
            x.add(inst("fm", nn, 1.6, .5), t0, .24)
            x.add(inst("vibes", nn, 1.6, .5), t0, .18)
        for j in range(12):
            x.add(filt(noise(.05), "high", 6000) * np.exp(-T(int(.05 * SR)) / .012), 1.68 + .2 * j, .05 * (1 + j % 2))
        return x.out(.30, "long", 1.6)

    def wrong(k):
        x = Mix(1.1)
        x.add(cut(MISC + "chain_grind.wav", .05 * k, .42 + .05 * k, pitch=-9 - k, lp=1500), 0, .42)
        n = int(.40 * SR)
        x.add(filt(sweep((196, 185, 207, 175)[k], 48, .40, 1, 1.5, (1, .7, .5, .35, .25, .2)), "low", 900) * np.linspace(1, .6, n), .01, .55)
        for j, nn in enumerate((("E4", "Eb4"), ("Eb4", "D4"), ("F4", "E4"), ("D4", "Db4"))[k]):  # the bell, hit by falling
            x.add(speed(inst("vibhard", nn, 1.2, .5), np.linspace(.92, .70, int(.45 * SR))), .02 + .03 * j, .42)
        at = .36
        x.add(cut(HIT + "impactMetal_heavy_*.ogg", pitch=-10, lp=1100, on=True), at, .8)
        x.add(thud(50, .12), at, .9)
        return x.out(.15, "near", .5)


@theme("tannoy", "Doors and corridors", "Announcement", "A loudspeaker at the far end wakes up and plays the chime for good news.", "The chime comes out backwards and sour, and the speaker howls and is cut off.")
class Tannoy:
    def pa(x, t0, y, v=1.0, pan=0.0):
        z = small(y, 420, 3400, 2.2)
        for d, g in ((0, 1), (.093, .30), (.19, .16), (.31, .09)):
            x.add(z, t0 + d, v * g, pan * (-1) ** int(d * 20))

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(3.0)
        n = int((.6 + .05 * i) * SR)
        x.add(filt(noise(n / SR), "band", [900, 4200])[:n] * env(n, .01, .2), 0, .035)
        x.add(small(H.tick(900, .8)), 0, .5)
        g = .098 if len(up) < 4 else .072
        for j, nn in enumerate(up):
            y = inst("chime", nn, 2.2, .5)
            y = y + .5 * inst("vibhard", nn, 2.2, .5)[:len(y)]
            Tannoy.pa(x, .015 + g * j, y, .50 if j < len(up) - 1 else .72, .2)
        for nn in low[:3]:
            Tannoy.pa(x, .02 + g * (len(up) - 1), inst("organ", nn, 1.6, .5, .3, .04, .8), .07 + .012 * i)
        if i > 5:  # the next speaker along has it too, a little late
            for j, nn in enumerate(up):
                x.add(small(inst("chime", nn, 1.6, .5), 500, 2200), .26 + g * j, .14, -.8, 2)
        return x.out(.34 + .015 * i, "long", 1.4)

    def tenth(k):
        x = Mix(7.5)
        x.add(small(H.tick(900, .8)), 0, .5)
        tune = notes("F4 Bb4 D5 F5 Bb5 D6" if k == 0 else "Bb4 F5 D5 G5 F5 Bb5")
        for s, (d, pan, v) in enumerate(((0, 0, 1), (.62, -.85, .34), (1.18, .85, .24), (1.75, -.5, .16))):  # all the way through the building
            for j, nn in enumerate(tune):
                y = inst("chime", nn, 3.4 if j == 5 else 1.6, .5)
                x.add(small(y, 420 + 60 * s, 3400 - 600 * s, 2.0), .015 + d + .092 * j, .62 * v, pan, 1 + s)
        for nn in notes("Bb3 F4 Bb4 D5 F5 Bb5"):
            x.add(inst("organ", nn, 4.6, .5, .3, .06, 2.4), .50, .16)
            x.add(inst("chime", nn + 12 if nn < 74 else nn, 3.5, .5), .49, .20)
        for n, t0, v in AFTER:
            x.add(small(inst("chime", n, 2.0, .5)), 2.4 + t0, .24 * v, .3)
        return x.out(.46, "long", 1.8)

    def wrong(k):
        x = Mix(1.2)
        a = (("E5", "Eb5", "Bb4"), ("Eb5", "D5", "A4"), ("F5", "E5", "B4"), ("D5", "Db5", "G4"))[k]
        for j, nn in enumerate(a):
            y = inst("chime", nn, 1.2, .5, detune=-.4 * j - 12)
            y = speed(y, np.linspace(1, .80 - .05 * j, int(.7 * SR)))
            x.add(small(y[::-1][-int(.16 * SR):] if j == 0 else y, 200, 1300, 3.2), .10 * j, .60, .1)
        howl = sweep((560, 520, 600, 540)[k], (330, 300, 350, 290)[k], .30, 1, .8, (1, .5, .4)) * np.linspace(.15, 1, int(.30 * SR)) ** 2
        x.add(small(howl, 200, 1500, 3), .20, .34)
        x.add(small(cut(HIT + "impactPlate_heavy_*.ogg", lp=1500, pitch=-7, on=True, b=.3), 200, 1500), .495, .75)
        return x.out(.16, "near", .4)


@theme("arcade", "Doors and corridors", "The arcade that is still on", "Everything in the mall is shut. One machine at the back lights up and is happy for you.", "The machine loses you a life, and its power sags.")
class Arcade:
    def pulse(f, sec, v=1.0, duty=.25, vib=0.0, bend=None):
        n = int(sec * SR)
        t = T(n)
        f = np.full(n, float(f)) if bend is None else f * bend
        ph = np.cumsum(f * (1 + vib * np.sin(2 * np.pi * 6.5 * t) * np.clip(t / .15 - .6, 0, 1))) / SR % 1
        return v * fade(filt(np.where(ph < duty, 1.0, -duty / (1 - duty)), "low", 7000, 1), .001, .012)

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.4)
        run = [n for n in up for _ in (0,)]
        while len(run) < 4 + i // 2:
            run.insert(0, run[0] - (5 if len(run) % 2 else 3) if run[0] > 66 else run[0] + 12)
        run = [n if (n - 10) % 12 in (0, 2, 4, 5, 7, 9, 11) else n - 1 for n in run[:-1]] + [up[-1]]
        g = .040
        for j, n in enumerate(run[:-1]):
            x.add(crush(Arcade.pulse(hz(n), g * 1.05, .4, .5 if j % 2 else .25), 5, 14700), g * j, .5, -.15)
        t0 = g * (len(run) - 1)
        n = int(1.0 * SR)
        for f, v, p in ((up[-1], .55, -.1), (up[-1] - 12, .22, .2), (up[0], .22, .3)):
            x.add(crush(Arcade.pulse(hz(f), 1.0, v, .25, .012) * env(n, .001, .16 + .015 * i, .08), 6, 14700), t0, .6, p)
        for j, nn in enumerate(low):
            tri = 2 * np.abs(2 * (np.arange(n) / SR * hz(nn - 12 if nn > 60 else nn) % 1) - 1) - 1
            x.add(crush(tri * env(n, .001, .22), 4, 11000), t0 + .02 * j, .16)
            x.add(bed(hz(nn), 1.8, .05 + .006 * i, .2), t0)
        x.add(cut(CAS + "chip-lay-*.ogg", on=True), 0, .18)
        return x.out(.30 + .012 * i, "long", 1.2)

    def tenth(k):
        x = Mix(6.5)
        seq = notes("Bb4 D5 F5 Bb5 D5 F5 Bb5 D6 F5 Bb5 D6 F6" if k == 0 else "F4 Bb4 C5 F5 Bb4 D5 F5 Bb5 D5 F5 Bb5 D6")
        for j, n in enumerate(seq):
            x.add(crush(Arcade.pulse(hz(n), .05, .45, (.125, .25, .5)[j % 3]), 5, 14700), .045 * j, .6, .4 * (-1) ** j)
        at = .045 * 12
        for j, n in enumerate(notes("Bb3 F4 Bb4 D5 F5 Bb5 D6")):
            N = int(3.0 * SR)
            x.add(crush(Arcade.pulse(hz(n), 3.0, .3, .25, .010) * env(N, .001, .8, .3), 6, 14700), at + .012 * j, .5, .2 * (j - 3))
            x.add(ah(n if n < 76 else n - 12, 3.5, .07, "ah", 1, .1, 4, .1, 1.3), at)
        for j in range(26):  # and all the other machines answer from the dark
            n = pick(*notes("Bb5 D6 F6 G6 Bb6 C6"))
            x.add(crush(Arcade.pulse(hz(n), .045, .3, .5), 4, 8000), at + .25 + .115 * j + r(-.03, .03), .20 * (1 - j / 30), r(-.95, .95), 3)
        for j in range(9):
            x.add(cut(CAS + "chips-collide-*.ogg", on=True), at + .1 + .09 * j, .16, r(-.6, .6))
        return x.out(.42, "long", 1.6)

    def wrong(k):
        x = Mix(1.1)
        base = (("E4", "Eb4", "B3"), ("Eb4", "D4", "Bb3"), ("F4", "E4", "C4"), ("D4", "Db4", "A3"))[k]
        for j, n in enumerate(base):
            x.add(crush(Arcade.pulse(hz(n), .075, .6, .5), 4, 6300), .072 * j, .55)
            x.add(crush(Arcade.pulse(hz(m(n) - 6), .075, .4, .5), 4, 6300), .072 * j, .4)
        n = int(.46 * SR)
        b = np.interp(np.arange(n), [0, .1 * SR, n], [1, .8, .22])
        y = Arcade.pulse(hz(m(base[2]) - 12), .46, .7, .5, 0, b) * np.where(np.sin(2 * np.pi * 17 * T(n)) > -.55, 1, .15) * np.linspace(1, .2, n)
        x.add(filt(crush(y, 4, 5200), "low", 1500), .21, .75)
        x.add(H.clunk(.6), .60, .35)
        return x.out(.15, "near", .4)


@theme("tubes", "Doors and corridors", "Tubes catching", "A row of fluorescent tubes flickers and catches, one after another, and their hum falls into tune.", "A tube bursts, and the hum goes sour and dies.")
class Tubes:
    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.6)
        lamps = len(up) + (1 if i > 4 else 0)
        for j in range(lamps):
            t0 = .066 * j
            n = up[min(j, len(up) - 1)]
            pan = -.6 + 1.2 * j / max(1, lamps - 1)
            for b in (0, .021, .034):
                x.add(cut(HIT + "impactGlass_light_*.ogg", on=True, b=.09, pitch=r(3, 7)), t0 + b, .30 if b else .42, pan, .6)
            N = int(1.7 * SR)
            f = hz(n)
            y = np.sin(2 * np.pi * f * T(N)) + .4 * np.sin(2 * np.pi * 2 * f * T(N) + 1) + .16 * np.sin(2 * np.pi * 3 * f * T(N))
            y *= 1 + .22 * np.sin(2 * np.pi * 100 * T(N))
            flick = np.where((T(N) < .05) & (np.sin(2 * np.pi * 60 * T(N)) < .1), .12, 1)
            x.add(y * flick * env(N, .002, .20 + .02 * i, .05), t0 + .034, .26 if j < lamps - 1 else .40, pan)
            x.add(inst("vibhard", n, 1.6, .3), t0 + .036, .7, pan)
        for nn in low:
            x.add(filt(H.hum(1.9, hz(nn), None, .3), "low", 2400) * env(int(1.9 * SR), .10, .45), .08, .060 + .006 * i)
        return x.out(.20 + .015 * i)

    def tenth(k):
        x = Mix(6.5)
        run = notes("Bb4 D5 F5 Bb5 D6 F6 Bb6 D7" if k == 0 else "F4 Bb4 C5 F5 Bb5 C6 F6 Bb6")
        for j, n in enumerate(run):  # the whole length of the corridor, away from you
            t0 = .066 * j
            for b in (0, .02):
                x.add(cut(HIT + "impactGlass_light_*.ogg", on=True, b=.09, pitch=r(3, 7)), t0 + b, .34, 0, 1 + .2 * j)
            x.add(H.clunk(.5), t0, .30 - .02 * j)
            x.add(inst("vibhard", n if n < 92 else n - 12, 2.0, .42), t0 + .03, .9, .5 * (-1) ** j)
        at = .55
        for j, n in enumerate(notes("Bb2 F3 Bb3 D4 F4 Bb4 D5 F5")):
            x.add(filt(H.hum(4.6, hz(n), None, .35), "low", 2600) * env(int(4.6 * SR), .08, 1.5), at, .11 - .008 * j, .15 * (j - 4))
            x.add(inst("vibow", n + 12, 4.4, .20, .3, .08, 2.2), at)
        for j in range(20):
            x.add(cut(HIT + "impactGlass_light_*.ogg", on=True, b=.08, pitch=r(4, 9)), at + .15 + .1 * j + r(-.03, .03), .14 * (1 - j / 24), r(-.9, .9), 2)
        for n, t0, v in AFTER:
            x.add(inst("vibhard", n, 2.2, .24 * v), 2.3 + t0)
        return x.out(.36, "long", 1.6)

    def wrong(k):
        x = Mix(1.0)
        x.add(cut(MISC + ("glass_break.wav", "glass_break3.wav", "glass_break5.wav", "glass_break2.wav")[k], 0, .4, pitch=-9, lp=2400, on=True), 0, .55)
        x.add(H.clunk(.8), 0, .4)
        N = int(.56 * SR)
        for f, v in (((116, 1), (123, .8), (165, .4)), ((110, 1), (116, .8), (156, .4)), ((123, 1), (131, .8), (174, .4)), ((104, 1), (110, .8), (147, .4)))[k]:
            c = np.interp(np.arange(N), [0, .10 * SR, N], [1, .97, .45])
            y = np.tanh(1.8 * filt(H.hum(.56, 2 * f, c, 1.2), "low", 1500)) * np.linspace(1, 0, N) ** .8
            x.add(y * np.where((T(N) > .06) & (T(N) < .10), .1, 1) * np.where((T(N) > .17) & (T(N) < .20), .2, 1), .015, .40 * v)
        for j in range(3):
            x.add(cut(HIT + "impactGlass_medium_*.ogg", on=True, b=.12, pitch=-5, lp=3000), .2 + .09 * j + r(0, .03), .14, r(-.5, .5))
        return x.out(.12, "near", .4)


# ================================================================ water and glass
@theme("glasses", "Water and glass", "A wet finger", "Wine glasses, stroked until they sing. Real ones. More of them join with every one in a row.", "The finger slips, squeals, and the glass cracks.")
class Glasses:
    def right(i, k):
        up, low = fig(i, k)
        x = Mix(3.0)
        for t0, n, last in steps(up):
            x.add(cut(HIT + "impactGlass_light_*.ogg", on=True, b=.1, pitch=r(2, 6)), t0, .13, r(-.4, .4))
            x.add(inst("glock", n if n > 76 else n + 12, .7, .16 if last else .12), t0)
            y = inst("wine", n, 2.4 if last else 1.3, .5, r(.8, 1.6), .035, 1.1 if last else .6)
            x.add(y * env(len(y), .035, .9 if last else .35), t0, .95 if last else .60, -.4 + .25 * (n % 4))
        land = steps(up)[-1][0]
        for j, n in enumerate(low[:2 + i // 3]):
            y = inst("wine", n + 12, 2.4, .5, r(.8, 1.8), .09, 1.2)
            x.add(y * env(len(y), .09, .8), max(0, land - .03), .18 + .018 * i, .5 - .35 * j)
            x.add(bed(hz(n), 2.2, .07 + .006 * i, .2), max(0, land - .05))
        return x.out(.26 + .018 * i, "long", 1.3)

    def tenth(k):
        x = Mix(7.5)
        for j, n in enumerate(notes("Bb4 D5 F5 Bb5 D6 F6" if k == 0 else "F4 C5 F5 A5 C6 F6")):
            x.add(inst("glock", n + 12 if n < 80 else n, 1.0, .22), .08 * j, 1, .4 * (-1) ** j)
            y = inst("wine", n, 5.8, .5, .8 + .2 * j, .05, 3.0)
            x.add(y * env(len(y), .05, 2.6), .08 * j, .75, .5 * (-1) ** j)
        for j, n in enumerate(notes("Bb3 F4 Bb4 D5 Bb5 F6")):
            y = inst("wine", n, 6.0, .5, 1.2, .12, 3.2)
            x.add(y * env(len(y), .12, 2.8), .46, .40 - .03 * j, .3 * (-1) ** j)
        for n in notes("Bb2 F3 Bb3"):
            x.add(bed(hz(n), 5.8, .16, .2), .42)
        for j in range(14):
            x.add(inst("glock", pick(*notes("Bb6 D7 F6 C7 G6")), .7, .07 * (1 - j / 18)), .7 + .11 * j, 1, r(-.8, .8))
        for n, t0, v in AFTER:
            y = inst("wine", n, 2.0, .5, 1, .04, 1)
            x.add(y * env(len(y), .04, .7), 2.4 + t0, .36 * v)
        return x.out(.46, "long", 1.8)

    def wrong(k):
        x = Mix(1.1)
        for n, v in (((66, 1), (67, .8), (60, .5)), ((64, 1), (65, .8), (58, .5)), ((67, 1), (68, .8), (61, .5)), ((63, 1), (64, .8), (57, .5)))[k]:
            y = speed(inst("wine", n, 1.4, .6, .9, .006, .2), np.interp(np.arange(int(.42 * SR)), [0, .08 * SR, .42 * SR], [1.0, .97, .58]))
            x.add(filt(np.tanh(2.6 * y), "low", 1700) * np.linspace(1, .3, len(y)), .0, .55 * v)
        at = (.20, .23, .19, .22)[k]
        x.add(cut(HIT + "impactGlass_heavy_*.ogg", on=True, pitch=-9, lp=2600), at, .75)
        x.add(cut(MISC + pick("glass_break4.wav", "glass_break7.wav"), 0, .35, pitch=-12, lp=1900, on=True), at, .5)
        x.add(thud(64, .06), at, .6)
        return x.out(.13, "near", .4)


@theme("mirror", "Water and glass", "The other side", "A note breathes in backwards on one side of the glass and answers forwards on yours.", "Your note goes into the glass and doesn’t come out.")
class Mirror:
    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.8)
        who = ("harp", "knight")[k]
        land = .20 if len(up) < 4 else .22
        for j, n in enumerate(up):  # all of them run backwards into the moment
            y = inst(who, n, land + .02 * j, .7)[::-1]
            y *= np.linspace(0, 1, len(y)) ** 1.6
            x.add(y, max(0, land - len(y) / SR), .72, -.8, .6)
        for j, n in enumerate(up[::-1] if k else up):
            top = n == up[-1]
            x.add(inst(who, n, 2.3, .8 if top else .40), land + .022 * j, .85, .55)
            if top:
                x.add(inst("vibes", n, 2.2, .35), land, 1, .4)
        for n in low:
            pad = inst("vibow", n, 2.4, .5, .3, .02, 1.0)
            b = pad[:int(land * SR)][::-1] * np.linspace(0, 1, int(land * SR))
            x.add(b, 0, .22, -.6)
            x.add(pad * env(len(pad), .01, .7), land, .22 + .016 * i, .4)
        air = filt(noise(land), "band", [1200, 7500]) * np.linspace(0, 1, int(land * SR)) ** 3
        x.move(air, 0, .12 + .006 * i, -.9, .3)
        return x.out(.28 + .015 * i, "long", 1.3)

    def tenth(k):
        x = Mix(7.5)
        ch = notes("Bb3 F4 Bb4 D5 F5 Bb5 D6" if k == 0 else "Bb3 D4 A4 C5 F5 A5 D6")
        land = .46
        for j, n in enumerate(ch):
            for who, v in (("harp", .5), ("knight", .35)):
                y = inst(who, n, land + .02, v)[::-1] * np.linspace(0, 1, int((land + .02) * SR)) ** 1.8
                x.add(y, 0, .55, -.9 + .1 * j, .8)
                x.add(inst(who, n, 5.0, v), land + .02 * j, .85, .7 - .15 * j)
            y = inst("vibow", n, 5.6, .5, .3, .04, 3)
            x.add(y * env(len(y), .04, 2.2), land, .20)
            x.add(ah(n if n < 76 else n - 12, 5.2, .10, "ah", 0, .1, 5, .06, 2.0), land)
        x.move(filt(noise(land), "band", [1200, 8000]) * np.linspace(0, 1, int(land * SR)) ** 3, 0, .16, -.9, .6)
        for q in (2.35, 3.55):  # and again, from in there: the same thing the other way round
            for n, t0, v in AFTER[:4]:
                y = inst("harp", n, .55, .6)
                x.add(y[::-1] * np.linspace(0, 1, len(y)), q + .24 * (3 - t0 / .3) , .20 * v * (1 if q < 3 else .6), -.85, 1.5)
        return x.out(.48, "long", 1.8)

    def wrong(k):
        x = Mix(1.0)
        ch = (("Bb3", "B3", "E3"), ("A3", "Bb3", "Eb3"), ("C4", "Db4", "Gb3"), ("Ab3", "A3", "D3"))[k]
        for j, n in enumerate(ch):
            y = inst("knight", n, 1.0, .8)
            hit = y[:int(.13 * SR)]
            back = speed(y[int(.05 * SR):int(.42 * SR)], np.linspace(1, .72, int(.40 * SR)))[::-1]
            back *= np.linspace(.1, 1, len(back)) ** 1.4
            x.add(filt(fade(hit, .001, .03), "low", 1500), 0, .60, .4)
            x.move(filt(np.tanh(1.6 * back), "low", 1200), .11, .62, .4, -.9)
        end = .11 + .37
        x.add(thud(56, .05), end, .9, -.7)
        x.add(cut(RPG + "bookClose.ogg", pitch=-8, lp=900, on=True), end, .7, -.7)
        return x.out(.10, "near", .3)


@theme("pool", "Water and glass", "The flooded hall", "Drops falling in tune into very still water, in a tiled room.", "Something heavy goes under, and the water closes over it.")
class Pool:
    def drop(n, sec=.5, v=1.0, bend=.55):
        t = T(int(sec * SR))
        f = hz(n) * (1 + bend * .10 * (np.exp(np.clip(t, 0, .05) / .05 * 1.3) - 1)) / (1 + bend * .27)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), .004, .055) + .25 * np.sin(2 * np.pi * np.cumsum(2.02 * f) / SR) * env(len(t), .003, .02)
        return v * fade(x, .001, .05)

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.6)
        for t0, n, last in steps(up):
            pan = r(-.6, .6)
            x.add(cut(ESC + "4-188293-B-*.wav", .78, .86, pitch=(n - 84) * .8, hp=500), t0, .22, pan, 1.6)
            x.add(Pool.drop(n, .5, .80 if last else .62), t0, .9, pan, 1.8)
            x.add(inst("marimba", n, 1.2, .26 if last else .18), t0 + .004, .8, pan, 1.4)
            if last:
                x.add(inst("vibes", n, 2.0, .16 + .01 * i), t0 + .01, 1, pan * .5, 1.4)
        land = steps(up)[-1][0]
        for j in range(1 + i // 2):  # and small ones after it
            x.add(Pool.drop(pick(*up) + 12 * (i > 4), .3, .24), land + .10 + .07 * j + r(0, .03), 1, r(-.9, .9), 2.5)
        for n in low:
            x.add(bed(hz(n), 2.1, .055 + .006 * i, .25), land - .02)
            x.add(inst("vibow", n, 1.8, .10 + .01 * i, .3, .08, .9), land)
        return x.out(.36 + .02 * i, "long", 1.5)

    def tenth(k):
        x = Mix(7.0)
        for j, n in enumerate(notes("Bb4 D5 F5 Bb5 C6 D6 F6 Bb6" if k == 0 else "D5 F5 Bb5 D5 F5 Bb5 D6 F6")):
            x.add(Pool.drop(n, .5, .50), .062 * j, .9, .6 * (-1) ** j, 1.6)
            x.add(inst("marimba", n, 1.2, .40), .062 * j, .9, .6 * (-1) ** j, 1.4)
        at = .50
        x.add(cut(ESC + "3-164594-A-*.wav", .09, .57, hp=700), at, .16)
        for j, n in enumerate(notes("Bb3 F4 Bb4 D5 F5 Bb5 D6")):
            x.add(inst("vibes", n, 4.6, .42 - .03 * j), at + .014 * j, 1, .2 * (j - 3))
            y = inst("vibow", n, 5.4, .5, .3, .08, 3)
            x.add(y * env(len(y), .08, 2.0), at, .18)
            x.add(bed(hz(n), 5.2, .06, .22), at)
        for j in range(34):  # it rains a little, in tune
            x.add(Pool.drop(pick(*notes("Bb5 C6 D6 F6 G6 Bb6")), .3, .16 * (1 - j / 40)), at + .2 + .10 * j + r(-.04, .04), 1, r(-.95, .95), 2.2)
        return x.out(.56, "long", 2.0)

    def wrong(k):
        x = Mix(1.3)
        x.add(cut(ESC + ("3-164592-A-*.wav", "3-164594-A-*.wav", "3-164595-A-*.wav", "3-164592-A-*.wav")[k], 0, .5, pitch=-9, lp=1500, on=True), 0, .75)
        x.add(cut(ESC + "4-174797-A-*.wav", .87, 1.5, pitch=-7, lp=1000, on=True), 0, .7)
        for a, b, v in (((330, 92, 1), (350, 97, .7)), ((310, 82, 1), (330, 88, .7)), ((294, 87, 1), (311, 92, .7)), ((350, 98, 1), (370, 104, .7)))[k]:
            x.add(sweep(a, b, .44, 1, .55, (1, .35, .12), .19), .03, .50 * v)  # down it goes
        x.add(thud(52, .11), .01, .8)
        x.add(cut(MISC + ("bubbles.wav", "bubbles2.wav", "bubbles4.wav", "bubbles.wav")[k], .3 + .3 * k, .95 + .3 * k, pitch=-7, lp=900), .24, .34, r(-.3, .3))
        return x.out(.18, "near", .5)


@theme("ice", "Water and glass", "Under the ice", "A frozen lake sings when you walk on it. These are its notes, and they carry for miles.", "A crack runs from one side to the other, and something gives underneath.")
class Ice:
    def pew(n, sec=.5, v=1.0, up=30):
        """What ice does to a knock: the high part of it arrives first."""
        t = T(int(sec * SR))
        f = hz(n) * (1 + 7.0 * np.exp(-t / .010) + 1.4 * np.exp(-t / up * 1000))
        return v * fade(np.sin(2 * np.pi * np.cumsum(np.minimum(f, 12000)) / SR) * env(len(t), .001, .12), .0008, .05)

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(3.0)
        for t0, n, last in steps(up):
            pan = -.7 + 1.4 * (t0 / .32)
            x.add(Ice.pew(n, .6, .46 if last else .34), t0, .9, pan, 2.0)
            x.add(inst("glock", n if n > 76 else n + 12, 1.4, .24 if last else .14), t0 + .012, 1, pan, 1.6)
            x.add(inst("psalbow", n, 2.0 if last else .5, .30 if last else .14, .25, .03, 1.0), t0 + .01, 1, pan * .5, 1.6)
        land = steps(up)[-1][0]
        for n in low:
            y = inst("psalbow", n + 12, 2.4, .5, .4, .10, 1.2)
            x.add(y * env(len(y), .10, .7), land - .02, .13 + .012 * i, r(-.6, .6), 1.6)
            x.add(bed(hz(n), 2.3, .07 + .006 * i, .22), land - .03)
        x.add(filt(noise(1.8), "band", [3000, 9500]) * env(int(1.8 * SR), .25, .4), .02, .012 + .002 * i)
        return x.out(.42 + .02 * i, "long", 1.6)

    def tenth(k):
        x = Mix(8)
        for j, n in enumerate(notes("Bb4 F5 Bb5 D6 F6 Bb6" if k == 0 else "F4 C5 F5 Bb5 C6 F6")):
            x.add(Ice.pew(n, .8, .50), .078 * j, .9, -.8 + .32 * j, 2.4)
            x.add(inst("glock", n if n > 76 else n + 12, 1.8, .30), .078 * j + .01, 1, -.8 + .32 * j, 1.8)
        at = .47
        for j, n in enumerate(notes("Bb3 F4 Bb4 D5 F5 Bb5 D6")):
            y = inst("psalbow", n if n > 69 else n + 12, 6.0, .5, .3, .12, 3)
            x.add(y * env(len(y), .12, 2.2), at, .26 - .02 * j, .25 * (j - 3), 1.6)
            x.add(bed(hz(n), 6.0, .09, .2), at)
        for j, t0 in enumerate((.9, 1.35, 1.6, 2.3, 2.9, 3.7)):  # far out on the lake
            x.add(Ice.pew(pick(*notes("Bb5 F5 D6 C6")), .9, .22 - .02 * j, 60), at + t0 - .4, 1, r(-.95, .95), 4)
        for n, t0, v in AFTER:
            x.add(inst("glock", m(n) + 12, 2.0, .15 * v), 2.4 + t0)
        return x.out(.62, "long", 2.2)

    def wrong(k):
        x = Mix(1.2)
        ts = np.sort(np.array([0, .045, .075, .12, .15, .20, .24]) + H.rng.uniform(0, .012, 7))
        for j, t0 in enumerate(ts):  # it runs across
            x.add(cut(HIT + pick("impactMining_*.ogg", "impactGlass_heavy_*.ogg", "impactPlank_medium_*.ogg"), on=True, b=.14, pitch=-7 - .6 * j, lp=3400 - 300 * j), t0, .70 - .05 * j, (-.9 + .28 * j) * (-1) ** k)
        t = T(int(.55 * SR))
        for f0, v in (((98, 1), (104, .7)), ((92, 1), (98, .7)), ((104, 1), (110, .7)), ((87, 1), (92, .7)))[k]:
            f = f0 * (1 + 5.5 * np.exp(-t / .035) + .9 * np.exp(-t / .12))
            x.add(np.tanh(1.6 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * env(len(t), .001, .16), .02, .42 * v, 0, 1.2)
        x.add(thud(46, .14), .24, .95)
        return x.out(.22, "near", .55)


@theme("unbroken", "Water and glass", "Unbroken", "Broken glass flies back together, and rings because it is whole.", "It breaks, dully, the wrong way round.")
class Unbroken:
    SHARDS = ("glass_break.wav", "glass_break2.wav", "glass_break3.wav", "glass_break4.wav", "glass_break5.wav", "glass_break6.wav", "glass_break7.wav", "glass_break8.wav")

    def back(sec, which, pitch=0, v=1.0):
        y = cut(MISC + which, 0, sec + .02, pitch=pitch, hp=1200, on=True)[:int(sec * SR)][::-1]
        return v * fade(y * np.linspace(0, 1, len(y)) ** 1.3, .004, .002)

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.8)
        land = .17
        x.move(Unbroken.back(land, Unbroken.SHARDS[(i + 4 * k) % 8], r(-2, 2)), 0, .34, -.8, 0, .6)
        x.move(Unbroken.back(land, Unbroken.SHARDS[(i + 3 + k) % 8], r(-4, 0)), 0, .26, .8, 0, .6)
        for j in range(3):
            x.add(cut(HIT + "impactGlass_medium_*.ogg", on=True, b=.06, pitch=2 * j), .045 * j + .02, .14, r(-.7, .7))
        for j, n in enumerate(up):
            t0 = land + (j - len(up) + 1) * .045
            x.add(inst("chime", n, 2.4 if n == up[-1] else 1.2, .66 if n == up[-1] else .36), t0, .9, .1 * j)
        x.add(inst("glock", up[-1] if up[-1] > 78 else up[-1] + 12, 1.6, .30), land)
        x.add(cut(HIT + "impactGlass_light_*.ogg", on=True, pitch=1), land, .28)
        for n in low:
            y = inst("wine", n + 12, 2.2, .5, 1.0, .05, 1.0)
            x.add(y * env(len(y), .05, .6), land, .13 + .012 * i, r(-.5, .5))
            x.add(H.key(hz(n), 1.9, .13, 1, .008), land)
        return x.out(.24 + .015 * i, "near", 1.3)

    def tenth(k):
        x = Mix(6.8)
        land = .48
        for j in range(6):
            s = land - .05 * (j % 3)
            x.move(Unbroken.back(s, Unbroken.SHARDS[(j + 2 * k) % 8], r(-7, 2)), land - s, .30, .95 * (-1) ** j, 0, .6)
        for j in range(16):
            x.add(cut(HIT + "impactGlass_*_*.ogg", on=True, b=.06, pitch=j * .7), .028 * j, .06 + .014 * j, r(-.9, .9) * (1 - j / 16))
        for j, n in enumerate(notes("Bb3 F4 Bb4 D5 F5 Bb5 D6 F6" if k == 0 else "Bb3 F4 C5 D5 F5 C6 F6 Bb6")):
            x.add(inst("chime", n, 5.0, .56 - .03 * j), land + .008 * j, .9, .2 * (j - 4))
            y = inst("wine", max(n, 70), 5.4, .5, 1.0, .06, 3)
            x.add(y * env(len(y), .06, 2.0), land, .13)
        for n in notes("Bb2 F3 Bb3 D4"):
            x.add(H.key(hz(n), 4.4, .34, 1, .008), land)
        for n, t0, v in AFTER:
            x.add(inst("glock", m(n) + 12, 2.2, .20 * v), 2.3 + t0)
        return x.out(.40, "long", 1.7)

    def wrong(k):
        x = Mix(1.1)
        for n, v in ((("Bb3", 1), ("B3", .7)), (("A3", 1), ("Bb3", .7)), (("B3", 1), ("C4", .7)), (("Ab3", 1), ("A3", .7)))[k]:
            x.add(filt(speed(inst("chime", n, 1.0, .7), np.linspace(1, .82, int(.5 * SR))), "low", 1400) * env(int(.5 * SR), .001, .11), 0, .8 * v)
        at = .07
        x.add(cut(MISC + Unbroken.SHARDS[2 * k], 0, .6, pitch=-15, lp=1150, on=True), at, .95)
        x.add(cut(HIT + "impactGlass_heavy_*.ogg", on=True, pitch=-14, lp=1000), at, .6)
        x.add(thud(60, .08), at, .8)
        for j in range(4):
            x.add(cut(HIT + "impactGlass_medium_*.ogg", on=True, b=.12, pitch=-8 - j, lp=2200), at + .13 + .075 * j + r(0, .03), .24 - .03 * j, r(-.7, .7))
        return x.out(.12, "near", .4)


# ================================================================ old things that still work
@theme("musicbox", "Old things that still work", "The music box", "A comb and a drum. Your row of right answers turns the handle: it’s one tune, and you hear it grow.", "The comb catches, three teeth snap at once, and the spring runs down.")
class MusicBox:
    TUNE = ("F5 D5 F5", "G5 Eb5 G5", "F5 Bb5 A5 Bb5", "D5 F5 Bb5 C6", "Bb5 F5 D6 Bb5", "C6 A5 F6", "Eb6 C6 G6", "D6 Bb5 F6 D6", "C6 Eb6 F6 A6")
    ALT = ("D5 Bb4 F5", "Eb5 C5 G5", "D5 F5 Bb5", "F5 A5 C6 Bb5", "D5 F5 D6 F6", "A5 C6 F6 C6", "G5 C6 Eb6 G6", "F5 Bb5 D6 F6", "F5 A5 Eb6 F6")

    def tine(n, sec=1.6, v=1.0):
        a = inst("kalimba", n - 12, sec, .5)
        b = inst("glock", n if n > 78 else n + 12, sec, .34)
        k = min(len(a), len(b))
        y = a[:k] + b[:k] * np.exp(-T(k) / (.35 * sec))
        c = cut(HIT + "impactTin_medium_*.ogg", on=True, b=.02, hp=3000) if r() < .5 else fade(filt(noise(.006), "band", [3000, 9000]), .0002, .003)
        y[:len(c)] += .08 * loud(c)
        return v * y

    def right(i, k):
        run = notes((MusicBox.TUNE, MusicBox.ALT)[k][i])
        low = fig(i, k)[1]
        x = Mix(2.8)
        g = .092 if len(run) < 4 else .074
        for j, n in enumerate(run):
            last = j == len(run) - 1
            x.add(MusicBox.tine(n, 2.2 if last else 1.4, .75 if last else .50), g * j, .9, -.25 + .15 * j)
            x.add(H.tick(3600, .3), g * j + .03, .10, .3)  # the pins of the drum
        for j, n in enumerate(low[:2 + i // 4]):
            x.add(MusicBox.tine(n + 12, 1.8, .26), g * (j + (len(run) - 2)), .9, .3)
            x.add(bed(hz(n), 1.9, .035 + .006 * i, .2), g * (len(run) - 1))
        return x.out(.18 + .018 * i, "near", 1.2)

    def tenth(k):
        x = Mix(8)
        q = .105
        tune = ("F5 D5 F5 Bb5 D6 F6" if k == 0 else "D5 F5 Bb5 A5 C6 F6").split()
        for j, n in enumerate(notes(" ".join(tune))):
            x.add(MusicBox.tine(n, 2.4, .60), q * j * .82, .9, -.4 + .15 * j)
        at = q * .82 * 5
        for j, n in enumerate(notes("Bb3 F4 Bb4 D5 F5 Bb5")):
            x.add(MusicBox.tine(n + 12, 4.0, .42), at + .02 * j, .9, .5 - .2 * j)
            x.add(inst("vibes", n, 4.6, .16), at)
            x.add(ah(n if n < 76 else n - 12, 5.0, .06, "oh", 0, .1, 5, .3, 2.0), at)
        rest = "D6 C6 Bb5 F5 G5 Bb5 D6 C6 F6 D6 Bb5 Bb6" if k == 0 else "F6 Eb6 D6 Bb5 C6 A5 Bb5 D6 F5 G5 A5 Bb5"
        for j, n in enumerate(notes(rest)):  # the whole verse, slowing down as the spring does
            t0 = 2.2 + .185 * j + .010 * j * j
            x.add(MusicBox.tine(n, 2.0, .30), t0, .9, .3 * np.sin(j))
            if j % 3 == 0:
                x.add(MusicBox.tine(notes("Bb4 F4 Eb4 F4")[j // 3] + 12, 1.8, .15), t0)
        for j in range(30):
            x.add(H.tick(3600, .3), .6 + .13 * j + .0012 * j * j, .035, .4)
        return x.out(.32, "long", 1.6)

    def wrong(k):
        x = Mix(1.2)
        for j, n in enumerate((("E5", "F5", "Gb5"), ("Eb5", "E5", "F5"), ("F5", "Gb5", "G5"), ("D5", "Eb5", "E5"))[k]):
            y = inst("kalimba", m(n) - 24, .9, .8)
            x.add(np.tanh(1.7 * y), .012 * j, .52, .2 * (j - 1))
        x.add(cut(STRUCK + pick("Ratchet/Ratchet1_Crank_rr1_Mid.wav", "Ratchet/Ratchet2_Crank_v1_rr1_Mid.wav"), 0, .30, pitch=-10, lp=1900, on=True), .04, .42)
        run = speed(inst("kalimba", (46, 45, 47, 44)[k], 1.4, .8), np.interp(np.arange(int(.55 * SR)), [0, .55 * SR], [1.0, .42]))
        x.add(filt(run, "low", 1100), .10, .85)
        x.add(filt(speed(inst("kalimba", (47, 46, 48, 45)[k], 1.4, .8), np.interp(np.arange(int(.55 * SR)), [0, .55 * SR], [1.0, .44])), "low", 1100), .11, .6)
        x.add(cut(RPG + "bookClose.ogg", pitch=-6, lp=800, on=True), .56, .6)
        return x.out(.11, "near", .4)


@theme("clock", "Old things that still work", "The clock starts again", "Two ticks and it strikes. Every one in a row is a later hour.", "The teeth slip, the ticking stumbles, and stops.")
class Clock:
    TICKS = ((ESC + "2-141584-A-*.wav", .48, .54), (ESC + "5-208624-A-*.wav", .24, .36), (ESC + "5-208624-A-*.wav", .85, .96))

    def tick(j=0, pitch=0, lp=None):
        f, a, b = Clock.TICKS[j % 3]
        return cut(f, a, b, pitch=pitch, hp=300, lp=lp)

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(3.2)
        x.add(Clock.tick(1), 0, .30, -.3)
        x.add(Clock.tick(2, 2), .07, .26, .3)
        for t0, n, last in steps(up, .015):
            x.add(inst("tubular", n - 12 if n > 76 else n, 2.4 if last else 1.5, .52 if last else .34), t0, .8, .1)
            x.add(inst("chime", n, 1.6, .34 if last else .2), t0)
            if last:
                x.add(inst("glock", n if n > 78 else n + 12, 1.1, .16), t0)
        for j, n in enumerate(low[:2]):
            x.add(inst("tubular", n if n > 58 else n + 12, 2.4, .17 + .012 * i), steps(up)[-1][0] + .02, .8, -.2)
            x.add(H.key(hz(n), 2.0, .12), steps(up)[-1][0])
        for j in range(2 + i // 2):  # it goes
            x.add(Clock.tick(1 + j % 2, j % 2), .42 + .22 * j, .16, .4 * (-1) ** j)
        return x.out(.24 + .02 * i, "long", 1.4)

    def tenth(k):
        x = Mix(8)
        for j in range(8):
            x.add(Clock.tick(j, j), .065 * j, .30 + .02 * j, .5 * (-1) ** j)
        seq = notes("F5 D5 F5 Bb4 D5 F5 Bb5" if k == 0 else "Bb4 C5 D5 F5 C5 D5 Bb5")
        for j, n in enumerate(seq):
            x.add(inst("tubular", n if n < 77 else n - 12, 3.0, .42), .082 * j, .8, .2 * (-1) ** j)
            x.add(inst("chime", n, 2.0, .30), .082 * j)
        at = .55
        for j, n in enumerate(notes("Bb3 F4 Bb4 D5 F5 Bb5 D6")):
            x.add(inst("tubular", n if 58 < n < 77 else n + (12 if n < 59 else -12), 5.5, .30), at + .02 * j, .8, .2 * (j - 3))
            x.add(inst("chime", n, 4.5, .28), at + .02 * j)
            x.add(bed(hz(n), 5.5, .06, .2), at)
        # and every clock in the house has heard it
        x.add(small(cut(ESC + "3-170383-A-*.wav", .75, 1.6, pitch=1.0), 300, 3000), 2.25, .20, -.8, 3)
        for j in range(5):
            x.add(inst("glock", notes("F6 D6")[j % 2] + 12, 1.2, .10), 2.5 + .34 * j, 1, .8, 2)
            x.add(inst("tubular", "Bb4", 3.0, .22 - .03 * j), 2.35 + .62 * j, .8, -.2, 2)
        for j in range(16):
            x.add(Clock.tick(j), .9 + .25 * j, .08, .3 * (-1) ** j)
        return x.out(.46, "long", 1.8)

    def wrong(k):
        x = Mix(1.2)
        x.add(Clock.tick(1, -8, 1300), 0, .6, -.2)
        x.add(cut(STRUCK + ("Ratchet/Ratchet1_Crank_rr1_Mid.wav", "Ratchet/Ratchet2_Crank_v1_rr1_Mid.wav", "Ratchet/Ratchet1_Crank_rr3_Mid.wav", "Ratchet/Ratchet2_Crank_v1_rr2_Mid.wav")[k], 0, .26, pitch=-14, lp=800, on=True), .035, .26)
        for a, v in (((("E4", 1), ("F4", .8))), ((("Eb4", 1), ("E4", .8))), ((("Gb4", 1), ("G4", .8))), ((("D4", 1), ("Eb4", .8))))[k]:
            x.add(filt(speed(inst("tubular", m(a) + 12, 1.5, .8), np.linspace(.44, .30, int(.5 * SR))), "low", 900) * env(int(.5 * SR), .001, .15), .06, .75 * v)
        x.add(Clock.tick(2, -7, 1700), .27, .6, .2)
        x.add(Clock.tick(1, -10, 1200), .47, .55, -.1)
        x.add(thud(70, .06), .47, .7)
        return x.out(.13, "near", .4)


@theme("piano", "Old things that still work", "The piano two rooms away", "Somebody plays you an answer through the wall. The longer your row, the nearer the piano is.", "Both fists on the low keys, and the lid comes down.")
class Piano:
    def right(i, k):
        up, low = fig(i, k)
        x = Mix(3.0)
        far = 1 - i / 9
        y = np.zeros(int(2.9 * SR))
        for t0, n, last in steps(up):
            H.put(y, inst("knight", n, 2.4 if last else 1.3, .66 if last else .44), t0 + r(0, .006))
            if last and i > 2:
                H.put(y, inst("knight", n - 12, 2.2, .34), t0 + r(0, .008))
        land = steps(up)[-1][0]
        for j, n in enumerate(low):
            H.put(y, inst("knight", n - (12 if j == 0 else 0), 2.4, .30 + .012 * i), land + .010 * j + r(0, .008))
        y = filt(y, "low", 1500 + 7500 * (1 - far) ** 1.2, 2) + .25 * far * filt(y, "band", [1500, 3800])
        x.add(y, .0, 1, -.5 * far)
        x.add(cut(RPG + "footstep0%d.ogg" % (i % 9), lp=700, on=True), 0, .10, -.5)
        return x.out(.60 * far + .22, "long" if far > .4 else "near", 1.4)

    def tenth(k):
        x = Mix(7.5)
        for j, n in enumerate(notes("Bb3 F4 Bb4 D5 F5 Bb5 D6 F6" if k == 0 else "Bb3 D4 A4 C5 F5 A5 D6 F6")):
            x.add(inst("knight", n, 4.0, .50), .056 * j, .9, -.5 + .14 * j)
        at = .47
        for j, n in enumerate(notes("Bb1 Bb2 F3 Bb3 D4 F4 Bb4 D5 F5 Bb5")):
            x.add(inst("knight", n, 5.5, .48 - .02 * j), at + .008 * j, .9, -.6 + .13 * j)
        for t0, n, v in ((2.15, "F5", 1), (2.40, "G5", 1), (2.65, "Bb5", 1.1), (2.65, "Eb4", .7), (2.90, "D6", 1.2), (3.40, "C6", 1), (3.40, "F3", .7), (3.65, "A5", 1), (4.15, "Bb5", 1.2), (4.15, "Bb2", .8), (4.17, "F4", .6), (4.19, "D5", .6)):
            x.add(inst("knight", n, 3.0, .26 * v), t0 + r(0, .012), .9, -.1)
        return x.out(.34, "long", 1.6)

    def wrong(k):
        x = Mix(1.2)
        fist = (("C2", "Db2", "D2", "E2", "Gb3", "G3"), ("B1", "C2", "Db2", "Eb2", "F3", "Gb3"), ("D2", "Eb2", "E2", "Gb2", "Ab3", "A3"), ("A1", "Bb1", "B1", "Db2", "E3", "F3"))[k]
        for j, n in enumerate(fist):
            x.add(inst("knight", n, .9, .7) * env(int(.9 * SR), .001, .20), r(0, .018) + (.075 if j > 3 else 0), .62 if j < 4 else .75, -.4 + .16 * j)
        at = .34
        x.add(cut(RPG + "doorClose_4.ogg", pitch=-4, lp=1300, on=True), at, .85)
        x.add(cut(HIT + "impactWood_heavy_*.ogg", pitch=-6, lp=1100, on=True), at, .7)
        x.add(filt(inst("knight", "Gb1", .8, .6), "low", 700) * env(int(.8 * SR), .001, .14), at, .6)
        return filt(x.out(.17, "near", .45), "low", 2300, 2)


@theme("tape", "Old things that still work", "Found tape", "A reel jerks, comes up to speed, and it’s your song.", "The machine eats the tape.")
class Tape:
    def reel(ch, sec, up=.19, v=1.0, who="fm", wow=.004, from_=.30, spread=.0):
        n = int(sec * SR)
        y = np.zeros(int(sec * 1.4 * SR))
        for j, c in enumerate(ch):
            H.put(y, inst(who, c, sec * 1.3, .5, detune=r(-.06, .06)), .004 * j + spread * j)
        t = T(n)
        u = np.clip(t / up, 0, 1)
        k = from_ + (1 - from_) * np.sin(u * np.pi / 2) ** 1.5 + .05 * np.sin(np.clip((t - up) / .16, 0, 1) * np.pi) * (t > up)
        k *= 1 + wow * np.sin(2 * np.pi * 1.1 * t + 1) + wow * .5 * np.sin(2 * np.pi * 7.3 * t)
        y = speed(y, k)
        return v * np.tanh(1.5 * filt(filt(y, "low", 6500), "high", 110)) * (.25 + .75 * u[:len(y)])

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.8)
        x.add(cut(RPG + "metalClick.ogg", on=True, b=.12, pitch=-3), 0, .40)
        x.add(filt(noise(1.6), "band", [2500, 9000]) * env(int(1.6 * SR), .03, .6), .01, .020)
        ch = low + [up[-1]] + ([up[0]] if i > 2 else [])
        x.add(Tape.reel(ch, 2.3, .15, .42, "fm"), .012, 1, -.15)
        x.add(Tape.reel(low, 2.3, .16, .20 + .01 * i, "vla"), .012, 1, .4)
        for t0, n, last in steps(up):  # the tune is on the tape too
            x.add(np.tanh(1.4 * inst("vibes", n, 1.8, .5)), .05 + t0, .62 if last else .42, .2)
            if last:
                x.add(inst("fm", n + 12, 1.4, .16), .05 + t0)
        return x.out(.16 + .015 * i)

    def tenth(k):
        x = Mix(7)
        x.add(cut(RPG + "metalClick.ogg", on=True, pitch=-3), 0, .45)
        rew = Tape.reel(notes("Bb4 D5 F5 Bb5"), .55, .5, .4, "vibes", from_=.2)
        x.add(speed(rew, np.linspace(1, 2.6, int(.30 * SR))), 0, .5)  # fast, and then there
        for ch, t0, sec in (("Eb4 G4 Bb4 D5 G5", .28, .24), ("F4 A4 C5 Eb5 A5", .50, .24), ("Bb3 F4 A4 D5 F5 Bb5" if k == 0 else "Bb3 D4 F4 C5 D5 Bb5", .72, 5.2)):
            x.add(Tape.reel(notes(ch), sec, .03, .44, "fm", from_=.8), t0, 1, -.1)
            x.add(Tape.reel(notes(ch)[1:], sec, .04, .30, "vln", from_=.8) if sec > 1 else np.zeros(9), t0, 1, .35)
        for n, t0, v in AFTER:
            x.add(np.tanh(1.4 * inst("vibes", n, 2.2, .5)), 2.35 + t0, .32 * v)
        for j in range(40):
            x.add(filt(noise(.02), "band", [1500, 8000]) * np.exp(-T(int(.02 * SR)) / .003), r(.1, 5), r(.01, .04), r(-.7, .7))
        x.add(filt(noise(6), "band", [2500, 9000]) * env(int(6 * SR), .1, 2.4), .02, .016)
        return x.out(.28, "near", 1.3)

    def wrong(k):
        x = Mix(1.1)
        ch = (("Bb3", "B3", "E4"), ("A3", "Bb3", "Eb4"), ("B3", "C4", "F4"), ("Ab3", "A3", "D4"))[k]
        n = int(.56 * SR)
        y = sum(inst("fm", c, 1.2, .5) + .7 * inst("vla", c, 1.2, .5, .1) for c in ch)
        c = np.interp(np.arange(n), [0, .06 * SR, .20 * SR, .30 * SR, n], [1.0, 1.04, .72, .80, .16])
        c *= 1 + .16 * np.sign(np.sin(2 * np.pi * 21 * T(n))) * np.clip(T(n) / .1, 0, 1)
        y = speed(y, np.maximum(c, .1))
        y = np.tanh(1.7 * filt(y, "low", 1700)) * np.linspace(1, .25, len(y))
        x.add(y, 0, .80)
        for j in range(5):  # it folds up
            x.add(cut(CAS + "card-slide-*.ogg", 0, .09, pitch=-4, lp=3200, on=True), .10 + .075 * j, .20, r(-.4, .4))
        x.add(H.clunk(.9), .53, .50)
        x.add(cut(RPG + "metalClick.ogg", on=True, b=.1, pitch=-9, lp=1800), .53, .5)
        return x.out(.10, "near", .35)


@theme("phone", "Old things that still work", "A phone rings down the hall", "One short ring, someone picks up, and the line is warm.", "The receiver drops. The line is dead.")
class Phone:
    def ring(n, sec=.17, v=1.0):
        """Two brass cups and a little hammer between them."""
        L = int((sec + .5) * SR)
        y = np.zeros(L)
        for j in range(int(sec / .021)):
            H.put(y, inst("belltree" if r() < .15 else "glock", n + (0 if j % 2 else 4), .4, .5) * env(int(.4 * SR), .0008, .09), .021 * j)
        return v * loud(y)

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.8)
        top = up[-1] if up[-1] > 78 else up[-1] + 12
        half = .078
        for j, n in enumerate((up[0] + (12 if up[0] < 72 else 0), top)):
            x.add(Phone.ring(n, half if j == 0 else .10, .55 if j == 0 else .75), half * 1.15 * j, .75, .35, 1.4)
        at = .20
        x.add(cut(HIT + "impactPlate_light_*.ogg", on=True, b=.1, pitch=-2), at, .20, -.1)
        for j, n in enumerate(low + [up[-1]]):  # the line
            N = int(2.1 * SR)
            y = np.sin(2 * np.pi * hz(n) * T(N)) + .5 * np.sin(2 * np.pi * hz(n) * 1.003 * T(N) + 1)
            x.add(small(y * env(N, .012, .42 + .02 * i), 200, 3000, 1.2), at + .012 * j, .13 if n < 72 else .22, -.1)
            x.add(small(inst("fm", n if n > 60 else n + 12, 1.8, .5), 240, 3400), at + .012 * j, .20 + .01 * i, .1)
        if i > 3:
            x.add(small(ah(up[-1] - 12 if up[-1] > 74 else up[-1], 1.4, .8, "mm" if k else "oh", 2, .1, 1, .03, .3), 280, 3000), at + .03, .16 + .01 * i, -.2)
        return x.out(.18 + .015 * i, "long", 1.2)

    def tenth(k):
        x = Mix(7.5)
        for j, n in enumerate(notes("Bb5 D6 F6 Bb6 F6 Bb6" if k == 0 else "F5 Bb5 D6 F6 D6 Bb6")):  # one phone after another
            x.add(Phone.ring(n if n > 76 else n + 12, .10, .62), .10 * j, .75, (-1) ** j * (.25 + .12 * j), 1 + .4 * j)
        at = .62
        for j, n in enumerate(notes("Bb3 F4 Bb4 D5 F5 Bb5")):
            x.add(inst("fm", n, 4.6, .42 - .03 * j), at + .012 * j, .9, .2 * (j - 2))
            x.add(ah(n if n < 76 else n - 12, 5.0, .12, "ah", 1, .1, 5, .08, 1.8), at)
        for j in range(5):
            x.add(Phone.ring(pick(*notes("Bb6 F6 D7")), .16, .14 - .02 * j), at + .5 + .42 * j, .7, r(-.95, .95), 4)
        x.add(small(tts("もしもし", -1 if k else 2), 420, 3000, 2), 2.55, .30, -.35, .6)
        x.add(small(tts("おめでとう", -1 if k else 2), 420, 3000, 2), 3.55, .26, -.35, .6)
        x.add(cut(HIT + "impactPlate_light_*.ogg", on=True, b=.12, pitch=-3), 4.6, .16, -.3)
        return x.out(.36, "long", 1.6)

    def wrong(k):
        x = Mix(1.1)
        x.add(cut(HIT + "impactPlate_medium_*.ogg", on=True, b=.2, pitch=-6, lp=2200), 0, .60)
        x.add(cut(HIT + "impactPlank_medium_*.ogg", on=True, b=.2, pitch=-5, lp=1500), .05, .45, .2)
        a, b = ((311, 330), (294, 311), (330, 349), (277, 294))[k]
        for j, t0 in enumerate((.10, .27, .44)):
            n = int(.115 * SR)
            f = 1 - .055 * j
            y = np.sin(2 * np.pi * a * f * T(n)) + np.sin(2 * np.pi * b * f * T(n)) + .6 * np.sin(2 * np.pi * a * .5 * f * T(n))
            x.add(small(fade(np.tanh(2.2 * y), .004, .01), 180, 1300, 2), t0, .62 - .08 * j)
        x.add(small(filt(noise(.6), "band", [500, 1800]) * (H.slow(.6, 45) > .6), 300, 1800) * np.linspace(1, .2, int(.6 * SR)), .06, .12)
        x.add(thud(66, .05), .57, .6)
        return x.out(.10, "near", .35)


@theme("archive", "Old things that still work", "The archive", "Pages turn, a drawer runs home, a stamp comes down: filed, and correct.", "The page tears. The drawer slams on it.")
class Archive:
    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.6)
        x.move(cut(CAS + pick("card-fan-1.ogg", "card-fan-2.ogg", "card-shuffle.ogg"), 0, .20 + .015 * i, pitch=r(0, 4), hp=700, on=True), 0, .34, -.6, .3)
        for t0, n, last in steps(up):
            x.add(inst("harp", n, 2.0 if last else 1.2, .62 if last else .42), t0, .9, -.2)
            x.add(inst("marimba", n, .8, .22), t0, .9, .1)
            if last:
                x.add(inst("chime", n, 1.8, .30), t0)
        land = steps(up)[-1][0]
        x.add(cut(RPG + pick("bookPlace1.ogg", "bookPlace2.ogg", "bookPlace3.ogg"), on=True, pitch=r(-1, 3)), land, .55, .2, .6)
        x.add(cut(HIT + "impactWood_medium_*.ogg", on=True, b=.14), land, .26, .2, .6)
        for j, n in enumerate(low):
            x.add(inst("harp", n, 2.2, .26 + .01 * i), land + .012 * j, .9, .3)
            x.add(bed(hz(n), 1.9, .04 + .006 * i, .2), land)
        if i > 4:
            x.add(cut(RPG + "bookFlip2.ogg", hp=900), land + .10, .16, -.4)
        return x.out(.16 + .014 * i)

    def tenth(k):
        x = Mix(6.5)
        for j in range(7):  # all the drawers of the wall
            x.add(cut(CAS + "card-shove-*.ogg", on=True, b=.18, pitch=-2 + j), .06 * j, .34, .7 * (-1) ** j)
            x.add(cut(HIT + "impactWood_light_*.ogg", on=True, b=.12, pitch=j - 2), .06 * j + .045, .40, .7 * (-1) ** j)
            x.add(inst("harp", notes("Bb4 C5 D5 F5 Bb5 D6 F6" if k == 0 else "F4 Bb4 C5 F5 A5 C6 F6")[j], 2.0, .46), .06 * j)
        at = .46
        x.add(cut(RPG + "bookPlace2.ogg", on=True, pitch=-3), at, .9)
        x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True, pitch=-3), at, .5)
        for j, n in enumerate(notes("Bb2 F3 Bb3 D4 F4 Bb4 D5 F5 Bb5")):
            x.add(inst("harp", n, 5.0, .46 - .02 * j), at + .018 * j, .9, -.5 + .12 * j)
            y = inst("vln" if n > 60 else "vc", n, 5.0, .5, .15, .10, 2.5)
            x.add(y * env(len(y), .10, 1.8), at, .15, .1 * (j - 4))
        for j in range(16):  # and the pages settle
            x.add(cut(CAS + "card-slide-*.ogg", on=True, b=.18, hp=900, pitch=r(0, 4)), at + .25 + .13 * j, .13 * (1 - j / 20), r(-.9, .9), 1.5)
        for n, t0, v in AFTER:
            x.add(inst("harp", n, 2.4, .30 * v), 2.3 + t0)
        return x.out(.32, "long", 1.5)

    def wrong(k):
        x = Mix(1.0)
        n = int(.24 * SR)
        rip = filt(noise(.24), "band", [500, 3000]) * (.35 + .65 * (H.slow(.24, 170) > .45)) * np.linspace(.3, 1, n)
        x.move(filt(rip, "low", 3400 - 300 * k), 0, .34, -.3, .4)
        x.add(cut(RPG + ("bookFlip1.ogg", "bookFlip2.ogg", "bookFlip3.ogg", "bookFlip2.ogg")[k], pitch=-8, lp=2400, on=True), 0, .35)
        at = .22
        for f in ("impactWood_heavy_*.ogg", "impactPlank_medium_*.ogg"):
            x.add(cut(HIT + f, on=True, pitch=-7, lp=1200), at, .75)
        for nn in (("E3", "F3", "Bb2"), ("Eb3", "E3", "A2"), ("F3", "Gb3", "B2"), ("D3", "Eb3", "Ab2"))[k]:
            x.add(filt(speed(inst("harp", nn, 1.2, .8), np.linspace(1, .86, int(.55 * SR))), "low", 1100) * env(int(.55 * SR), .001, .15), at + .004, .62)
        x.add(thud(56, .08), at, .8)
        return x.out(.11, "near", .4)


# ================================================================ things with lungs
@theme("breath", "Things with lungs", "It breathes out", "Something behind the wall has held its breath while you were thinking. Now it lets go, relieved, and hums.", "It breathes in, sharply, right behind you.")
class Breath:
    OUT = ((ESC + "4-194808-A-*.wav", .62, 1.30), (ESC + "1-30709-A-*.wav", 1.83, 2.60), (ESC + "2-54961-A-*.wav", .1, 1.0))
    IN = ((ESC + "5-234335-A-*.wav", .27, .60), (ESC + "2-95567-A-*.wav", .11, .44), (ESC + "5-235593-A-*.wav", .97, 1.22), (ESC + "5-235593-A-*.wav", 2.62, 2.80))

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(3.0)
        f, a, b = Breath.OUT[(i + k) % 3]
        x.add(cut(f, a, b, hp=250, lp=5200, out=.3), 0, .17, .3 * (-1) ** k, .8)
        for t0, n, last in steps(up):
            nn = n if n < 79 else n - 12
            y = ah(nn, 2.2 if last else .5, 1, "ah" if last else "oh", 3 if last else 1.5, .10, 4, .035, .42 + .03 * i if last else .12)
            x.add(y, t0, .55 if last else .34, r(-.4, .4))
            if last:
                x.add(inst("chime", n, 2.0, .28 + .01 * i), t0 + .03)
        for n in low:
            x.add(ah(n, 2.4, .20 + .012 * i, "mm" if i < 4 else "oh", 1, .1, 4, .05, .55), .05, 1, r(-.5, .5))
        return x.out(.30 + .02 * i, "long", 1.4)

    def tenth(k):
        x = Mix(8)
        x.add(cut(ESC + "1-30709-A-*.wav", 1.83, 2.77, hp=250, out=.4), .0, .22, -.5)
        for ch, t0, sec, d in (("Eb4 G4 Bb4 Eb5 G5", 0, .5, .4), ("F4 A4 C5 F5 A5", .24, .5, .4), ("Bb3 D4 F4 Bb4 D5 F5" if k == 0 else "Bb3 F4 A4 C5 D5 F5", .48, 7.0, 2.2)):
            for j, n in enumerate(notes(ch)):
                x.add(ah(n, sec, .30, "ah" if n > 66 else "oh", 2, .09, 6, .04, d), t0 + .006 * j, 1, -.7 + .28 * j)
        for j, n in enumerate(notes("Bb4 D5 F5 Bb5 D6 F6")):
            x.add(inst("chime", n, 3.0, .26), .08 * j + .06)
        for q, (f, a, b) in ((2.35, Breath.OUT[1]), (3.9, Breath.OUT[2])):  # the whole building, asleep and content
            x.add(cut(f, a, b, pitch=-5, lp=2200, out=.4), q, .22, .5 * (-1) ** int(q), 2)
        for ch, t0 in (("D4 F4 Bb4 D5", 2.4), ("Eb4 G4 Bb4 Eb5", 3.2), ("D4 F4 Bb4 F5", 4.1)):
            for n in notes(ch):
                x.add(ah(n, 2.6, .13, "oh", 1, .2, 4, .3, 1.0), t0)
        return x.out(.52, "long", 1.8)

    def wrong(k):
        x = Mix(1.1)
        f, a, b = Breath.IN[k]
        side = (-1) ** k
        y = cut(f, a, b, pitch=-3, hp=200, lp=5200, out=.015)
        y = np.tanh(2.4 * y * np.linspace(.35, 1, len(y)))
        L = min(len(y), int(.26 * SR))
        x.add(y[-L:], 0, .50, 0, .25, side)
        at = L / SR + .015
        g = cut(V + "Aerophones/Lip Aerophones/Didgeridoo/" + pick("Didgeridoo1_Bark1_Main_rr3.wav", "Didgeridoo1_Short1_Main_rr2.wav"), 0, .4, pitch=-3 - k, lp=1300, on=True)
        x.add(speed(g, np.linspace(1, .66, int(.42 * SR))), at, .70, .3 * side, .8)  # and what it says is not a word
        x.add(cut(ESC + ("5-243635-A-*.wav", "3-145387-A-*.wav", "5-243635-A-*.wav", "3-145387-A-*.wav")[k], *((1.33, 1.58) if k % 2 == 0 else (1.68, 1.86)), pitch=-4, lp=1500), at + .16, .70, 0, .2, side)
        for n in (("E2", "F2"), ("Eb2", "E2"), ("F2", "Gb2"), ("D2", "Eb2"))[k]:
            x.add(speed(inst("cbtrem", m(n) + 12, 1, .5, .1, .02, .3), np.linspace(1, .8, int(.5 * SR))) * np.linspace(1, 0, int(.5 * SR)), at - .06, .34)
        return x.out(.12, "near", .4)


@theme("heart", "Things with lungs", "The halls have a pulse", "It beats, stronger and warmer with every one in a row, and the tune rides on it.", "It misses a beat.")
class Heart:
    def beat(v=1.0, f=54, hard=1.0):
        y = thud(f, .075, 1, 46)
        d = cut(V + "Membranophones/Struck Membranophones/Bass Drum 1/BDrumNew_hit_v3_rr*_Sum.wav", on=True, b=.4, lp=900 * hard)
        d = d * env(len(d), .001, .09)
        n = max(len(y), len(d))
        return v * (np.pad(y, (0, n - len(y))) + .8 * np.pad(d, (0, n - len(d))))

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.8)
        two = .145 - .004 * i
        x.add(Heart.beat(.62 + .02 * i, 52), 0, .9, 0, .5)
        x.add(Heart.beat(.80 + .02 * i, 62), two, .9, 0, .5)
        first = up[:-1] or up[:1]
        for j, n in enumerate(first):
            x.add(inst("vcspic" if n < 76 else "vlnspic", n if n < 88 else n - 12, .5, .5), j * two / len(first), .55, -.2)
            x.add(inst("harp", n, 1.2, .40), j * two / len(first), .9, .2)
        for w, v in (("vibes", .50), ("chime", .32), ("harp", .42)):
            x.add(inst(w, up[-1], 2.0, v), two, .9)
        for n in low:
            y = inst("vc" if n < 70 else "vla", n, 2.0, .5, .12, .03, .9)
            x.add(y * env(len(y), .03, .32) + .5 * y * env(len(y), .4, .35), two, .30 + .015 * i, r(-.5, .5))
        if i > 3:
            x.add(Heart.beat(.35, 52), two + .46, .6, 0, .8)
            x.add(Heart.beat(.45, 62), two * 2 + .46, .6, 0, .8)
        return x.out(.20 + .015 * i)

    def tenth(k):
        x = Mix(7)
        ts = (0, .12, .30, .40, .54)
        for j, t0 in enumerate(ts):
            x.add(Heart.beat(.6 + .1 * j, 52 + 3 * j), t0, .9, 0, .6)
            for n in notes("Bb3 F4 Bb4 D5" if k == 0 else "Bb3 F4 C5 D5"):
                x.add(inst("vcspic" if n < 72 else "vlnspic", n + (12 if j == 4 and n < 70 else 0), .5, .5), t0, .30, r(-.5, .5))
        for j, n in enumerate(notes("F4 Bb4 D5 F5 Bb5 D6")):
            x.add(inst("harp", n, 2.0, .42), .09 * j)
        at = .54
        for j, n in enumerate(notes("Bb2 F3 Bb3 D4 F4 Bb4 D5 F5 Bb5")):
            y = inst("vc" if n < 62 else "vlnf", n, 5.4, .5, .12, .04, 2.6)
            x.add(y * env(len(y), .04, 1.9), at, .26, -.7 + .17 * j)
            x.add(inst("chime", max(n, 60), 4.0, .20), at + .01 * j)
        for j in range(5):  # it calms down
            t0 = 1.35 + .82 * j + .05 * j * j
            x.add(Heart.beat(.42 - .05 * j, 52), t0, .9, 0, 1)
            x.add(Heart.beat(.52 - .06 * j, 60), t0 + .2, .9, 0, 1)
        for n, t0, v in AFTER:
            x.add(inst("harp", n, 2.4, .26 * v), 2.4 + t0)
        return x.out(.36, "long", 1.6)

    def wrong(k):
        x = Mix(1.2)
        x.add(Heart.beat(.95, 50), 0, .9, 0, .5)
        for n in (("Bb2", "B2", "E3"), ("A2", "Bb2", "Eb3"), ("B2", "C3", "F3"), ("Ab2", "A2", "D3"))[k]:
            x.add(speed(inst("vcspic", m(n) + 12, .8, .7), np.linspace(.97, .84, int(.40 * SR))) * env(int(.40 * SR), .001, .10), 0, .55, r(-.4, .4))
        t0 = (.20, .17, .22, .19)[k]  # where the second one should have been: a skid
        y = speed(inst("vctrem", (52, 51, 53, 50)[k], 1.4, .7, .1, .01, .1), np.interp(np.arange(int(.34 * SR)), [0, .34 * SR], [1, .55]))
        x.add(filt(np.tanh(1.8 * y), "low", 1500) * np.linspace(.8, .1, len(y)), t0, .50)
        x.add(filt(Heart.beat(.6, 40), "low", 500), t0 + .32, .8)
        return x.out(.14, "near", .4)


@theme("strings", "Things with lungs", "The strings let go", "A film score’s worst chord, for a tenth of a second. And then it opens.", "The other way round: the good chord curdles.")
class Strings:
    def slide(who, a, b, sec, v, t1=.12, hold=0.0, d=.6, start=.15):
        """One desk of players goes from one note to another."""
        n = int(sec * SR)
        u = np.clip((T(n) - hold) / t1, 0, 1)
        u = u * u * (3 - 2 * u)
        src = inst(who, b, sec * 2 ** (max(0, a - b) / 12) + .1, .5, start, .004, .2)
        y = speed(src, 2 ** ((a - b) * (1 - u) / 12))[:n]
        return v * y * env(len(y), .008, d, t1 + hold)

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.8)
        knot = (69, 70, 71, 72, 65, 66)
        goal = (low + up[-2:])[-5:]
        goal = [n if n < 84 else n - 12 for n in goal]
        for j, g in enumerate(goal):
            a = min(knot, key=lambda q: abs(q - g)) + r(-.3, .3)
            who = "vla" if g < 64 else "vln"
            x.add(Strings.slide(who, a, g, 2.4, 1, .085, .035, .42 + .035 * i), 0, .32 + .008 * i, -.7 + .35 * j)
        x.add(filt(inst("vlntrem", 70, .16, .5, .1, .004, .05), "low", 3500), 0, .20)
        x.add(filt(inst("vlatrem", 65, .16, .5, .1, .004, .05), "low", 3000), 0, .20)
        for t0, n, last in steps(up, .065):
            x.add(inst("vlnspic", n if n < 88 else n - 12, .6, .50 if last else .36), t0, .8, .25)
            x.add(inst("harp", n, 1.8, .44 if last else .3), t0)
            if last:
                x.add(inst("chime", n, 1.8, .26), t0)
        return x.out(.22 + .016 * i, "long", 1.3)

    def tenth(k):
        x = Mix(8)
        knot = (57, 58, 59, 63, 64, 69, 70, 71, 72, 73)
        goal = notes("Bb2 F3 Bb3 D4 F4 Bb4 D5 F5 Bb5 D6" if k == 0 else "Bb2 F3 A3 D4 F4 C5 D5 F5 A5 D6")
        for j, (a, g) in enumerate(zip(knot, goal)):
            who = "vc" if g < 58 else "vla" if g < 66 else "vlnf"
            x.add(Strings.slide(who, a, g, 7.0, 1, .30, .22, 2.4), 0, .26, -.85 + .19 * j)
        for j, (w, n) in enumerate((("vlntrem", 70), ("vlntrem", 71), ("vlatrem", 64), ("vctrem", 57))):
            y = inst(w, n, .55, .5, .1, .02, .1)
            x.add(y * np.linspace(.3, 1, len(y)), 0, .26, -.6 + .4 * j)
        for j, n in enumerate(notes("Bb3 F4 Bb4 D5 F5 Bb5 D6 F6")):
            x.add(inst("harp", n, 3.4, .44), .36 + .035 * j, .9, .2)
        x.add(cut(V + "Membranophones/Struck Membranophones/Timpani 1/Hit/Timpani1_Hit_v3_rr*_Sum.wav", 0, 2, on=True, out=.8), .52, .4)
        for n, t0, v in AFTER:
            y = inst("vlnf", n, 1.4 if t0 < 1.4 else 2.4, .5, .12, .05, .6)
            x.add(y * env(len(y), .05, .8), 2.4 + t0, .26 * v)
        return x.out(.44, "long", 1.8)

    def wrong(k):
        x = Mix(1.1)
        good = (58, 62, 65, 70)
        bad = ((52, 53, 58, 59), (51, 52, 57, 58), (53, 54, 59, 60), (50, 51, 56, 57))[k]
        for j, (a, g) in enumerate(zip(good, bad)):
            who = "vla" if g > 52 else "vc"
            y = Strings.slide(who, a, g, .62, 1, .24, .03, .20, .12)
            x.add(filt(np.tanh(2.0 * y), "low", 1900), 0, .42, -.6 + .4 * j)
            x.add(filt(inst(who + "trem", g, .5, .5, .1, .08, .1), "low", 1500) * np.linspace(1, .2, int(.5 * SR)), .11, .30, .6 - .4 * j)
        x.add(cut(STRUCK + "Suspended Cymbal 1/susCymb1_bow_7.wav", .4, .8, pitch=-12, lp=1600), .10, .22)
        x.add(inst("cb", (40, 39, 41, 38)[k], .5, .7, .05, .004, .3) * env(int(.5 * SR), .003, .16), .20, .70)
        x.add(thud(52, .08), .20, .6)
        return x.out(.13, "near", .4)


@theme("whisper", "Things with lungs", "It knows", "Someone at your shoulder whispers that you’re right. In Japanese.", "At the other shoulder: no.")
class Whisper:
    YES = (("はい", "うん"), ("そう", "はい"), ("いい", "そう"), ("うん", "そうそう"), ("そうだ", "いいね"), ("いいね", "はい"), ("そうそう", "そうだ"), ("すごい", "いいぞ"), ("きれい", "すごい"))
    NO = ("ちがう", "いや", "だめ", "ちがう")

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.6)
        side = 1 if (i + k) % 2 else -1
        w = whisper(Whisper.YES[i][k], pick(.92, 1.0, 1.06), 1.35)
        x.add(w, .0, .42, 0, .5, side)
        for t0, n, last in steps(up, .02):
            x.add(inst("wine" if last else "vibes", n, 2.2 if last else 1.2, .5, .9 if last else 0, .03 if last else .0015, 1.0) * (env(int(2.2 * SR), .03, .6) if last else 1), t0, .60 if last else .52, -.3 * side)
            x.add(inst("glock", n if n > 76 else n + 12, 1.2, .22 if last else .15), t0, .9, -.3 * side)
        for n in low:
            x.add(ah(n, 2.2, .15 + .012 * i, "mm", 0, .1, 3, .06, .5), .06, 1, r(-.6, .6))
            x.add(inst("vibow", n, 1.9, .12, .3, .05, .9), .06)
        return x.out(.26 + .016 * i, "near", 1.3)

    def tenth(k):
        x = Mix(7.5)
        for j in range(9):  # they are all round you, and they are delighted
            x.add(whisper(pick("はい", "そう", "すごい", "うん", "いいね", "そうそう"), r(.85, 1.2), r(1.1, 1.4)), .062 * j + r(0, .02), .20 + .02 * j, 0, .8, (-1) ** j)
        for j, n in enumerate(notes("Bb4 D5 F5 Bb5 D6 F6" if k == 0 else "F4 C5 F5 A5 C6 F6")):
            x.add(inst("glock", n if n > 76 else n + 12, 1.8, .26), .08 * j, 1, .4 * (-1) ** j)
            x.add(inst("vibes", n, 2.4, .40), .08 * j, 1, -.4 * (-1) ** j)
        at = .50
        for j, n in enumerate(notes("Bb3 F4 Bb4 D5 F5 Bb5")):
            y = inst("wine", max(n, 70), 5.6, .5, 1.0, .10, 3.0)
            x.add(y * env(len(y), .10, 2.2), at, .26, .3 * (j - 2.5))
            x.add(ah(n if n < 74 else n - 12, 5.8, .15, "ah", 0, .1, 6, .10, 2.0), at, 1, -.3 * (j - 2.5))
        for j, (w, t0) in enumerate((("すごい", 2.4), ("すごいね", 3.0), ("もう一つ", 3.7), ("もう一つ", 4.35))):
            x.add(whisper(w, (.9, 1.1, 1.0, 1.25)[j], .95), t0, .22 - .03 * j, 0, 1.2, (-1) ** (j + k))
        return x.out(.42, "long", 1.7)

    def wrong(k):
        x = Mix(1.1)
        w = whisper(Whisper.NO[k], .72, 1.25 if k != 3 else 1.1)
        x.add(np.tanh(1.8 * filt(w, "low", 3000)), 0, .46, 0, .3, -1 if k % 2 else 1)
        for n, v in (((52, 1), (53, .8), (47, .6)), ((51, 1), (52, .8), (46, .6)), ((53, 1), (54, .8), (48, .6)), ((50, 1), (51, .8), (45, .6)))[k]:
            y = speed(inst("vla" if n > 48 else "vc", n, 1.3, .5, .1, .01, .2), np.interp(np.arange(int(.56 * SR)), [0, .1 * SR, .56 * SR], [1, .98, .70]))
            x.add(filt(np.tanh(1.8 * y), "low", 1100) * np.linspace(1, .1, len(y)), .0, .46 * v)
        x.add(thud(52, .10), .0, .7)
        x.add(filt(cut(RPG + "bookClose.ogg", pitch=-10, on=True), "low", 600), .44, .6)
        return x.out(.10, "near", .4)


@theme("bones", "Things with lungs", "Bones", "Something dry and quick runs up its own ribs. It’s having a good time.", "A snap. Then the rest of it falls down.")
class Bones:
    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.0)
        run = []
        for a, b in zip(up, up[1:] + [None]):
            run.append(a)
            if b and i > 1:
                run.append(a + pick(2, 3) if (a + 2 - 10) % 12 in (0, 2, 4, 5, 7, 9) else a + 3)
        run = run[-6:]
        g = min(.062, .30 / len(run))
        for j, n in enumerate(run):
            last = j == len(run) - 1
            pan = -.5 + j / max(1, len(run) - 1)
            x.add(inst("marimba", n, 1.0, .85 if last else .50), g * j, .9, pan)
            x.add(cut(STRUCK + pick("Claves/Claves1_Hit_v2_rr1_Mid.wav", "Claves/Claves2_Hit_v2_rr1_Mid.wav"), on=True, b=.07, pitch=(n - 84) * .35), g * j, .30, pan, .6)
            if j % 2:
                x.add(cut(CAS + "die-throw-*.ogg", on=True, b=.05, pitch=3), g * j + .02, .14, -pan)
        land = g * (len(run) - 1)
        x.add(inst("marimba", up[-1] - 12, 1.2, .45), land)
        x.add(inst("glock", up[-1] if up[-1] > 78 else up[-1] + 12, 1.0, .16 + .01 * i), land)
        for j, n in enumerate(low):
            x.add(inst("marimba", n, 1.4, .40), land + .03 * j, .9, .5 - .3 * j)
        if i > 3:
            x.add(cut(CAS + "dice-shake-*.ogg", 0, .22, on=True, pitch=2), land + .10, .12 + .01 * i, .4)
        return x.out(.16 + .016 * i, "near", 1.0)

    def tenth(k):
        x = Mix(5.5)
        run = notes("Bb3 D4 F4 Bb4 D5 F5 Bb5 D6 F6 Bb6" if k == 0 else "F3 Bb3 C4 F4 Bb4 C5 F5 Bb5 C6 F6")
        for j, n in enumerate(run):
            for d, v in ((0, .7), (.024, .35)):
                x.add(inst("marimba", n, 1.0, v), .046 * j + d, .9, -.8 + .16 * j)
            x.add(cut(STRUCK + "Claves/Claves1_Hit_v2_rr1_Mid.wav", on=True, b=.07, pitch=j - 4), .046 * j, .25, -.8 + .16 * j)
        at = .47
        for j, n in enumerate(notes("Bb2 F3 Bb3 D4 F4 Bb4 D5 F5 Bb5")):
            x.add(inst("marimba", n, 2.0, .6), at + .006 * j, .7, -.6 + .14 * j)
            x.add(inst("vibes", n + 12 if n < 58 else n, 3.4, .20), at)
        dance = "Bb4 . D5 F5 . D5 Bb5 . F5 . G5 A5 Bb5 . . Bb4".split()  # and it dances
        for j, n in enumerate(dance):
            t0 = 2.1 + .118 * j
            if n != ".":
                x.add(inst("marimba", n, .9, .46), t0, .9, .3 * np.sin(j))
            x.add(cut(CAS + "die-throw-*.ogg", on=True, b=.05, pitch=4 if j % 4 else -2), t0, .20 if j % 4 else .32, -.4)
            if j % 4 == 0:
                x.add(inst("marimba", ("Bb2", "F3", "Eb3", "F3")[j // 4], 1.0, .40), t0)
        x.add(cut(CAS + "dice-throw-1.ogg", on=True), 2.1 + .118 * 16, .28, .5)
        return x.out(.26, "near", 1.2)

    def wrong(k):
        x = Mix(1.2)
        x.add(cut(RPG + "chop.ogg", on=True, pitch=-4), 0, .70)
        x.add(cut(STRUCK + "Slapstick/" + ("slapstick_rr1.wav", "slapstick_rr2.wav", "slapstick_rr3.wav", "slapstick_quiet_rr1.wav")[k], on=True, b=.14, pitch=-8, lp=2600), .004, .60)
        for j, (n, t0) in enumerate(zip((("Gb3", "F3", "C3"), ("F3", "E3", "B2"), ("G3", "Gb3", "Db3"), ("E3", "Eb3", "Bb2"))[k], (.012, .012, .10))):
            x.add(inst("marimba", n, .9, .85), t0, .85, .3 * (j - 1))
        f = (CAS + "dice-throw-1.ogg", CAS + "dice-throw-2.ogg", CAS + "dice-throw-3.ogg", CAS + "die-throw-2.ogg")[k]
        x.add(cut(f, 0, .5, pitch=-7, lp=2400, on=True), .14, .50, r(-.4, .4))
        for j in range(5):
            x.add(inst("marimba", 46 - 2 * j + r(-.4, .4), .5, .5), .17 + .055 * j + .008 * j * j, .55 - .06 * j, r(-.7, .7))
        x.add(thud(64, .06), .012, .6)
        return x.out(.11, "near", .35)


@theme("below", "Things with lungs", "They answer from below", "Bowls and a low chant under the floor. They have been waiting for you to say it right.", "The chant chokes into a growl, and a hand is laid on the gong.")
class Below:
    def right(i, k):
        up, low = fig(i, k)
        x = Mix(3.2)
        for t0, n, last in steps(up):
            x.add(inst("chime", n, 2.2 if last else 1.2, .72 if last else .52), t0, .9, .1)
            x.add(inst("glock", n if n > 78 else n + 12, 1.4, .26 if last else .18), t0, .9, .1)
            x.add(cut(STRUCK + "Hand Bells, Nepalese/HB_3.wav", 0, 1.4 if last else .5, pitch=(n - 95), on=True, out=.6), t0, .22 if last else .14, .1)
        x.add(cut(STRUCK + "Gong 1/gong_p.wav", 0, 2.4, on=True, out=1.4, hp=90), 0, .16 + .010 * i, 0, 1.2)
        for j, n in enumerate(low):
            nn = n - 12 if n > 57 else n
            x.add(ah(nn, 2.6, .55, "oh", 2, .13, 5, .03, .55 + .02 * i, .85), .012 * j, .27 + .012 * i, -.6 + .4 * j, 1.4)
        x.add(ah(up[-1] - 12 if up[-1] > 70 else up[-1], 2.4, .4, "ah", 3, .14, 5, .05, .5), steps(up)[-1][0] - .03, .40 + .02 * i, .3, 1.4)
        return x.out(.36 + .02 * i, "long", 1.5)

    def tenth(k):
        x = Mix(8.5)
        for j, n in enumerate(notes("F4 Bb4 D5 F5 Bb5 D6" if k == 0 else "Bb4 C5 F5 G5 C6 F6")):
            x.add(inst("chime", n, 2.6, .44), .085 * j, .9, .3 * (-1) ** j)
        at = .50
        x.add(cut(STRUCK + "Gong 1/gong_mf.wav", .3, 6.5, out=3.5, hp=60), at - .02, .62, 0, 1)
        for ch, t0, sec, d in (("Bb2 F3 Bb3", 0, .5, .4), ("Bb2 F3 Bb3 D4 F4 Bb4 D5", at, 7.0, 2.4)):
            for j, n in enumerate(notes(ch)):
                x.add(ah(n, sec, .5, "oh" if n < 62 else "ah", 1, .1, 7, .04, d, .9), t0, .34, -.8 + .26 * j, 1.3)
        for j, (n, t0) in enumerate((("Bb3", 2.4), ("C4", 2.75), ("D4", 3.1), ("F4", 3.45), ("D4", 4.2), ("Bb3", 4.55))):  # plainsong, of a kind
            x.add(ah(n, 1.4, .5, "oh", 1, .08, 6, .06, .5, .9), t0, .22, .2, 2)
            x.add(ah(m(n) - 12, 1.4, .5, "oh", 1, .08, 6, .06, .5, .9), t0, .22, -.2, 2)
        x.add(cut(STRUCK + "Hand Bells, Nepalese/HB_1.wav", 0, 3, on=True, out=1.5, pitch=-1), 5.0, .10, .6, 2)
        return x.out(.56, "long", 2.0)

    def wrong(k):
        x = Mix(1.2)
        g = cut(STRUCK + "Gong 1/" + ("gong_2_f.wav", "gong_f.wav", "gong_2_f.wav", "gong_f.wav")[k], .1, .6, pitch=-2 - k, lp=1500, on=True)
        x.add(g[:int(.24 * SR)] * np.where(T(int(.24 * SR)) < .19, 1, np.clip(1 - (T(int(.24 * SR)) - .19) / .03, 0, 1)), 0, .75)
        d = cut(V + "Aerophones/Lip Aerophones/Didgeridoo/Didgeridoo1_BarkDown2_Main.wav", .02 + .10 * (k % 2), .75, pitch=-1 - k, lp=1500, on=True)
        d = np.tanh(1.7 * speed(d, np.linspace(1, .74, int(.55 * SR))))
        x.add(d * np.linspace(1, .15, len(d)), .03, .75)
        for n in (("Bb2", "B2"), ("A2", "Bb2"), ("B2", "C3"), ("Ab2", "A2"))[k]:
            x.add(ah(n, .7, .6, "oh", -4.5, .45, 5, .01, .16, .8), 0, .55)
        x.add(cut(HIT + "impactSoft_heavy_*.ogg", on=True, pitch=-5, lp=900), .20, .8)
        return x.out(.14, "near", .45)


# ================================================================ not how space works
@theme("stairs", "Not how space works", "Endless stairs", "Up a flight. And up. It always goes up, and it is never any higher.", "The step that isn’t there.")
class Stairs:
    def shep(f, sec, v=1.0, k=None, centre=640.0, wide=1.25):
        """One note in every octave at once, loud in the middle: it can climb for ever."""
        n = int(sec * SR)
        run = np.ones(n) if k is None else k
        x = np.zeros(n)
        for o in range(-4, 6):
            g = f * 2.0 ** o * run
            a = np.exp(-.5 * (np.log2(g / centre) / wide) ** 2) * (g < 12000) * (g > 40)
            x += a * np.sin(2 * np.pi * np.cumsum(g) / SR + o)
        return v * x / 2.4

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.6)
        base = notes("Bb4 C5 D5 Eb5 F5 G5 A5 Bb5 C6")[i]  # each answer is the next step
        walk = [(-4, 2), (-7, 0), (-5, 3)][(i + k) % 3]
        seq = [base + walk[0], base + (0 if i % 2 else -2) - (1 if (base - 12) % 12 in (3, 10) and not i % 2 else 0), up[-1]]
        for j, n in enumerate(seq):
            t0 = .078 * j
            last = j == 2
            L = 1.9 if last else .35
            x.add(Stairs.shep(hz(n), L) * env(int(L * SR), .004, .42 + .03 * i if last else .10), t0, .62 if last else .42, -.3 + .3 * j)
            x.add(cut(HIT + "footstep_concrete_*.ogg", on=True, pitch=1 + 2 * j), t0, .40, -.3 + .3 * j, 1.5)
            x.add(inst("vibes", n, 1.8 if last else .8, .28), t0, 1, .2 * j)
        for n in low:
            x.add(bed(hz(n), 2.0, .05 + .006 * i, .2), .14)
        return x.out(.28 + .016 * i, "long", 1.2)

    def tenth(k):
        x = Mix(8)
        n = int(1.0 * SR)
        run = 2 ** np.linspace(-1.0 - .25 * k, 0, n)
        x.add(Stairs.shep(hz("Bb4"), 1.0, 1, run) * np.linspace(.4, 1, n), 0, .30)
        for j in range(9):
            x.add(cut(HIT + "footstep_concrete_*.ogg", on=True, pitch=-3 + j), .056 * j, .34 + .02 * j, .4 * (-1) ** j, 1.6)
            x.add(inst("vibes", notes("Bb3 D4 F4 Bb4 D5 F5 Bb5 D6 F6")[j], 1.6, .30), .056 * j, 1, .4 * (-1) ** j)
        at = .50
        for j, nn in enumerate(notes("Bb4 D5 F5" if k == 0 else "Bb4 D5 A5")):
            N = int(5.6 * SR)
            x.add(Stairs.shep(hz(nn), 5.6) * env(N, .02, 1.8), at, .34, .4 * (j - 1))
        N = int(5.5 * SR)
        x.add(Stairs.shep(hz("Bb4"), 5.5, 1, 2 ** np.linspace(0, 3, N), 900, .9) * env(N, .8, 1.6), at + .4, .12)  # it is still going up
        for j, nn in enumerate(notes("Bb2 F3 Bb3 D4")):
            x.add(bed(hz(nn), 5.0, .12, .2), at)
            x.add(inst("chime", nn + 24, 3.8, .22), at + .02 * j)
        return x.out(.44, "long", 1.8)

    def wrong(k):
        x = Mix(1.4)
        x.add(cut(HIT + "footstep_concrete_*.ogg", on=True, pitch=-3), 0, .55, -.1)
        n = int(.52 * SR)
        for f, v in ((hz(("E4", "Eb4", "F4", "D4")[k]), 1), (hz(("F4", "E4", "Gb4", "Eb4")[k]), .8)):
            fall = 2 ** (-1.35 * np.linspace(0, 1, n) ** 1.5)
            x.add(np.tanh(1.5 * Stairs.shep(f, .52, 1, fall, 260, .85)) * np.interp(np.arange(n), [0, .05 * SR, n], [0, 1, .25]), .03, .58 * v)
        x.add(filt(noise(.42), "band", [250, 1100]) * np.linspace(0, 1, int(.42 * SR)) ** 2, .10, .10)
        x.add(cut(HIT + "impactSoft_heavy_*.ogg", on=True, pitch=-7, lp=700), .55, .9, 0, 1.6)
        x.add(thud(48, .10), .55, .9, 0, 1.4)
        return x.out(.20, "near", .5)


@theme("signal", "Not how space works", "A station on no map", "Noise, a whistle, and then the dial finds it: somebody is transmitting, and it’s for you.", "The station drifts off, and something else is on the frequency.")
class Signal:
    def static(sec, lo=500, hi=4500):
        return filt(noise(sec), "band", [lo, hi]) * (.6 + .4 * H.slow(sec, 60))

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.8)
        lock = .135
        st = Signal.static(.5) * np.interp(np.arange(int(.5 * SR)), [0, .02 * SR, lock * SR, .22 * SR, .5 * SR], [.4, 1, .55, .10, 0])
        x.add(st, 0, .34, -.2, .5)
        x.add(sweep(hz(up[-1]) * .42, hz(up[-1]), lock + .02, 1, .55, (1, .15)) * np.linspace(.4, 1, int((lock + .02) * SR)), 0, .22)
        for t0, n, last in steps(up):
            y = inst("fm", n, 2.2 if last else 1.0, .5)
            z = inst("vibhard", n, 2.0 if last else .9, .5)
            y = y[:len(z)] + z[:len(y)]
            u = np.clip(T(len(y)) / .12, 0, 1)
            yy = small(y, 500, 2600, 2.2) * (1 - u) + y * u  # it comes out of the wall and into the room
            x.add(yy, .05 + t0, .72 if last else .48, .1)
        for j, n in enumerate(low):
            N = int(2.0 * SR)
            y = inst("organ", n, 2.0, .5, .3, .03, 1.0)
            x.add(y * (1 + .10 * np.sin(2 * np.pi * 3.1 * T(len(y)))) * env(len(y), .03, .5), lock, .13 + .01 * i, .4 - .3 * j)
        if i > 3:  # a call sign, quick and high
            code = ((1, 1, 3), (1, 3, 1), (3, 1, 1), (1, 1, 1, 3), (3, 1, 3))[(i + k) % 5]
            t0 = lock + .14
            for c in code:
                L = .022 * c + .006
                x.add(fade(np.sin(2 * np.pi * hz(up[-1] + 12 if up[-1] < 84 else up[-1]) * T(int(L * SR))), .003, .004), t0, .05 + .004 * i, .6)
                t0 += L + .022
        return x.out(.18 + .015 * i, "near", 1.2)

    def tenth(k):
        x = Mix(7.5)
        x.add(Signal.static(.7) * np.linspace(1, .1, int(.7 * SR)), 0, .20)
        for j, n in enumerate(notes("Bb4 D5 F5 Bb5 D6" if k == 0 else "F4 Bb4 C5 F5 C6")):  # one after another they all come in
            x.add(sweep(hz(n) * .5, hz(n), .10, 1, .5, (1, .2)), .09 * j, .20, .6 * (-1) ** j)
            x.add(inst("fm", n, 4.5, .46), .09 * j + .06, .9, .6 * (-1) ** j)
            x.add(inst("vibhard", n, 3.5, .34), .09 * j + .06, .9, .6 * (-1) ** j)
        at = .50
        for j, n in enumerate(notes("Bb2 F3 Bb3 D4 F4 Bb4 D5")):
            y = inst("organ", max(n, 40), 5.2, .5, .3, .06, 2.4)
            x.add(y * env(len(y), .06, 1.9), at, .20, .2 * (j - 3))
        for j, (w, t0) in enumerate((("一", 2.35), ("〇", 2.80), ("一", 3.25), ("〇", 3.70))):  # ten, ten, says the numbers station
            x.add(small(tts({"一": "いち", "〇": "ゼロ"}[w], 3 if k == 0 else -3), 500, 2600, 3), t0, .26, .25, .8)
            x.add(fade(np.sin(2 * np.pi * hz("Bb5") * T(int(.05 * SR))), .004, .006), t0 - .10, .05, .25)
        x.add(Signal.static(3.0, 800, 3200) * env(int(3.0 * SR), .1, 1.4), 2.1, .035)
        return x.out(.30, "near", 1.4)

    def wrong(k):
        x = Mix(1.1)
        for a, b, v in (((392, 118, 1), (415, 125, .8)), ((370, 104, 1), (392, 110, .8)), ((415, 125, 1), (440, 132, .8)), ((349, 98, 1), (370, 104, .8)))[k]:
            x.add(small(sweep(a, b, .42, 1, 1.3, (1, .5, .4, .2)), 180, 1700, 2.4) * np.linspace(1, .5, int(.42 * SR)), 0, .42 * v)
        n = int(.55 * SR)
        x.add(filt(Signal.static(.55, 250, 1700), "low", 1500) * np.interp(np.arange(n), [0, .12 * SR, .40 * SR, .41 * SR, n], [.2, .6, 1, .0, 0]), .02, .36)
        g = speed(tts("ちがいます", -9 + k, 1.0), np.linspace(.62, .5, int(.30 * SR)))  # not a word any more
        x.add(small(filt(g[::-1], "low", 900), 160, 900, 3) * np.linspace(.4, 1, len(g)), .13, .36, -.3)
        x.add(H.clunk(.9), .43, .55)
        return x.out(.10, "near", .35)


@theme("skip", "Not how space works", "Time skips", "The moment stutters, catches, and holds. You were right, and you were right, and you were right.", "It winds down like something with the plug pulled.")
class Skip:
    def grains(y, ts, L, pitch=None):
        out = np.zeros(int((ts[-1] + L + .05) * SR))
        for j, t0 in enumerate(ts):
            g = y[int(.004 * SR):int((.004 + L) * SR)]
            if pitch is not None:
                g = semis(g, pitch[j])
            H.put(out, fade(g, .002, .006), t0)
        return out

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(2.6)
        ch = up[-2:] + [low[-1]]
        who = ("vibhard", "harp")[k]
        y = sum(inst(who, n, 1.0, .5) for n in ch) + .5 * sum(inst("fm", n, 1.0, .5) for n in ch)
        ts = [0, .052, .098, .138, .172]  # quicker and quicker, a step up each time
        pit = [-10, -7, -5, -2.0, 0] if i % 2 else [-12, -8, -5, -3, 0]
        g = Skip.grains(y, ts, .040, pit)
        for j, t0 in enumerate(ts):
            x.add(g[int(t0 * SR):int((t0 + .046) * SR)], t0, .62, .75 * (-1) ** j, .7)
            x.add(H.tick(2200 + 300 * j, .3), t0, .25, .75 * (-1) ** j)
        land = .205
        for n in up:
            x.add(inst(who, n, 2.1, .60 if n == up[-1] else .34), land, .9, r(-.3, .3))
        x.add(inst("glock", up[-1] if up[-1] > 78 else up[-1] + 12, 1.4, .18), land)
        for n in low:
            z = inst("vibow", n, 2.0, .5, .3, .01, 1.0)
            x.add(z * env(len(z), .01, .6), land, .24 + .014 * i, r(-.6, .6))
            x.add(H.key(hz(n), 1.8, .12, 1, .004), land)
        for j in range(i // 2):  # a few pieces of it are late
            x.add(fade(inst(who, pick(*up), .06, .4), .002, .02), land + .16 + .085 * j, .5, r(-.9, .9), 2)
        return x.out(.20 + .015 * i, "near", 1.2)

    def tenth(k):
        x = Mix(7)
        ch = notes("Bb4 D5 F5 Bb5" if k == 0 else "A4 D5 F5 C6")
        y = sum(inst("vibhard", n, 1.0, .5) + inst("harp", n, 1.0, .5) for n in ch)
        t0, d, ts = 0.0, .085, []
        while d > .022:
            ts.append(t0)
            t0 += d
            d *= .86
        for j, a in enumerate(ts):
            x.add(fade(semis(y[int(.004 * SR):int(.05 * SR)], -12 + 12 * j / (len(ts) - 1)), .002, .006), a, .34 + .02 * j, .8 * (-1) ** j, .8)
        at = t0
        for j, n in enumerate(notes("Bb2 F3 Bb3 D4 F4") + ch + notes("D6")):
            x.add(inst("harp", n, 4.4, .42), at + .004 * j, .9, -.6 + .13 * j)
            x.add(inst("vibhard", max(n, 53), 4.0, .24), at)
            z = inst("vibow", max(n, 57), 5.0, .5, .3, .02, 2.6)
            x.add(z * env(len(z), .02, 1.9), at, .16)
        for q in (2.3, 3.35, 4.1):  # and it slips once more, further off
            for j in range(5):
                x.add(fade(semis(y[int(.004 * SR):int(.05 * SR)], (0, 2, 5, 7, 12)[j]), .002, .006), q + .05 * j, .16 * (1 - (q - 2.3) / 4), .8 * (-1) ** j, 2)
        for n, t0, v in AFTER[:4]:
            x.add(inst("vibhard", n, 2.0, .22 * v), 2.65 + t0)
        return x.out(.36, "long", 1.6)

    def wrong(k):
        x = Mix(1.2)
        ch = ((53, 54, 59), (52, 53, 58), (54, 55, 60), (51, 52, 57))[k]
        y = sum(inst("vibhard", n, 1.0, .5) + inst("fm", n, 1.0, .5) for n in ch)
        t0, d = 0.0, .036
        j = 0
        while t0 < .50:
            g = semis(y[int(.004 * SR):int(.06 * SR)], -2.6 * j)
            g = crush(g[:int(d * .9 * SR)], max(2, 6 - j // 2), 9000 - 850 * j)
            x.add(filt(fade(g, .001, .006), "low", 1500 - 110 * j), t0, .85 - .05 * j, .5 * (-1) ** j, .5)
            t0 += d
            d *= 1.24
            j += 1
        x.add(thud(52, .10), .52, .8)
        x.add(H.clunk(.5), .52, .4)
        return x.out(.10, "near", .35)


@theme("hull", "Not how space works", "The building sings", "Tons of old steel under strain, finding a chord. Heavier and brighter the longer your row.", "It groans, and shifts.")
class Hull:
    def bowed(n, sec, v=1.0, start=1.6):
        """A brake drum under a bow, moved to the note."""
        f = STRUCK + pick("Brake Drum/BrakeDrum1_Bowed_rr2_Mid.wav", "Brake Drum/BrakeDrum2_Bowed_rr1_Mid.wav")
        return v * cut(f, start, start + sec * 2 ** ((n - 84.05) / 12) + .05, pitch=n - 84.05, inn=.03, out=min(.9, sec * .5))[:int(sec * SR)]

    def right(i, k):
        up, low = fig(i, k)
        x = Mix(3.0)
        x.add(cut(STRUCK + pick("Brake Drum/BrakeDrum1_YarnM_v2_rr1_Mid.wav", "Brake Drum/BrakeDrum1_Susp_v1_rr1_Mid.wav"), on=True, b=.7, pitch=-6 - (i % 3), out=.4), 0, .26)
        x.add(thud(58, .16, 1, 30), 0, .45 + .03 * i)
        for t0, n, last in steps(up):
            y = Hull.bowed(n if n < 90 else n - 12, 2.0 if last else .45, 1, r(1.4, 2.4))
            x.add(y * env(len(y), .025, .55 if last else .16), t0, .52 if last else .34, -.4 + .8 * (t0 / .3))
            x.add(inst("vibhard", n, 1.8 if last else .9, .46 if last else .30), t0)
        for n in low:
            z = inst("vibow", max(n, 57), 2.2, .5, .3, .04, 1.1)
            x.add(z * env(len(z), .04, .7), .06, .26 + .02 * i, r(-.7, .7))
            x.add(inst("organloud", n - 12, 2.0, .5, .3, .08, 1.0) * env(int(2.0 * SR), .08, .5), .05, .10 + .012 * i)
        return x.out(.34 + .02 * i, "long", 1.5)

    def tenth(k):
        x = Mix(8.5)
        for j, n in enumerate(notes("F4 Bb4 D5 F5 Bb5" if k == 0 else "F4 A4 C5 F5 A5")):
            x.add(inst("vibhard", n, 1.6, .44), .092 * j, .9, -.6 + .3 * j)
            x.add(cut(STRUCK + "Brake Drum/BrakeDrum1_Hammer_v1_rr1_Mid.wav", on=True, b=.5, pitch=n - 84), .092 * j, .22, -.6 + .3 * j)
        at = .47
        x.add(cut(MISC + "cymb_gong.wav", 0, 5, on=True, out=3, lp=5000), at, .45)
        x.add(thud(56, .35, 1, 40), at, .9)
        for j, n in enumerate(notes("Bb3 F4 Bb4 D5 F5 Bb5 D6")):
            y = Hull.bowed(n, 4.4, 1, .8 + .2 * j)
            x.add(y * env(len(y), .08, 1.8), at, .24, -.8 + .27 * j)
            z = inst("vibow", max(n, 57), 6.0, .5, .3, .05, 3)
            x.add(z * env(len(z), .05, 2.4), at, .26, .8 - .27 * j)
            x.add(inst("organloud", max(36, n - 12), 5.6, .5, .3, .10, 2.6) * env(int(5.6 * SR), .10, 2.0), at, .15)
        for j, t0 in enumerate((2.4, 3.3, 4.4)):  # it settles, far below
            x.add(cut(MISC + ("metal_hit6.wav", "metal_hit8.wav", "metal_hit7.wav")[j], 0, 1.8, on=True, pitch=-3, lp=900, out=1), t0, .16, r(-.8, .8), 3)
        return x.out(.60, "long", 2.2)

    def wrong(k):
        x = Mix(1.4)
        x.add(cut(MISC + ("metal_hit6.wav", "metal_hit8.wav", "metal_hit9.wav", "metal_hit11.wav")[k], 0, .7, on=True, pitch=-4, lp=1300, out=.3), 0, .75)
        for n in ((53, 54), (52, 53), (54, 55), (51, 52))[k]:
            y = speed(Hull.bowed(n + 6, 1.1, 1, 1.6), np.interp(np.arange(int(.56 * SR)), [0, .12 * SR, .56 * SR], [1.0, .92, .52]))
            x.add(filt(np.tanh(2.2 * y), "low", 1600) * np.interp(np.arange(len(y)), [0, .02 * SR, .4 * SR, len(y)], [.4, 1, .8, .1]), .02, .52, r(-.5, .5))
        x.add(cut(MISC + "brick_scrape2.wav", 0, .5, pitch=-10, lp=800, on=True), .10, .40)
        x.add(thud(44, .16), .40, .95)
        return x.out(.20, "near", .55)


@theme("organ", "Not how space works", "The chapel below the car park", "A real pipe organ, somewhere it can’t be. Amen, one stop fuller each time.", "Its bellows give out in the middle of a chord.")
class Organ:
    def right(i, k):
        up, low = fig(i, k)
        x = Mix(3.0)
        n = int(.09 * SR)
        x.add(filt(noise(.09), "band", [300, 2600]) * np.linspace(1, 0, n), 0, .10)
        for t0, nn, last in steps(up):
            y = inst("organ", nn, .62 + .04 * i if last else .14, .5, .35, .012, .30 if last else .05)
            x.add(y, t0, .80 if last else .60, .1)
            if last and i > 3:
                x.add(inst("organ", nn + 12 if nn < 84 else nn, .60, .5, .35, .012, .30), t0, .30)
            if last:
                x.add(inst("chime", nn, 1.8, .24), t0)
        land = steps(up)[-1][0]
        for j, nn in enumerate(low):
            x.add(inst("organ", nn, .66 + .04 * i, .5, .35, .016, .34), land, .36 + .015 * i, -.4 + .25 * j)
        if i > 5:
            x.add(inst("organloud", low[0] - 12, .7, .5, .35, .02, .35), land, .22)
        return x.out(.42 + .02 * i, "long", 1.6)

    def tenth(k):
        x = Mix(7.5)
        for ch, t0, sec in (("Eb3 Bb3 Eb4 G4 Bb4 Eb5 G5", 0, .24), ("F3 A3 C4 F4 A4 C5 F5", .25, .24), ("Bb2 F3 Bb3 D4 F4 Bb4 D5 F5 Bb5" if k == 0 else "Bb2 F3 Bb3 D4 F4 Bb4 F5 Bb5 D6", .50, 2.6)):
            for j, nn in enumerate(notes(ch)):
                x.add(inst("organloud", nn, sec, .5, .35, .012, .06 if sec < 1 else 1.2), t0, .30, -.6 + .16 * j)
                x.add(inst("organ", nn + 12 if nn < 82 else nn, sec, .5, .35, .012, .06 if sec < 1 else 1.2), t0, .24, .6 - .16 * j)
        for j, nn in enumerate(notes("Bb4 F5 D5 Bb5")):
            x.add(inst("tubular", nn if nn < 77 else nn - 12, 3.2, .30), .54 + .16 * j, .8, .4)
        for ch, t0 in (("Eb4 G4 Bb4", 3.15), ("D4 F4 Bb4", 3.85)):  # amen
            for nn in notes(ch):
                x.add(inst("organ", nn, .68 if t0 < 3.5 else 1.9, .5, .35, .02, .3 if t0 < 3.5 else 1.0), t0, .22)
        return x.out(.60, "long", 2.0)

    def wrong(k):
        x = Mix(1.3)
        ch = (("Bb2", "B2", "E3", "F3", "B3"), ("A2", "Bb2", "Eb3", "E3", "Bb3"), ("B2", "C3", "F3", "Gb3", "C4"), ("Ab2", "A2", "D3", "Eb3", "A3"))[k]
        n = int(.60 * SR)
        c = np.interp(np.arange(n), [0, .10 * SR, .25 * SR, n], [1, .99, .86, .52])
        for j, nn in enumerate(ch):
            y = speed(inst("organloud", nn, 1.0, .5, .35, .008, .1), c)
            x.add(filt(y, "low", 900) * np.interp(np.arange(len(y)), [0, .15 * SR, len(y)], [1, .9, .05]), 0, .42, -.5 + .25 * j)
        x.add(filt(noise(.6), "band", [250, 1500]) * np.interp(np.arange(n), [0, .1 * SR, n], [.1, .7, 1]) * np.linspace(1, .5, n), .04, .06)
        x.add(cut(HIT + "impactWood_heavy_*.ogg", pitch=-8, lp=900, on=True), .56, .7)
        return x.out(.18, "near", .5)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    want = sys.argv[2].split(",") if len(sys.argv) > 2 else list(THEMES)
    for key in want:
        c = THEMES[key]["make"]
        THINGS[0], BED[0] = 1.8, .6
        for take in range(2):
            for step in range(9):
                nm = f"{key}_right_{step + 1}{'ab'[take]}"
                seed(nm)
                save(nm, c.right(step, take), -14.8 + .30 * step, ring=.40 + .07 * step)
        THINGS[0], BED[0] = 1.4, .9
        for take in range(2):
            nm = f"{key}_tenth_{'ab'[take]}"
            seed(nm)
            save(nm, c.tenth(take), -10.8)
        THINGS[0], BED[0] = 1.0, 1.0
        for take in range(4):
            nm = f"{key}_wrong_{take + 1}"
            seed(nm)
            save(nm, c.wrong(take), -17.0)
