"""Right, and the tenth in a row, once more, for the twenty-seven themes of make_themes.py (their wrong answers stay): D114.

    SAMPLES=/path/to/libraries python tools/sounds/make_events.py OUT [theme,theme]

He said (27 Dec 2026): the descriptions were great, and what came was a chime; he'd never have guessed. So the rule here is that
the thing itself is the sound, recorded wherever there is a recording, and nothing plays a chord on top of it. A note is heard
only where the thing makes one (a lift's bell, a piano, a music box, an organ). Quick sketches to choose a direction from: three
stages of right (1 to 3, 4 to 6, 7 to 9 in a row) and one tenth each. The theme he chooses gets its nine steps afterwards.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from palette import ESC, IDX, MISC, SR, T, V, H, Mix, ah, cut, env, fade, filt, hz, inst, load, loud, m, noise, notes, opening, pick, r, save, seed, semis, small, speed, sweep, thud, tts, whisper  # noqa: E402
from make_themes import Ice, MusicBox, Stairs, Strings, THEMES  # noqa: E402

RPG, HIT, CAS, JIN, OGA = IDX + "rpg-audio/", IDX + "impact-sounds/", IDX + "casino-audio/", IDX + "music-jingles/", IDX + "oga-rpg-pack/RPG Sound Pack/"
SS, STRUCK, DRUM = "ss14/Resources/Audio/", V + "Idiophones/Struck Idiophones/", V + "Membranophones/Struck Membranophones/"
RIGHT, TENTH, SAYS, TELLS = {}, {}, {}, {}


def right(key, says):
    def keep(f):
        RIGHT[key], SAYS[key] = f, says
        return f
    return keep


def tenth(key, says):
    def keep(f):
        TENTH[key], TELLS[key] = f, says
        return f
    return keep


def long(path, a, sec, inn=.03, out=.3, pitch=0, hp=None, lp=None):
    """A stretch of a place: birds, a crowd, the sea."""
    return cut(path, a, a + sec * 2 ** (pitch / 12), pitch=pitch, inn=inn, out=out, hp=hp, lp=lp)


CROWD, CHEER, CLAPS = ESC + "3-130330-A-*.wav", ESC + "5-221568-A-*.wav", ESC + "1-115920-B-*.wav"
BIRDS, SEA, CRICKETS = ESC + "4-223127-A-*.wav", ESC + "4-204618-A-*.wav", ESC + "5-210540-A-*.wav"
OUTSIDE = ((CRICKETS, .5, None), (BIRDS, 1.6, 500), (SEA, .5, None))


# ================================================================ doors and corridors
def door_opens(x, at, v=1.0, pan=0.0, pitch=0, wet=.6):
    x.add(cut(RPG + "metalLatch.ogg", on=True, pitch=pitch - 2), at, .55 * v, pan, wet)
    x.add(cut(RPG + pick("doorOpen_1.ogg", "doorOpen_2.ogg"), .08, None, pitch=pitch), at + .03, .75 * v, pan, wet)
    x.add(cut(SS + "Effects/door_open.ogg", .04, .7, pitch=pitch), at + .05, .45 * v, pan, wet)


@right("door", "A latch, hinges, and it’s outside in there: a summer night, later birds, later the sea.")
def f(s):
    x = Mix(2.4)
    door_opens(x, 0)
    f, a, hp = OUTSIDE[s]
    y = long(f, a, 2.0, .02, .9, hp=hp)
    x.add(opening(y, .10, .42, 350), .10, (.55, .80, .75)[s], .1, .1)
    x.add(filt(noise(2), "band", [300, 5000]) * env(int(2 * SR), .3, .6), .12, .05, 0, .1)
    return x.out(.10, "near", .6)


@tenth("door", "Every door down the corridor opens, one after another, each onto somewhere else.")
def f():
    x = Mix(5.5)
    for j, (f, a, hp) in enumerate(OUTSIDE + ((ESC + "4-181563-A-*.wav", .5, None), (CLAPS, .1, None), (CHEER, 0, None))):
        t0, pan = .17 * j, (-1) ** j * .7
        door_opens(x, t0, .8, pan, j * .6)
        n = 5.0 - t0
        y = np.tile(load(f)[int(a * SR):int((a + 1.4) * SR)], 4)[:int(n * SR)]
        x.add(opening(fade(loud(y), .02, 1.8), .05, .3, 350), t0 + .08, (.35, .55, .5, .4, .55, .75)[j], pan, .3)
    return x.out(.16, "long", 1.0)


def doors_slide(x, at, v=1.0):
    x.add(cut(SS + "Machines/windoor_open.ogg", 0, 1.1, pitch=-9, lp=4200), at, .50 * v, 0, .5)
    x.add(cut(SS + "Machines/airlock_open.ogg", .25, 1.0, pitch=-5, lp=2600), at + .04, .35 * v, 0, .5)
    x.add(cut(HIT + "impactMetal_medium_*.ogg", on=True, b=.2, pitch=-8, lp=1800), at + .62, .35 * v)


def ding(v=1.0, n=88):
    t = T(int(1.6 * SR))
    f = hz(n)
    return v * fade(np.exp(-t / .38) * (np.sin(2 * np.pi * f * t) + .28 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t / .08) + .1 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t / .02)), .0008, .2)


def muzak(k, sec, v=1.0, a=0.0):
    return v * small(long(JIN + "jingles_%s.ogg" % k, a, sec, .01, .4), 260, 3800, 1.4)


@right("lift", "One ding. The doors roll open, and further up there’s lift music.")
def f(s):
    x = Mix(2.6)
    x.add(filt(sweep(66, 98, .16, 1, .7, (1, .7, .5, .4)), "low", 1500), 0, .30)
    x.add(H.clunk(.8), .08, .45)
    x.add(ding(1, 88), .10, .55, .1, .5)
    doors_slide(x, .30)
    if s:
        x.add(opening(muzak(("", "SAX07", "SAX12")[s], 1.8), .05, .5, 350), .45, .55 + .25 * s, 0, .4)
    return x.out(.16, "near", .7)


@tenth("lift", "All the way up, two dings, and the doors open on music and people clapping.")
def f():
    x = Mix(5.6)
    n = int(.95 * SR)
    x.add(filt(sweep(50, 190, .95, 1, .9, (1, .7, .5, .4, .3)), "low", 1800) * np.linspace(.4, 1, n), 0, .42)
    for j in range(7):
        x.add(H.tick(1500 + 90 * j, .6), .05 + .125 * j, .5)
    x.add(cut(MISC + "chain_loop.wav", .2, 1.1, pitch=-6, lp=2500), 0, .12)
    x.add(H.clunk(1), .95, .7)
    x.add(ding(1, 88), 1.0, .6)
    x.add(ding(1, 88), 1.28, .6)
    doors_slide(x, 1.45)
    x.add(opening(muzak("SAX16", 3.4), .05, .6, 300), 1.6, .95, 0, .4)
    x.add(opening(fade(loud(np.tile(load(CROWD)[:int(2.2 * SR)], 2)[:int(3.4 * SR)]), .02, 1.6), .05, .6, 300), 1.65, .45, 0, .4)
    return x.out(.20, "near", .9)


def pa(x, at, y, v=1.0):
    y = small(y, 380, 3600, 2.4)
    for d, g, p in ((0, 1, .1), (.11, .32, -.6), (.23, .18, .6), (.38, .1, -.3)):
        x.add(y, at + d, v * g, p)


def pingpong(x, at, times=1, v=1.0):
    """What a Japanese quiz show says when you're right."""
    for j in range(times):
        for q, n in ((0, 88), (.125, 84)):
            t = T(int(.55 * SR))
            y = (np.sin(2 * np.pi * hz(n) * t) + .35 * np.sin(2 * np.pi * 3 * hz(n) * t)) * np.exp(-t / .14)
            pa(x, at + .27 * j + q, fade(y, .001, .05), v)


@right("tannoy", "ピンポン! The quiz-show sound for a right answer, from a loudspeaker in an empty station. Later it says so, too.")
def f(s):
    x = Mix(2.8)
    x.add(small(thud(120, .03), 200, 2000), 0, .35)
    x.add(filt(noise(1.6), "band", [900, 4200]) * env(int(1.6 * SR), .01, .5), 0, .05)
    pingpong(x, .03, 1 if s == 0 else 2, .60)
    if s == 2:
        pa(x, .60, tts("正解", 2), .75)
    return x.out(.34, "long", 1.0)


@tenth("tannoy", "The quiz bell goes wild, and the loudspeaker congratulates you to an empty hall.")
def f():
    x = Mix(6.5)
    x.add(small(thud(120, .03), 200, 2000), 0, .35)
    pingpong(x, .03, 4, .55)
    pa(x, 1.25, tts("十問、連続、正解です", 2, 1.15), .80)
    x.add(fade(loud(np.tile(load(CROWD)[:int(2.2 * SR)], 2)[:int(3 * SR)]), .4, 1.6), 3.0, .40, 0, 2)
    x.add(filt(noise(6), "band", [900, 4200]) * env(int(6 * SR), .01, 2.5), 0, .035)
    return x.out(.40, "long", 1.4)


@right("arcade", "Coin in, credit. Then an extra life. Then a bonus.")
def f(s):
    x = Mix(2.2)
    x.add(cut(OGA + "inventory/coin3.wav", on=True), 0, .55, .3)
    x.add(cut(HIT + "impactMetal_light_*.ogg", on=True, b=.12, pitch=3), .07, .35, .3)
    f = (SS + "Effects/Arcade/player_heal.ogg", JIN + "jingles_NES03.ogg", JIN + "jingles_NES09.ogg")[s]
    x.add(long(f, 0, 1.6, .001, .3), .12, .80, 0, .8)
    return x.out(.22, "long", .7)


@tenth("arcade", "Jackpot. Coins pour out, and the other machines wake up.")
def f():
    x = Mix(5.5)
    x.add(long(SS + "Effects/Arcade/win.ogg", 0, 2.2, .001, .2), 0, .80)
    for j in range(30):
        x.add(cut(pick(CAS + "chips-collide-*.ogg", CAS + "chips-stack-*.ogg", OGA + "inventory/coin2.wav"), on=True, b=.3, pitch=r(-2, 3)), .5 + .085 * j + r(0, .03), .40, r(-.5, .5))
        if j % 3 == 0:
            x.add(cut(HIT + "impactTin_medium_*.ogg", on=True, b=.14), .55 + .085 * j, .25, r(-.3, .3))
    for t0, f, p in ((1.1, "NES05", -.9), (1.9, "NES12", .9), (2.8, "NES01", -.7)):  # the others wake up
        x.add(long(JIN + "jingles_%s.ogg" % f, 0, 1.5, .001, .3, lp=2500), t0, .30, p, 2.5)
    return x.out(.28, "long", 1.0)


def tube(x, at, v=1.0, pan=0.0, wet=1.0, pitch=0):
    x.add(cut(SS + "Machines/light_tube_on.ogg", 0, .45, pitch=pitch), at, .75 * v, pan, wet)
    for j in range(3):
        x.add(cut(HIT + "impactGlass_light_*.ogg", on=True, b=.05, pitch=6 + pitch), at + .035 * j + r(0, .012), .28 * v, pan, wet)


@right("tubes", "A fluorescent tube stutters and catches. Then three of them, then the whole ceiling.")
def f(s):
    x = Mix(2.0)
    if s == 2:
        x.add(H.clunk(1.0), 0, .8)
        x.add(cut(HIT + "impactMetal_heavy_*.ogg", on=True, b=.25, pitch=-3), 0, .5)
    k = (1, 3, 7)[s]
    for j in range(k):
        tube(x, .02 + (.11, .115, .085)[s] * j, 1 - .07 * j, 0 if k == 1 else -.7 + 1.4 * j / (k - 1), .6 + .25 * j, .5 * j)
    y = long(SS + "Ambience/Objects/light_hum.ogg", 3, 1.7, .1, .9)
    x.add(y, .10, .07 + .03 * s, 0, .3)
    return x.out(.12, "long", .7)


@tenth("tubes", "The mains go in, the whole corridor lights up, and an old radio comes back on.")
def f():
    x = Mix(5.5)
    x.add(H.clunk(1.0), 0, .95)
    x.add(cut(HIT + "impactMetal_heavy_*.ogg", on=True, pitch=-5), 0, .7)
    x.add(filt(sweep(38, 117, .8, 1, .8, (1, .7, .5, .4, .3)), "low", 1800), .05, .30)
    for j in range(12):
        tube(x, .14 + .072 * j, 1 - .05 * j, (-1) ** j * (.75 - .05 * j), .6 + .2 * j, .3 * j)
    y = muzak("STEEL08", 3.0)  # and with the power, everything that was on comes back on
    x.add(speed(y, np.interp(np.arange(int(3.2 * SR)), [0, .5 * SR, 3.2 * SR], [.35, 1, 1])), 1.05, .70, -.4, 1.5)
    x.add(long(SS + "Ambience/Objects/light_hum.ogg", 3, 4, .3, 1.6), .5, .25, 0, .3)
    return x.out(.26, "long", 1.0)


# ================================================================ water and glass
def clink(x, at, v=1.0, pan=0.0):
    x.add(cut(HIT + "impactGlass_light_*.ogg", on=True), at, .55 * v, pan)
    x.add(cut(SS + "Construction/place_glass_%d.ogg" % pick(1, 2, 3), on=True), at, .55 * v, pan)
    n = pick(76, 77, 79, 81)
    x.add(inst("wine", n, .9, .5, 1.0, .002, .5) * env(int(.9 * SR), .002, .22), at, .35 * v, pan)


def rub(n, sec, v=1.0, up=1.5):
    """A finger going round: it takes hold, slips a little, and sings."""
    k = int(sec * SR)
    y = inst("wine", n, sec * 1.2, .5, .1, .04, .4)
    y = speed(y, 2 ** ((-up * np.exp(-T(k) / .12) + .10 * np.sin(2 * np.pi * 5.2 * T(k))) / 12))[:k]
    w = 1 + .30 * np.sin(2 * np.pi * 3.4 * T(len(y)))
    skin = filt(noise(sec), "band", [2500, 6500])[:len(y)] * (.5 + .5 * np.sin(2 * np.pi * 3.4 * T(len(y)))) * .05
    return v * fade((y * w + skin) * env(len(y), .05, sec * .5), .01, .2)


@right("glasses", "Two glasses touch: cheers. A wet finger makes one sing, then two.")
def f(s):
    x = Mix(2.4)
    clink(x, 0, 1, -.2)
    if s == 0:
        x.add(rub(77, 1.6, .8), .10, .7, .2)
    if s >= 1:
        x.add(rub(74, 1.9, .8), .06, .7, -.3)
        x.add(rub(79, 1.8, .8), .22, .7, .4)
    if s == 2:
        clink(x, .16, .9, .4)
        clink(x, .30, .9, 0)
        x.add(cut(ESC + "3-108451-A-*.wav", .4, 1.6, out=.4), .45, .30, .2)
    return x.out(.14, "near", .7)


@tenth("glasses", "乾杯! A whole table touches glasses, and there’s nobody at it.")
def f():
    x = Mix(5.0)
    for j, (h, sp) in enumerate(((2, 1.0), (-4, .95), (5, 1.08), (-8, .9))):
        x.add(tts("乾杯", h, sp), .02 + .018 * j, .42, -.6 + .4 * j, 1.2)
    for j in range(9):
        clink(x, .62 + .075 * j + r(0, .03), .9 - .04 * j, r(-.8, .8))
    x.add(long(ESC + "3-119459-A-*.wav", 1.85, 2.0, .05, .8), 1.2, .38, .4, 1.4)
    x.add(long(ESC + "3-118487-A-*.wav", .95, 1.4, .05, .5), 1.4, .32, -.5, 1.4)
    x.add(cut(ESC + "3-108451-A-*.wav", .4, 2.4, out=.5), 1.6, .25, -.1)
    for j, n in enumerate((70, 74, 77, 82)):
        x.add(rub(n, 3.6, .8), .9 + .15 * j, .40, -.6 + .4 * j)
    return x.out(.22, "near", 1.0)


def on_glass(x, at, v=1.0, far=False):
    for d in (0, .15):
        y = cut(SS + "Effects/glass_knock.ogg", 0, .35)
        z = cut(HIT + "impactGlass_heavy_*.ogg", on=True, b=.10, pitch=-4)
        if far:  # from in there: duller, and the echo comes first
            q = filt(loud(np.pad(y, (0, max(0, len(z) - len(y)))) + .5 * np.pad(z, (0, max(0, len(y) - len(z))))), "low", 900)
            x.add(fade(q[::-1], .01, .002) * np.linspace(0, 1, len(q)) ** 2, at + d - .20, .5 * v, -.5, 2)
            x.add(q, at + d + .14, .9 * v, -.5, 2)
        else:
            x.add(y, at + d, .85 * v, .4, .4)
            x.add(z, at + d, .40 * v, .4, .4)


@right("mirror", "You knock on the glass, twice. From inside, it knocks back. Later a hand comes through.")
def f(s):
    x = Mix(2.4)
    on_glass(x, 0)
    if s < 2:
        on_glass(x, .42, 1.0, True)
        if s:
            x.add(cut(ESC + "1-30709-A-*.wav", 1.83, 2.5, pitch=-1, lp=2600, out=.3), .80, .45, -.4, .6)
            x.move(cut(SS + "Effects/curtain_openclose.ogg", .1, .5, pitch=9, hp=1500), 1.0, .14, -.5, -.1)
    else:
        w = cut(SS + "Effects/waterswirl.ogg", .16, .9)[::-1]
        x.move(w * np.linspace(0, 1, len(w)), .22, .60, -.8, .2)
        x.move(cut(ESC + "3-164594-A-*.wav", .09, .57), .22 + len(w) / SR - .03, .55, -.2, .3)
        x.add(sweep(180, 620, .7, 1, 1.4, (1, .3)) * np.linspace(0, 1, int(.7 * SR)) ** 2, .22, .16, -.4)
    return x.out(.16, "near", .8)


@tenth("mirror", "Clapping, muffled, behind the glass. Then it’s on your side.")
def f():
    x = Mix(6.0)
    on_glass(x, 0)
    y = np.tile(load(ESC + "2-25293-A-*.wav")[:int(2.8 * SR)], 2)[:int(5.2 * SR)]
    z = np.tile(load(CHEER)[:int(1.5 * SR)], 4)[:int(5.2 * SR)]
    crowd = loud(y) + .5 * loud(z)
    x.move(opening(fade(crowd, .3, 1.6), 1.1, 1.9, 380), .35, .62, -.7, 0, .8)  # clapping, in there; and then it's in here
    w = cut(SS + "Effects/waterswirl.ogg", .16, 1.2)[::-1]
    x.move(w * np.linspace(0, 1, len(w)), 1.2, .65, -.8, .4)
    x.add(cut(ESC + "3-164594-A-*.wav", .09, .57), 1.2 + len(w) / SR - .03, .55)
    on_glass(x, 4.1, .8, True)
    return x.out(.18, "near", 1.0)


@right("pool", "Drops in a big tiled room. Then somebody comes up for air.")
def f(s):
    x = Mix(2.6)
    if s == 0:
        for j, (a, b) in enumerate(((.23, .57), (.72, 1.15), (1.64, 2.05))):
            x.add(cut(ESC + "3-166326-A-*.wav", a, b, pitch=j, hp=350), .17 * j, .80, -.5 + .5 * j, 2)
    else:
        w = cut(ESC + "2-122763-B-*.wav", .1, .5, pitch=-3, lp=900)
        x.add(w * np.linspace(.3, 1, len(w)), 0, .40)
        x.add(cut(SS + "Effects/Fluids/splash.ogg", .08, .95), .06, .80, 0, 1.5)
        x.add(cut(ESC + "3-164595-A-*.wav", 0, .6), .06, .45, .2, 1.5)
        x.add(cut(SS + "Effects/Gasp/gasp_%s.ogg" % ("female1" if s == 1 else "male1")), .22, .95, 0, 1.0)
        for j in range(3):
            x.add(cut(ESC + "3-166326-A-*.wav", 1.64, 2.05, pitch=2 * j, hp=350), .85 + .19 * j, .35, r(-.7, .7), 2)
        if s == 2:
            x.add(cut(SS + "Voice/Human/womanlaugh.ogg"), .95, .55, .2, 2)
    return x.out(.46, "long", 1.2)


@tenth("pool", "Running feet, a big dive, quiet under water, and up again, laughing.")
def f():
    x = Mix(6.0)
    for j in range(4):  # running along the edge
        x.add(cut(ESC + "1-51147-A-*.wav", .1 + .4 * j, .4 + .4 * j, on=True), .11 * j, .60, -.9 + .25 * j, 2)
    x.add(cut(ESC + "4-174797-A-*.wav", .85, 1.8), .55, .9, 0, 1.6)
    x.add(cut(SS + "Effects/Fluids/splash.ogg", .05, 1.0, pitch=-4), .55, 1.0, 0, 1.6)
    under = long(SS + "Effects/Fluids/slosh.ogg", .1, 1.0, .02, .2, lp=500, pitch=-5)
    x.add(under, .85, .6, 0, .3)
    x.add(cut(MISC + "bubbles.wav", .6, 1.6, pitch=-3, lp=1000), .85, .5)
    x.add(cut(SS + "Effects/Fluids/splash.ogg", .08, 1.0, pitch=2), 1.85, .85, 0, 1.6)
    x.add(cut(SS + "Effects/Gasp/gasp_female1.ogg"), 1.98, .85, 0, 1.2)
    x.add(long(ESC + "3-118487-A-*.wav", .95, 1.4, .02, .4), 2.5, .60, .1, 2)
    x.add(long(CHEER, 0, 1.5, .05, .7), 2.7, .40, -.4, 3)
    return x.out(.48, "long", 1.6)


@right("ice", "A step on a frozen lake, and the ice answers: that long, falling laser note, for miles.")
def f(s):
    x = Mix(3.0)
    x.add(cut(HIT + "footstep_snow_*.ogg", on=True), 0, .80, 0, .4)
    x.add(cut(HIT + "impactMining_*.ogg", on=True, b=.12, pitch=3), .02, .40, 0, 1)
    for j in range((1, 3, 5)[s]):
        x.add(Ice.pew(pick(58, 60, 62) + 5 * j, 1.0, .8, 45), .08 + .13 * j, .75 - .08 * j, (0, -.8, .8, -.5, .5)[j], 3)
        x.add(Ice.pew(pick(46, 48) + 5 * j, 1.0, .8, 70), .10 + .13 * j, .40 - .04 * j, (0, -.8, .8, -.5, .5)[j], 3)
    return x.out(.22, "long", 1.6)


@tenth("ice", "The whole lake sings, from one shore to the other.")
def f():
    x = Mix(6.5)
    for j in range(5):
        x.add(cut(HIT + "footstep_snow_*.ogg", on=True), .15 * j, .70, .1 * (-1) ** j, .4)
    for j in range(22):
        t0 = .55 + .13 * j + r(-.05, .05)
        x.add(Ice.pew(r(48, 78), 1.2, .8, r(30, 90)), t0, .62 * (1 - j / 34), r(-.95, .95), 3)
    x.add(long(SS + "Ambience/ambinice.ogg", 0, 5.0, .3, 2.0), .6, .45, 0, 1)
    for t0 in (1.0, 2.6):
        x.add(sweep(210, 46, 1.4, 1, .5, (1, .5, .2), .5), t0, .55, r(-.5, .5), 2)
    return x.out(.30, "long", 2.0)


def unbreak(x, land, files, v=1.0):
    for j, (f, sec) in enumerate(files):
        y = cut(f, 0, sec, on=True)[::-1]
        x.move(y * np.linspace(.05, 1, len(y)) ** 1.2, land - len(y) / SR, .75 * v, .8 * (-1) ** j, 0)


@right("unbroken", "A smashed glass in reverse: the pieces rush together, and it stands there. Tap.")
def f(s):
    x = Mix(2.0)
    land = (.38, .50, .62)[s]
    unbreak(x, land, (((SS + "Effects/glass_break1.ogg", .36),), ((MISC + "glass_break7.wav", .48), (MISC + "glass_break4.wav", .40)), ((ESC + "3-203371-A-*.wav", .60), (ESC + "2-173607-A-*.wav", .60), (MISC + "glass_break8.wav", .5)))[s])
    x.add(cut(SS + "Construction/place_glass_1.ogg", on=True), land + .01, .75, 0, .5)
    clink(x, land + .22, .8)
    return x.out(.10, "near", .5)


@tenth("unbroken", "Every window that ever broke, flying back into its frame.")
def f():
    x = Mix(4.6)
    unbreak(x, 1.5, ((ESC + "2-173618-A-*.wav", 1.45), (SS + "Effects/metal_glass_break1.ogg", 1.45), (ESC + "2-112213-B-*.wav", 1.2), (ESC + "4-204777-C-*.wav", 1.2), (ESC + "2-141563-A-*.wav", 1.0)), .8)
    x.add(thud(60, .12), 1.5, .8)
    x.add(cut(HIT + "impactGlass_heavy_*.ogg", on=True, pitch=-5), 1.5, .7)
    x.add(cut(SS + "Voice/Human/female_sigh.ogg", .15, .9), 2.1, .55, .4, .5)
    clink(x, 2.9, 1.0)
    clink(x, 3.05, .8, .3)
    return x.out(.14, "near", .8)


# ================================================================ old things that still work
def boxed(y):
    """A thin wooden box round it."""
    return loud(y + .9 * filt(y, "band", [500, 900]) + .5 * filt(y, "band", [1500, 2300]))


def tines(run, g, sag=0.0):
    y = np.zeros(int((g * len(run) * 1.4 + 2) * SR))
    for j, n in enumerate(run):
        t0 = g * j + sag * j * j
        if n:
            H.put(y, inst("kalimba", n, 1.3, .7), t0)
            H.put(y, inst("glock", n + 12, .5, .10), t0)
        H.put(y, H.tick(3300 + r(-300, 300), .5) * .16, t0 + g * .45)
    return y


@right("musicbox", "Somebody winds it, three clicks, and it plays the next bit of its tune. Only that, nothing round it.")
def f(s):
    x = Mix(2.6)
    x.add(cut(STRUCK + "Ratchet/Ratchet1_Crank_rr1_Mid.wav", 0, .17, on=True, pitch=2), 0, .55, .3)
    run = notes(("D5 F5 Bb5", "Bb5 A5 Bb5 F5 G5", "Bb5 C6 D6 Bb5 F5 G5 Bb5")[s])
    x.add(boxed(tines(run, (.15, .125, .11)[s])), .22, .75, 0, .5)
    return x.out(.06, "near", .4)


@tenth("musicbox", "Wound right up, and it plays its tune to the end, slower and slower.")
def f():
    x = Mix(7.0)
    x.add(cut(RPG + "creak1.ogg", .1, .6, pitch=3), 0, .35)
    for j in range(2):
        x.add(cut(STRUCK + "Ratchet/Ratchet1_Crank_rr%d_Mid.wav" % (1 + 2 * j), 0, .2, on=True, pitch=2), .30 + .22 * j, .5, .3)
    run = [m(n) if n != "." else 0 for n in "F5 . D5 F5 Bb5 . A5 Bb5 C6 . Bb5 G5 F5 . D5 F5 G5 . F5 Eb5 D5 F5 C5 A4 Bb4 . . D5 Bb4".split()]
    x.add(boxed(tines(run, .150, .0016)), .80, .80, 0, .6)
    return x.out(.10, "near", .8)


def cuckoo(x, at, v=1.0, pan=0.0, up=0):
    x.add(cut(HIT + "impactWood_light_*.ogg", on=True, pitch=3), at - .05, .45 * v, pan)
    for d, n, L in ((0, 77, .17), (.23, 73, .26)):
        y = inst("flute", n + up, L + .1, .8, .06, .02, .06)
        x.add(y + .25 * filt(noise(len(y) / SR), "band", [600, 1600]) * env(len(y), .01, .1), at + d, .70 * v, pan)


def tock(j, v=1.0, pitch=0):
    a = ((.76, .83), (1.16, 1.24), (1.55, 1.64), (1.96, 2.02), (3.13, 3.20), (3.55, 3.61))[j % 6]
    y = cut(ESC + "1-42139-A-*.wav", *a, pitch=pitch)
    z = cut(ESC + "5-208624-A-*.wav", (.24, .55)[j % 2], (.34, .64)[j % 2], hp=600)
    q = np.zeros(max(len(y), len(z)))
    q[:len(y)] += y
    q[:len(z)] += .6 * z
    return v * loud(q)


@right("clock", "A stopped clock starts: tick, tock. And the cuckoo comes out.")
def f(s):
    x = Mix(2.6)
    if s:
        x.add(cut(STRUCK + "Ratchet/Ratchet2_Crank_v1_rr1_Mid.wav", 0, .14, on=True, pitch=-3), 0, .40)
    for j in range(8):
        x.add(tock(j), .02 + .21 * j, .70 - .04 * j, .15 * (-1) ** j)
    for j in range((1, 1, 2)[s]):
        cuckoo(x, .30 + .60 * j, (.7, 1, 1)[s], .2)
    return x.out(.12, "near", .6)


@tenth("clock", "All the clocks strike at once, and the church outside joins in late.")
def f():
    x = Mix(6.0)
    for j in range(24):
        x.add(tock(j), .02 + .21 * j, .5, .2 * (-1) ** j)
    x.add(long(ESC + "2-102435-A-*.wav", 0, 2.2, .005, .3), .45, .55, -.5, .7)
    for j in range(5):
        cuckoo(x, .75 + .62 * j, .85, .5, (0, 0, 2, 0, -3)[j])
    x.add(cut(ESC + "1-35687-A-*.wav", 1.1, 4.9, out=1.0), 1.0, .5)
    for j in range(4):  # and the church outside, a moment late
        x.add(cut(SS + "Effects/church_bell%d.ogg" % (1 + j % 4), out=.5, pitch=-5), 1.3 + .85 * j, .55, .8, 3)
    x.add(cut(ESC + "3-170383-A-*.wav", 2.26, 4.9, out=.6), 1.9, .40, -.7)
    return x.out(.26, "long", 1.4)


def upright(x, score, v=1.0, wall=1.0):
    """score: (when, notes, how long). Played on the old upright, behind a wall."""
    y = np.zeros(x.n)
    for t0, ns, L in score:
        for j, n in enumerate(notes(ns)):
            H.put(y, inst("knight", n, L, .55 * r(.85, 1), rel=.12), t0 + r(0, .010) + .004 * j)
    y = y * (1 - wall) + wall * 2.2 * filt(y, "low", 1500, 2)
    x.add(y, 0, v, -.25)


@right("piano", "Somebody practises in there. When you’re right, they get the phrase right.")
def f(s):
    x = Mix(2.6)
    upright(x, (((0, "A4", .1), (.07, "Bb4 D5 F5", .30), (.36, "Bb3 Bb4 D5 Bb5", 1.2)),
                ((0, "F5 Bb3", .16), (.14, "Gb5", .1), (.21, "G5 D4 F4", .2), (.38, "Bb5 Bb2", .2), (.55, "G5 D4 F4", .16), (.72, "D5 F5 Bb5 Bb2", 1.0)),
                ((0, "Bb2 D5 Bb5", .2), (.12, "C6", .1), (.21, "Db6 F4 Ab4", .14), (.29, "D6", .2), (.42, "F2 Bb5", .2), (.54, "G5 F4 A4", .2), (.66, "Bb5", .12), (.78, "Bb2 Bb3 D5 F5 Bb5", 1.1)))[s], 1.0, (.9, .6, .3)[s])
    return x.out((.40, .30, .22)[s], "near", .8)


@tenth("piano", "The door is open now: a whole ragtime, and one person clapping.")
def f():
    x = Mix(6.4)
    b = .165
    bass = "Bb2 . D4.F4 . F2 . D4.F4 . Bb2 . D4.F4 . D3 . F4.Bb4 . Eb3 . G4.Bb4 . E3 . G4.Db5 . F2 . D4.F4 . Bb2".split()
    top = "F5 Gb5 G5 Bb5 . G5 Bb5 . D6 Bb5 G5 F5 . D5 F5 . G5 Ab5 A5 C6 . Bb5 G5 Bb5 F5 D5 C5 D5 Bb5.D5.F5".split()
    score = [(b * j, n.replace(".", " "), .20 if j < 28 else 1.4) for part in (bass, top) for j, n in enumerate(part) if n != "."]
    upright(x, score, 1.0, .25)
    x.add(cut(ESC + "1-51805-B-*.wav", 2.91, 3.32, pitch=2), 5.05, .16, -.5)
    x.add(cut(SS + "Effects/Emotes/clap3.ogg", 0, 1.1), 5.25, .45, .5, 1.4)
    return x.out(.24, "near", .9)


def rewind(sec):
    y = load(JIN + "jingles_SAX05.ogg")
    v = tts("おもいだす、しずか、やくそく、あかり")
    n = int(sec * SR)
    y = speed(loud(v), np.linspace(2.4, 4.2, n))[:n][::-1]
    return small(y * 1.0, 500, 5200, 2.0)


@right("tape", "The tape squeals backwards, clunk, and then it plays: some old show, just at the good part.")
def f(s):
    x = Mix(2.8)
    y = rewind(.26)
    x.add(y, 0, .45, .2)
    at = .28
    x.add(cut(RPG + "metalClick.ogg", on=True, pitch=-3), at, .55)
    x.add(H.clunk(.8), at, .55)
    z = small(long(JIN + "jingles_%s.ogg" % ("PIZZI05", "PIZZI07", "SAX03")[s], 0, 2.0, .001, .4), 160, 4600, 1.6)
    n = int(1.9 * SR)
    z = speed(z, np.interp(np.arange(n), [0, .10 * SR, n], [.55, 1, 1]) * (1 + .006 * np.sin(2 * np.pi * 1.7 * T(n)) + .003 * np.sin(2 * np.pi * 8 * T(n))))
    x.add(z, at + .03, .95)
    x.add(filt(noise(2.2), "band", [2500, 9000]) * env(int(2.2 * SR), .03, 1.0), at, .035)
    return x.out(.08, "near", .5)


@tenth("tape", "A long rewind. よくできました, says the tape, and the audience claps.")
def f():
    x = Mix(6.0)
    x.add(rewind(.75), 0, .5, .2)
    at = .80
    x.add(cut(RPG + "metalClick.ogg", on=True, pitch=-3), at, .6)
    x.add(H.clunk(.9), at, .6)
    n = int(4.6 * SR)
    wow = np.interp(np.arange(n), [0, .12 * SR, n], [.55, 1, 1]) * (1 + .006 * np.sin(2 * np.pi * 1.7 * T(n)))
    y = np.zeros(n)
    H.put(y, tts("よくできました", -3, 1.0) * .9, .15)  # it has your name on it, and this is what it says
    H.put(y, loud(np.tile(load(CROWD)[:int(2.2 * SR)], 2)) * .8, 1.35)
    H.put(y, long(JIN + "jingles_SAX10.ogg", 0, 3, .001, .4) * .8, 1.6)
    x.add(small(speed(y, wow), 160, 4600, 1.6), at + .03, 1.0)
    x.add(filt(noise(5), "band", [2500, 9000]) * env(int(5 * SR), .03, 2.5), at, .035)
    x.add(cut(RPG + "metalClick.ogg", on=True, pitch=-5), 5.3, .5)
    return x.out(.08, "near", .5)


def on_the_line(y):
    return small(y, 420, 3100, 2.6)


@right("phone", "It rings once, somebody picks up: はい！ Later they add more.")
def f(s):
    x = Mix(2.6)
    x.add(cut(SS + "Machines/double_ring.ogg", 0, .40 if s else .30, out=.06), 0, .70, .5, 1.2)
    at = .46 if s else .36
    x.add(cut(HIT + "impactPlate_light_*.ogg", on=True, b=.12, pitch=-3), at, .55, -.1, .3)
    x.add(cut(HIT + "impactPlank_medium_*.ogg", on=True, b=.08, pitch=5), at + .03, .30, -.1, .3)
    x.add(on_the_line(tts(("はい", "はい、はい", "正解")[s], 3, 1.1)), at + .12, .85, -.2, .15)
    x.add(small(filt(noise(1.2), "band", [500, 3000]) * env(int(1.2 * SR), .02, .5)), at + .05, .05, -.2, .1)
    return x.out(.14, "long", .5)


@tenth("phone", "Every phone in the building rings. You pick up: おめでとうございます!")
def f():
    x = Mix(6.0)
    for j, (t0, p) in enumerate(((0, .5), (.28, -.7), (.52, .9), (.74, -.95), (.95, .2))):
        x.add(cut(SS + "Machines/double_ring.ogg", pitch=(0, 2, -3, 4, -1)[j]), t0, .70 - .08 * j, p, 1 + j)
    at = 1.75
    x.add(cut(HIT + "impactPlate_light_*.ogg", on=True, b=.12, pitch=-3), at, .6, -.1, .3)
    x.add(on_the_line(tts("おめでとうございます", 3, 1.1)), at + .20, .90, -.2, .15)
    x.add(on_the_line(np.tile(load(CHEER)[:int(1.5 * SR)], 2)[:int(2.4 * SR)] * np.linspace(1, .2, int(2.4 * SR))), at + 1.35, .60, -.2, .15)  # there are a lot of them on that line
    x.add(cut(HIT + "impactPlate_light_*.ogg", on=True, b=.12, pitch=-5), at + 3.55, .5, -.1, .3)
    return x.out(.20, "long", .8)


def stamp(x, at, v=1.0, pan=0.0):
    x.add(cut(SS + "Items/Stamp/thick_stamp_sub.ogg", on=True), at, .9 * v, pan, .4)
    x.add(cut(RPG + "bookPlace%d.ogg" % pick(1, 2, 3), on=True, pitch=-2), at, .95 * v, pan, .4)
    x.add(cut(HIT + "impactWood_medium_*.ogg", on=True, b=.12), at, .50 * v, pan, .4)


def typed(x, at, n, g=.052, v=1.0):
    for j in range(n):
        t0 = at + g * j + r(-.008, .008)
        x.add(cut(HIT + "impactMetal_light_*.ogg", on=True, b=.05, pitch=r(3, 7)), t0, .40 * v, r(-.15, .15), .3)
        x.add(cut(HIT + "impactWood_light_*.ogg", on=True, b=.05, pitch=r(3, 6)), t0, .42 * v, r(-.15, .15), .3)


@right("archive", "Stamped: approved. Then a typewriter to the end of its line, and the drawer it goes into.")
def f(s):
    x = Mix(2.2)
    if s == 0:
        x.add(cut(CAS + "card-slide-*.ogg", on=True, b=.2), 0, .55, -.2)
        stamp(x, .20)
    elif s == 1:
        typed(x, 0, 8)
        x.add(cut(SS + "Items/desk_bell_ring.ogg", on=True), .44, .40, .5)
        stamp(x, .72)
    else:
        x.add(cut(CAS + "card-slide-*.ogg", on=True, b=.2), 0, .5, -.2)
        stamp(x, .15)
        stamp(x, .37)
        x.move(cut(CAS + "card-shove-*.ogg", 0, .4, pitch=-7, on=True), .60, .75, -.3, .3)
        x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True), .82, .75, .3)
    return x.out(.14, "long", .5)


@tenth("archive", "Ten forms, stamped faster and faster, and all the drawers slam shut.")
def f():
    x = Mix(5.0)
    t0, d = 0.0, .26
    for j in range(9):  # ten forms, quicker and quicker
        x.add(cut(CAS + "card-slide-*.ogg", on=True, b=.12), t0, .40, -.3)
        stamp(x, t0 + d * .5, .75, .1)
        t0 += d
        d *= .86
    x.add(cut(CAS + "card-shuffle.ogg", on=True, hp=500), t0, .5)
    stamp(x, t0 + .42, 1.2)
    x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True, pitch=-3), t0 + .42, .9)
    x.add(cut(SS + "Items/desk_bell_ring.ogg", on=True), t0 + .80, .55, .5)
    x.move(cut(CAS + "card-shove-*.ogg", 0, .4, pitch=-9, on=True), t0 + 1.2, .8, -.4, .4)
    x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True, pitch=-4), t0 + 1.46, .9, .4)
    for j in range(5):  # and down the room, all the other drawers
        x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True, pitch=-2 - j, lp=2600 - 400 * j), t0 + 1.62 + .11 * j, .55 - .08 * j, .5 + .1 * j, 1.5 + j)
    return x.out(.20, "long", .9)


# ================================================================ things with lungs
@right("breath", "Something close behind you lets its breath go. Haaah. It’s pleased with you.")
def f(s):
    x = Mix(2.6)
    side = (1, -1, 1)[s]
    if s == 0:
        x.add(cut(ESC + "4-194808-A-*.wav", .55, 1.5, pitch=-2, out=.3), 0, .85, 0, .4, side)
    elif s == 1:
        x.add(cut(SS + "Voice/Human/male_sigh.ogg", .48, 1.5, pitch=-3, out=.3), 0, .85, 0, .4, side)
        x.add(filt(tts("うん", -9, .9), "low", 1500), .75, .50, 0, .3, side)
    else:
        x.add(cut(ESC + "1-30709-A-*.wav", 1.83, 2.77, pitch=-5, out=.3), 0, .90, 0, .4, side)
        y = cut(SS + "Voice/Human/manlaugh2.ogg", .6, 1.7, pitch=-7, lp=1500)
        x.add(y, .65, .60, 0, .4, side)
    x.add(filt(noise(1.6), "band", [120, 700]) * np.sin(np.linspace(0, np.pi, int(1.6 * SR))) ** 2, 0, .10, -.5 * side, .5)
    return x.out(.10, "near", .5)


@tenth("breath", "The whole building sighs, and then something laughs, contented.")
def f():
    x = Mix(6.0)
    for j, (f, a, b, p) in enumerate(((ESC + "1-30709-A-*.wav", 1.83, 2.77, -7), (ESC + "4-194808-A-*.wav", .55, 1.5, -5), (SS + "Voice/Human/male_sigh.ogg", .48, 1.5, -8), (SS + "Voice/Human/female_sigh.ogg", .15, .9, -4), (ESC + "2-54961-A-*.wav", .1, 1.6, -9))):
        x.add(cut(f, a, b, pitch=p, out=.5), .10 * j, .60, -.8 + .4 * j, 1.5)
    w = long(SS + "Effects/Weather/wind_4_1.ogg", 1, 2.6, .2, 1.4)
    x.add(w, .1, .85, 0, .6)
    for j, (f, a, b) in enumerate(((ESC + "3-118487-A-*.wav", .95, 2.4), (SS + "Voice/Human/manlaugh2.ogg", .6, 1.7), (ESC + "1-36164-A-*.wav", .0, 1.6))):
        x.add(cut(f, a, b, pitch=-5 - 2 * j, lp=1700, out=.4), 2.2 + .35 * j, .45, (-.7, .7, 0)[j], 2)
    x.add(cut(ESC + "4-207116-A-*.wav", 1.19, 2.95, pitch=-6, out=.5), 4.2, .55, 0, 1.2)
    return x.out(.36, "long", 1.6)


def lub(x, at, v=1.0, f=54):
    """The two halves of one beat, heard from the inside."""
    for d, g, q in ((0, 1, 0), (.17, .78, 9)):
        x.add(thud(f + q, .085, 1, 40), at + d, .95 * v * g, 0, .5)
        x.add(cut(DRUM + "Bass Drum 1/BDrumNew_hit_v3_rr*_Sum.wav", on=True, b=.35, lp=700, pitch=q / 4), at + d, .75 * v * g, 0, .5)
        x.add(cut(HIT + "impactSoft_heavy_*.ogg", on=True, b=.2, lp=900, pitch=-4), at + d, .55 * v * g, 0, .5)


@right("heart", "A heartbeat, close, and stronger with every one in a row. The blood rushes.")
def f(s):
    x = Mix(2.4)
    g = (.62, .50, .40)[s]
    for j in range((2, 2, 3)[s]):
        lub(x, g * j, (.65, .85, 1)[s] * (1 + .1 * j), 50 + 3 * s)
        w = filt(noise(.5), "band", [180, 1200]) * np.sin(np.linspace(0, np.pi, int(.5 * SR))) ** 2
        x.add(w, g * j + .10, .10 + .07 * s, .3 * (-1) ** j)
    if s == 2:
        x.add(cut(SS + "Effects/Gasp/gasp_male2.ogg", .10, .45), .62, .40, 0, .4)
    return x.out(.10, "near", .5)


@tenth("heart", "It races, faster and faster, stops, and you gasp.")
def f():
    x = Mix(5.6)
    t0, g = 0.0, .46
    for j in range(8):
        lub(x, t0, .6 + .06 * j, 50 + 2 * j)
        t0 += g
        g = max(.21, g * .84)
    rush = filt(noise(t0 + .1), "band", [200, 2200]) * np.linspace(0, 1, int((t0 + .1) * SR)) ** 2
    x.add(rush, 0, .32)
    x.add(cut(SS + "Effects/Gasp/gasp_female1.ogg", .05, .45), t0 + .05, 1.0, 0, .5)
    x.add(cut(ESC + "4-194808-A-*.wav", .62, 1.5, out=.3), t0 + .62, .60, 0, .5)
    for j in range(3):
        lub(x, t0 + .55 + .78 * j, .60 - .1 * j)
    return x.out(.14, "near", .7)


@right("strings", "A horror film’s strings, tight as wire, and then they let go. Only strings.")
def f(s):
    x = Mix(2.6)
    hold = (.10, .16, .22)[s]
    knot, goal = (57, 63, 64, 69, 70, 71), notes(("Bb3 D4 F4 Bb4 D5 F5", "Bb3 F4 Bb4 D5 F5 Bb5", "Bb3 F4 Bb4 D5 F5 Bb5")[s])
    for j, (a, g) in enumerate(zip(knot, goal)):
        x.add(Strings.slide("vla" if g < 64 else "vlnf", a, g, 2.2, 1, .10, hold, .45 + .1 * s), 0, .42, -.7 + .28 * j)
    for j, (w, n) in enumerate((("vlntrem", 82), ("vlntrem", 83), ("vlatrem", 76), ("vlatrem", 77))):
        y = inst(w, n, hold + .10, .6, .1, .01, .05)
        x.add(y * np.linspace(.6, 1, len(y)), 0, .42, -.6 + .4 * j)
    for n in (goal[0] - 12, goal[-1]):
        x.add(inst("vcspic" if n < 70 else "vlnspic", n, .6, .8), hold + .09, .60)
    if s == 2:
        x.add(inst("cb", 34, 1.6, .7, .05, .01, .6) * env(int(1.6 * SR), .01, .5), hold + .09, .70)
    return x.out(.24, "long", 1.0)


@tenth("strings", "They climb and climb, and break open into one huge chord.")
def f():
    x = Mix(6.5)
    knot, goal = (45, 46, 57, 58, 63, 64, 69, 70, 71, 72), notes("Bb1 Bb2 F3 Bb3 D4 F4 Bb4 D5 F5 Bb5")
    hold = 1.0
    for j, (a, g) in enumerate(zip(knot, goal)):
        who = "cb" if g < 40 else "vc" if g < 58 else "vla" if g < 66 else "vlnf"
        y = Strings.slide(who, a, g, 5.6, 1, .35, hold, 2.0)
        y[:int(hold * SR)] *= np.linspace(.25, 1, int(hold * SR))
        x.add(y, 0, .34, -.85 + .19 * j)
    for j, n in enumerate((81, 82, 83, 84)):
        y = inst("vlntrem", n, hold + .15, .6, .1, .05, .06)
        x.add(y * np.linspace(.2, 1, len(y)), 0, .45, -.6 + .4 * j)
    x.add(cut(DRUM + "Timpani 1/Roll/Timpani1_Roll_v3_rr1_Sum.wav", .2, 1.4, inn=.6, out=.05), 0, .45)
    x.add(cut(DRUM + "Timpani 1/Hit/Timpani1_Hit_v3_rr*_Sum.wav", 0, 2, on=True, out=.8), hold + .2, .7)
    x.add(cut(STRUCK + "Suspended Cymbal 1/susCymb1_cresc_1.5s.wav", 0, 3.5, out=1.5), 0, .35)
    return x.out(.40, "long", 1.6)


@right("whisper", "はい. Right at your ear. せいかい. At the other one. No music.")
def f(s):
    x = Mix(2.2)
    for j, (w, t0, sd, size) in enumerate(((("はい", 0, 1, 1.0),), (("正解", 0, -1, 1.0),), (("すごい", 0, 1, 1.0), ("すごい", .52, -1, 1.12)))[s]):
        y = whisper(w, size, 1.0)
        x.add(np.tanh(2.0 * y), t0, .95, 0, .22, sd)
        x.add(filt(tts(w, -4, 1.0) * .5, "high", 200), t0, .10, 0, .3, sd)  # the least bit of a voice in it, so that the word carries
    if s == 2:
        x.add(cut(SS + "Voice/Human/womanlaugh.ogg", .15, .8, hp=500), 1.05, .30, 0, .4, 1)
    return x.out(.12, "near", .4)


@tenth("whisper", "A crowd of whispers, a giggle, and then: もう一回. Once more.")
def f():
    x = Mix(5.6)
    for j in range(16):
        w = pick("はい", "正解", "すごい", "そう", "やった", "正解")
        x.add(np.tanh(2 * whisper(w, r(.82, 1.22), r(.95, 1.25))), .12 * j * (1 - .02 * j) + r(0, .03), .28 + .035 * j, 0, .6, (-1) ** j)
    x.add(np.tanh(2 * whisper("十", 1.0, .8)), 2.35, 1.0, 0, .4, 1)
    x.add(long(ESC + "3-118487-A-*.wav", .95, 1.4, .02, .4, hp=600), 2.9, .30, -.6, 1.2)
    x.add(cut(SS + "Voice/Human/womanlaugh.ogg", .15, .8, hp=500), 3.2, .35, 0, .6, -1)
    x.add(np.tanh(2 * whisper("もう一回", 1.0, .9)), 4.1, .85, 0, .4, 1)
    return x.out(.20, "near", .8)


@right("bones", "A skeleton sits up. It rattles, it clacks its teeth, it’s delighted.")
def f(s):
    x = Mix(2.0)
    x.add(cut(SS + "Effects/bone_rattle.ogg", .22, 1.1, pitch=(0, 2, 3)[s]), 0, .70, -.2)
    k = (4, 7, 9)[s]
    for j in range(k):  # up its own ribs
        x.add(cut(STRUCK + "Woodblock/wood_click_f_rr%d.wav" % (1 + j % 2), on=True, b=.14, pitch=-9 + 2.2 * j), .10 + .055 * j, .70, -.5 + j / k)
        x.add(cut(SS + "Items/Dice/dice%d.ogg" % (1 + j % 7), on=True, b=.07), .10 + .055 * j, .35, -.5 + j / k)
    at = .10 + .055 * k + .06
    for j in range((2, 3, 5)[s]):  # teeth
        x.add(cut(STRUCK + "Claves/Claves1_Hit_v2_rr1_Mid.wav", on=True, b=.09, pitch=-4), at + .085 * j, .70, .1)
        x.add(cut(CAS + "die-throw-*.ogg", on=True, b=.06), at + .085 * j, .5, .1)
    if s == 2:
        x.add(cut(SS + "Voice/Skeleton/skeleton_scream.ogg", .05, .5, pitch=4), at + .45, .45, .1)
    return x.out(.12, "near", .5)


@tenth("bones", "They dance, the whole set of them.")
def f():
    x = Mix(5.0)
    x.add(cut(SS + "Effects/bone_rattle.ogg", .22, 1.3), 0, .75)
    b = .118
    for j in range(32):
        t0 = .55 + b * j
        if j % 2 == 0 or j % 8 == 7:
            x.add(cut(STRUCK + "Woodblock/wood_click_f_rr%d.wav" % (1 + j % 2), on=True, b=.14, pitch=(-9, 0, -4, 3, -9, 3, 7, 0)[j // 2 % 8]), t0, .75, -.3)
        if j % 4 == 2:
            x.add(cut(STRUCK + "Claves/Claves1_Hit_v2_rr1_Mid.wav", on=True, b=.09, pitch=-3), t0, .70, .3)
        x.add(cut(SS + "Items/Dice/dice%d.ogg" % (1 + j % 7), on=True, b=.07), t0, .40 if j % 4 else .7, .5 * (-1) ** j)
        if j % 8 == 0:
            x.add(thud(70, .07), t0, .8)
            x.add(cut(STRUCK + "Slit Drum/LogDrumLo_MedM_v3_rr1_Sum.wav", on=True, b=.4), t0, .7)
    x.add(cut(SS + "Voice/Skeleton/skeleton_scream.ogg", .05, .5, pitch=5), .55 + b * 32, .7)
    x.add(cut(CAS + "dice-throw-1.ogg", on=True), .75 + b * 32, .7, .3)
    return x.out(.16, "near", .7)


@right("below", "A gong under the floor, and a throat that holds one very low note. They approve.")
def f(s):
    x = Mix(3.0)
    x.add(cut(STRUCK + "Gong 1/" + ("gong_p.wav", "gong_mf.wav", "gong_f.wav")[s], (0, .3, 0)[s], 2.8, on=s != 1, out=1.4), 0, .75)
    y = cut(V + "Aerophones/Lip Aerophones/Didgeridoo/" + ("Didgeridoo1_Sus2_Main.wav", "Didgeridoo1_Sus3_Main.wav", "Didgeridoo1_Phrase3_Main.wav")[s], 0, 1.9, on=True, out=.8, pitch=1)
    x.add(y, .04, .85, 0, 1.2)
    if s:
        for j, (n, t0) in enumerate((("Bb2", .12), ("C3", .40), ("D3", .62))[:1 + s]):
            for q in (0, 12):
                x.add(ah(m(n) + q, .9 if t0 < .6 else 1.4, .8, "oh", .5, .05, 8, .03, .35, .85), t0, .40, .5 - .5 * j, 1.6)
    return x.out(.42, "long", 1.4)


@tenth("below", "Drums, the great gong, and a choir of very low throats.")
def f():
    x = Mix(7.0)
    for j, t0 in enumerate((0, .22, .40, .55, .67, .77)):
        x.add(cut(DRUM + "Bass Drum 1/BDrumNew_hit_v5_rr%d_Sum.wav" % (1 + j % 2), on=True, b=.6), t0, .55 + .07 * j, 0, 1.4)
    at = .92
    x.add(cut(DRUM + "Bass Drum 1/BDrumNew_hit_v7_rr1_Sum.wav", on=True), at, 1.0, 0, 1.4)
    x.add(cut(STRUCK + "Gong 1/gong_f.wav", 0, 5.5, on=True, out=3), at, .85)
    x.add(cut(V + "Aerophones/Lip Aerophones/Didgeridoo/Didgeridoo1_Phrase1_Main.wav", 0, 4.6, on=True, out=1.6, pitch=1), at, .75, .3, 1.2)
    x.add(cut(V + "Aerophones/Lip Aerophones/Didgeridoo/Didgeridoo1_Sus8_Main.wav", 0, 4.6, on=True, out=1.6, pitch=-1), at, .60, -.4, 1.2)
    for n, t0, L in (("Bb2", .05, .7), ("C3", .35, .5), ("D3", .6, .5), ("F3", .95, 1.2), ("D3", 1.7, .8), ("C3", 2.2, .8), ("Bb2", 2.7, 2.4)):
        for q, p in ((0, -.5), (7, 0), (12, .5)):
            x.add(ah(m(n) + q, L + .4, .8, "oh", .5, .05, 9, .04, L * .7, .85), at + t0, .34, p, 1.7)
    return x.out(.52, "long", 2.0)


# ================================================================ not how space works
def climbs(x, at, n, g, wood=False, v=1.0, up0=-4.0, up=1.0, wet=1.0, pan=0.0):
    for j in range(n):
        x.add(cut(HIT + ("footstep_wood_*.ogg" if wood else "footstep_concrete_*.ogg"), on=True, pitch=up0 + up * j), at + g * j, .95 * v, pan + .12 * (-1) ** j, wet)


@right("stairs", "Feet running up a stairwell. The steps rise and rise, and there’s no top.")
def f(s):
    x = Mix(2.6)
    n, g = ((4, .105), (7, .090), (10, .078))[s]
    climbs(x, 0, n, g, s == 1, 1, -5, 1.3, 1.6)
    L = n * g + .7
    y = Stairs.shep(220, L, 1, 2 ** np.linspace(0, 1.0 + .3 * s, int(L * SR)), 520, .9)
    x.add(filt(y, "low", 1800) * env(len(y), .15, .3, n * g), 0, .20)
    for j in range(3):  # and somebody goes on, higher up
        x.add(cut(HIT + "footstep_concrete_*.ogg", on=True, pitch=5 + j, lp=1800), n * g + .12 + g * j, .35 - .08 * j, .5, 3.5)
    return x.out(.13, "long", 1.0)


@tenth("stairs", "Up and up, and there is a door after all. Wind. The steps go on behind it.")
def f():
    x = Mix(6.0)
    t0, g = 0.0, .135
    for j in range(22):
        x.add(cut(HIT + ("footstep_wood_*.ogg" if 7 < j < 14 else "footstep_concrete_*.ogg"), on=True, pitch=-6 + .75 * j), t0, .85, .5 * np.sin(j * .7), 1 + .05 * j)
        t0 += g
        g = max(.062, g * .955)
    L = t0
    y = Stairs.shep(110, L, 1, 2 ** np.linspace(0, 3.2, int(L * SR)), 560, .95)
    x.add(filt(y, "low", 2600) * np.linspace(.2, 1, len(y)), 0, .30)
    door_opens(x, t0 + .05, 1.0, 0, 2, 1.0)
    w = long(SS + "Effects/Weather/wind_4_1.ogg", 1, 2.8, .1, 1.6)
    x.add(opening(w, .1, .5, 250), t0 + .2, .8, 0, .3)
    climbs(x, t0 + 1.2, 6, .17, False, .45, 0, 1.0, 4, .4)  # behind the door it goes on up
    return x.out(.16, "long", 1.6)


def static(sec, lo=500, hi=4500):
    return filt(noise(sec), "band", [lo, hi]) * (.55 + .45 * H.slow(sec, 70))


def radio(y):
    return small(y, 450, 2900, 2.6)


@right("signal", "Static, a whistle, bits of other stations, and then it’s clear: music, or a voice that says せいかい.")
def f(s):
    x = Mix(2.6)
    lock = (.26, .30, .44)[s]
    x.add(static(lock + .25) * np.interp(np.arange(int((lock + .25) * SR)), [0, .02 * SR, lock * SR, (lock + .25) * SR], [.3, 1, .8, 0]), 0, .55)
    x.add(sweep(2600, 300, lock, 1, .8, (1, .2)) * np.linspace(.2, 1, int(lock * SR)), 0, .20)
    if s == 2:
        for j, (f, a) in enumerate(((JIN + "jingles_STEEL03.ogg", .1), (JIN + "jingles_PIZZI09.ogg", .2))):
            x.add(radio(cut(f, a, a + .11)), .05 + .18 * j, .60)
    if s == 1:
        y = tts("正解", -2, 1.0)
    else:
        y = long(JIN + ("jingles_STEEL11.ogg" if s == 0 else "jingles_SAX02.ogg"), 0, 1.7, .01, .4)
    x.add(radio(y), lock, .95)
    x.add(static(1.9, 900, 3000) * env(int(1.9 * SR), .05, .8), lock, .06)
    return x.out(.08, "near", .4)


@tenth("signal", "Through all the stations to a full stadium, and they’re cheering for you.")
def f():
    x = Mix(6.0)
    x.add(static(1.4) * np.linspace(1, .4, int(1.4 * SR)), 0, .50)
    for j, f in enumerate(("STEEL03", "SAX14", "PIZZI02", "NES08", "HIT04")):
        t0 = .06 + .22 * j
        x.add(sweep(pick(400, 2400), pick(900, 1600), .10, 1), t0 - .05, .20)
        x.add(radio(cut(JIN + "jingles_%s.ogg" % f, .05, .20)), t0, .65)
    at = 1.25
    crowd = loud(np.tile(load(CHEER)[:int(1.55 * SR)], 3)[:int(4 * SR)])
    y = np.zeros(int(4 * SR))
    H.put(y, crowd * .7 * np.interp(np.arange(len(crowd)), [0, .5 * SR, 1.5 * SR, len(crowd)], [.5, 1, 1, .2]), 0)
    H.put(y, tts("十問、連続、正解", 4, 1.2), .25)  # somewhere there is a stadium, and they are listening to you
    H.put(y, long(JIN + "jingles_STEEL16.ogg", 0, 2.5, .01, .5) * .8, 1.8)
    x.add(radio(y), at, 1.0)
    x.add(static(4.2, 900, 3000) * env(int(4.2 * SR), .05, 2), at, .06)
    return x.out(.10, "near", .5)


def stutter(x, at, y, L, times, g, v=1.0, wet=.4):
    for j in range(times):
        x.add(fade(y[:int(L * SR)], .001, .004), at + g * j, v, .6 * (-1) ** j, wet)
    return at + g * times


@right("skip", "せ、せ、せ、せいかい. The moment catches, and then it goes on.")
def f(s):
    x = Mix(2.4)
    if s == 0:
        y = tts("正解", 1, 1.0)
        at = stutter(x, 0, y, .075, 4, .085, .85)
        x.add(y, at, .95, 0, .4)
    elif s == 1:
        y = tts("はい", 1, 1.0)
        at = stutter(x, 0, y, .065, 6, .068, .85)
        x.add(y, at, .95, 0, .4)
    else:
        y = loud(load(CHEER)[int(.1 * SR):int(1.5 * SR)])
        at = stutter(x, 0, y, .07, 6, .075, .75)
        x.add(fade(y, .002, .5), at, .85, 0, .6)
        x.add(tts("正解", 1, 1.0), at, .85, 0, .4)
    for j in range(5):
        x.add(cut(CAS + "die-throw-*.ogg", on=True, b=.02, pitch=8), .08 * j, .20)  # the needle
    return x.out(.10, "near", .5)


@tenth("skip", "The applause sticks, runs backwards, and then lets go.")
def f():
    x = Mix(5.4)
    y = loud(load(CHEER)[int(.1 * SR):int(1.55 * SR)])
    v = tts("十問、連続、正解", 2, 1.1)
    t0 = 0
    for L, times, g in ((.13, 4, .14), (.07, 6, .072), (.035, 10, .037)):
        t0 = stutter(x, t0, y, L, times, g, .70)
    back = y[:int(.55 * SR)][::-1] * np.linspace(.1, 1, int(.55 * SR))
    x.add(back, t0, .75)
    at = t0 + .55
    x.add(fade(loud(np.concatenate([y, y])), .002, 1.6), at, .85, 0, .8)
    x.add(v, at + .1, .85)
    q = at + .1 + len(v) / SR
    stutter(x, q + .15, v[-int(.32 * SR):], .20, 5, .21, .45, 1.5)  # and it says it again, and again
    return x.out(.16, "near", .8)


def horn(x, at, sec, v=1.0, pitch=-15, pan=0.0, wet=1.4):
    y = cut(V + "Aerophones/Edge-blown Aerophones/Train Whistle, Toy/Main_TrainLow_Sus-001.wav", .15, .15 + sec * 2 ** (pitch / 12), pitch=pitch, inn=.06, out=.25)
    x.add(np.tanh(2.2 * filt(y, "low", 1600)), at, .85 * v, pan, wet)
    x.add(inst("organloud", 46 + pitch + 15 - 12 + 12, sec, .5, .3, .06, .25), at, .45 * v, pan, wet)


def groan(x, at, sec, a, b, v=1.0, pan=0.0):
    """Steel under a load, from one pitch to another."""
    for f, p, g in ((STRUCK + "Brake Drum/BrakeDrum1_Bowed_rr2_Mid.wav", -24, 1), (STRUCK + "Suspended Cymbal 1/susCymb1_bow_7.wav", -17, .6)):
        y = cut(f, 1.2, 1.2 + sec * 2 ** ((p + max(a, b)) / 12) + .1, inn=.02)
        n = int(sec * SR)
        y = speed(y, 2 ** ((p + np.linspace(a, b, n)) / 12))
        x.add(loud(np.tanh(2 * y)) * np.sin(np.linspace(0, np.pi, len(y))) ** .5, at, .75 * v * g, pan, 1.6)


@right("hull", "A ship’s horn somewhere in the building, and the whole hull stretches.")
def f(s):
    x = Mix(2.8)
    if s == 0:
        groan(x, 0, 1.0, 0, 12, 1.0)
        x.add(cut(MISC + "metal_hit7.wav", 0, 1, on=True, out=.5), 0, .35)
    else:
        horn(x, 0, .75 if s == 1 else .35, 1.0)
        if s == 2:
            horn(x, .45, 1.0, 1.0, -12)
        groan(x, .35, 1.3, 2, 14, .55, .3)
    return x.out(.40, "long", 1.4)


@tenth("hull", "Three blasts of the horn, and from far off others answer.")
def f():
    x = Mix(6.5)
    for j, (t0, L, p, pan) in enumerate(((0, .45, -17, 0), (.6, .45, -15, 0), (1.2, 2.2, -12, 0), (2.3, 1.6, -10, -.8), (3.0, 1.6, -15, .8))):
        horn(x, t0, L, 1.0 if j < 3 else .4, p, pan, 1.4 if j < 3 else 4)  # and others answer
    groan(x, .3, 2.2, 0, 14, .55, -.4)
    groan(x, 1.4, 2.4, 3, 17, .50, .4)
    x.add(cut(MISC + "chaingrindLoop.wav", 1.0, 3.6, pitch=-4, inn=.3, out=.8), 1.2, .30, .2, 1.2)
    x.add(cut(MISC + "metal_hit8.wav", 0, 2, on=True, out=1), 1.2, .5)
    x.add(long(SEA, .5, 2.0, .3, 1.0), 3.0, .30)
    return x.out(.46, "long", 2.0)


def pipes(x, at, ns, sec, v=1.0, full=False):
    for j, n in enumerate(notes(ns)):
        x.add(inst("organloud", n, sec, .5, .35, .010, min(.25, sec * .4)), at, .42 * v, -.6 + 1.2 * j / 8)
        if full and n < 84:
            x.add(inst("organloud", n + 12, sec, .5, .35, .010, min(.25, sec * .4)), at, .28 * v, .6 - 1.2 * j / 8)


@right("organ", "A big pipe organ, all by itself: three notes, then a run, then with the pedals.")
def f(s):
    x = Mix(2.6)
    if s == 0:
        for j, n in enumerate(("Bb4", "D5", "F5")):
            pipes(x, .10 * j, n, .11, 1.2)
        pipes(x, .30, "Bb3 F4 Bb4 D5 F5 Bb5", .75)
    elif s == 1:
        for j, n in enumerate("A5 G5 A5 Bb5 C6 D6".split()):
            pipes(x, .065 * j, n, .07, 1.3, True)
        pipes(x, .40, "F3 C4 F4 A4 C5 F5", .22)
        pipes(x, .64, "Bb2 Bb3 F4 Bb4 D5 Bb5", .80)
    else:
        pipes(x, 0, "Eb3 G4 Bb4 Eb5 G5", .20, 1, True)
        pipes(x, .22, "F3 A4 C5 F5 A5", .20, 1, True)
        pipes(x, .44, "Bb1 Bb2 F4 Bb4 D5 F5 Bb5", 1.0, 1, True)
    return x.out(.42, "long", 1.5)


@tenth("organ", "A toccata, full organ, with the pedals.")
def f():
    x = Mix(7.0)
    run = "Bb5 A5 Bb5 F5 Bb5 D5 Bb5 Bb4 Bb5 A5 Bb5 F5 C6 F5 D6 F5 Eb6 F5 D6 F5 C6 F5 Bb5 A5".split()
    for j, n in enumerate(run):
        pipes(x, .082 * j, n, .085, 1.2, True)
    for t0, ns, L in ((0, "Bb2 Bb1", .62), (.656, "Eb3 Eb2", .62), (1.312, "F3 F2", .60)):
        pipes(x, t0, ns, L, .9)
    pipes(x, 1.97, "F2 F3 C4 Eb4 A4 C5 F5 A5", .55, .9, True)
    pipes(x, 2.56, "Eb2 Bb2 G3 Eb4 G4 Bb4 Eb5 G5", .60, .9, True)
    pipes(x, 3.22, "Bb1 Bb2 F3 D4 F4 Bb4 D5 F5 Bb5", 2.4, 1, True)
    return x.out(.50, "long", 2.0)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    assert set(RIGHT) == set(TENTH) == set(THEMES), set(THEMES) ^ set(RIGHT)
    import traceback
    for key in (sys.argv[2].split(",") if len(sys.argv) > 2 else THEMES):
        for nm, level, make in [(f"{key}_right_{s + 1}", -14.6 + .5 * s, lambda s=s: RIGHT[key](s)) for s in range(3)] + [(f"{key}_tenth", -12.0, TENTH[key])]:
            seed(nm)
            try:
                save(nm, make(), level)
            except Exception as e:  # say all that is wrong at once
                q = [z for z in traceback.extract_tb(e.__traceback__) if "make_events" in z.filename][-1]
                print("BROKEN", nm, q.lineno, repr(e)[:120], q.line[:100], flush=True)
