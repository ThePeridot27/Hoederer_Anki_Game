"""What it could sound like when a crate comes (every ten cards at the shelf) and when a bundle does (every ten kanji at the
Siege and the watch). For the player's ear to choose from, on the same page as make_six.py; nothing here is in the game yet.

    SAMPLES=/path/to/libraries python tools/sounds/make_goods.py OUT [name,name]

He said (27 Dec 2026): both are too much alike, and neither stands out. So here a crate is a thing with a weight: wood, iron, a lid,
and what is in it. A bundle is something handed over: cloth, paper, keys, small bells. Both are stories of one and a half to three
seconds with a beginning and an end, and neither is a run of notes like a right answer. Three takes of each.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from palette import ESC, IDX, MISC, SR, USED, T, V, H, Mix, ah, crush, cut, env, fade, filt, hz, inst, loud, m, noise, notes, opening, pick, r, save, seed, small, speed, sweep, thud, whisper  # noqa: E402

RPG, HIT, CAS, SCI, OGA = IDX + "rpg-audio/", IDX + "impact-sounds/", IDX + "casino-audio/", IDX + "sci-fi-sounds/", IDX + "oga-rpg-pack/RPG Sound Pack/"
STRUCK = V + "Idiophones/Struck Idiophones/"
GOODS = {}


def goods(key, kind, name, about):
    def keep(f):
        GOODS[key] = dict(kind=kind, name=name, about=about, make=f)
        return f
    return keep


def coins(x, at, n=8, v=.4, over=.5, pan=0.0, wide=.5):
    for j in range(n):
        x.add(cut(pick(CAS + "chips-stack-*.ogg", CAS + "chips-collide-*.ogg", RPG + "handleCoins2.ogg", OGA + "inventory/coin3.wav"), on=True, b=.25, pitch=r(-2, 3)), at + over * (j / n) ** .8 + r(0, .02), v * r(.6, 1), pan + r(-wide, wide), .8)


def lands(x, at, v=1.0, pan=0.0, low=0):
    """Something made of planks and full, set down."""
    x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True, pitch=-5 + low), at, .85 * v, pan)
    x.add(cut(HIT + "impactPlank_medium_*.ogg", on=True, pitch=-4 + low), at + .012, .65 * v, pan)
    x.add(thud(54 + low, .13), at, .9 * v, pan)
    x.add(cut(OGA + "inventory/" + pick("chainmail1.wav", "chainmail2.wav", "armor-light.wav"), on=True, b=.4, pitch=-2), at + .03, .22 * v, pan)


# ================================================================ crates
@goods("drop", "crate", "Set down hard", "A full crate lands on the boards. A crowbar, two nails, the lid, and coins.")
def drop(k):
    x = Mix(2.6)
    x.move(cut(RPG + "cloth1.ogg", pitch=-3), 0, .18, -.4, 0)
    lands(x, .10)
    at = .50
    x.add(cut(ESC + "2-123712-A-*.wav", .02, .46, pitch=-2 + k, hp=300), at, .42, .15)
    x.add(cut(RPG + "chop.ogg", on=True, pitch=-3), at + .30, .60, .1)
    x.add(cut(HIT + "impactPlank_medium_*.ogg", on=True, pitch=1), at + .42, .60, .35)
    x.add(cut(HIT + "impactPlank_medium_*.ogg", on=True, pitch=-1), at + .52, .35, .5)
    coins(x, at + .62, 10, .55, .55)
    return x.out(.16, "near", .8)


@goods("drag", "crate", "Something drags it to you", "From the far end of the corridor, over the tiles, nearer and nearer. It stops. It knocks twice on the lid.")
def drag(k):
    x = Mix(3.4)
    n = int(1.55 * SR)
    y = np.zeros(n)
    t0 = 0.0
    while t0 < 1.45:  # pull, rest, pull
        g = cut(MISC + pick("brick_scrape.wav", "brick_scrape2.wav"), .05, .80, pitch=-5 + r(-1, 1), lp=2600, inn=.05, out=.12)
        H.put(y, g[:int(.46 * SR)] * np.sin(np.linspace(0, np.pi, len(g[:int(.46 * SR)]))) ** .6, t0)
        t0 += .40 + r(-.03, .03)
    near = np.linspace(0, 1, n)
    far = filt(y, "low", 700, 2)
    x.move(far * (1 - near) ** 1.0 * .5, 0, .8, -.9, -.4, 4)
    x.move(y * near ** 1.8, 0, .85, -.7, 0, .7)
    lands(x, 1.58, .55)
    for j in range(2):
        x.add(cut(ESC + "3-154378-A-*.wav", .55, .80, pitch=-2 - k, on=True), 2.02 + .22 * j, .9)
        x.add(thud(80, .05), 2.02 + .22 * j, .4)
    x.add(cut(RPG + "creak3.ogg", pitch=-3), 2.55, .30, .2)
    coins(x, 2.70, 4, .28, .3)
    return x.out(.22, "long", 1.0)


@goods("waiter", "crate", "The dumb waiter", "Ropes and a dry pulley in the wall. It arrives, a service bell rings, the hatch slides up.")
def waiter(k):
    x = Mix(3.0)
    for j in range(5):
        x.add(cut(RPG + pick("creak1.ogg", "creak2.ogg"), .30, .60, pitch=5 + (j % 2) * 2 - k, hp=700), .17 * j, .16 + .05 * j, .2, 1.5)
        x.add(cut(RPG + "beltHandle1.ogg", pitch=-6, lp=3500), .17 * j + .06, .16, -.2)
    n = int(.92 * SR)
    x.add(filt(noise(.92), "band", [60, 420]) * np.linspace(.2, 1, n), 0, .40)
    lands(x, .92, .60, 0, 2)
    for d in ((0, .28) if k != 1 else (0,)):
        x.add(inst("glock", notes("F6 E6 G6")[k] + 12, 1.6, .55), 1.16 + d, 1, .2)
        x.add(cut(STRUCK + "Hand Bells, Nepalese/HB_2.wav", on=True, out=.4), 1.16 + d, .30, .2)
    x.move(cut(CAS + "card-shove-*.ogg", 0, .4, pitch=-8, on=True), 1.72, .55, -.1, .1)
    x.add(cut(HIT + "impactWood_medium_*.ogg", on=True, pitch=2), 1.93, .55)
    coins(x, 2.05, 5, .30, .3)
    return x.out(.16, "near", .8)


@goods("vending", "crate", "The vending machine", "Coin in, two buttons, the coil turns by itself, and something heavy drops into the tray.")
def vending(k):
    x = Mix(2.8)
    x.add(cut(OGA + "inventory/coin2.wav", 0, .8, on=True, pitch=-2 + k), 0, .45, .3)
    for j in range(3):
        x.add(cut(HIT + "impactMetal_light_*.ogg", on=True, b=.12, pitch=4 - 2 * j), .10 + .055 * j, .30, .3)
    for j in range(2):
        x.add(crush(fade(np.sin(2 * np.pi * hz(("C6", "F6")[j]) * T(int(.07 * SR))), .002, .01), 4, 11000), .46 + .13 * j, .28, .4)
    n = int(.62 * SR)
    whirr = filt(H.hum(.62, 92 + 8 * k, None, 1.4), "low", 2600) * (.7 + .3 * np.sign(np.sin(2 * np.pi * 14 * T(n)))) * np.interp(np.arange(n), [0, .04 * SR, .56 * SR, n], [0, 1, 1, 0])
    x.add(np.tanh(1.5 * whirr), .76, .20, -.1)
    for j in range(6):
        x.add(H.tick(700 + 60 * j, .5), .80 + .09 * j, .35, -.1)
    at = 1.42
    x.add(cut(HIT + "impactMetal_heavy_*.ogg", on=True, pitch=-6), at, .75)
    x.add(cut(HIT + "impactTin_medium_*.ogg", on=True, pitch=-5), at + .01, .55)
    x.add(thud(62, .11), at, .95)
    x.add(cut(HIT + "impactMetal_medium_*.ogg", on=True, pitch=-3), at + .16, .36)
    x.add(cut(HIT + "impactPlate_light_*.ogg", on=True, pitch=-5), at + .52, .40, .2)  # the flap
    x.add(cut(HIT + "impactPlate_light_*.ogg", on=True, pitch=-6), at + .66, .22, .2)
    x.add(filt(H.hum(2.4, 100), "low", 700) * env(int(2.4 * SR), .1, 1.2), .2, .03)
    return x.out(.20, "long", .9)


@goods("safe", "crate", "The strongroom", "Clicks of a dial, faster and faster. The bolts go back, and the door weighs as much as a car.")
def safe(k):
    x = Mix(3.2)
    t0, d = 0.0, .105
    for j in range(11):
        x.add(H.tick(2600 + 140 * (j % 3), .6), t0, .45, .3 * (-1) ** (j // 4))
        x.add(cut(RPG + "metalClick.ogg", on=True, b=.05, pitch=5), t0, .18)
        t0 += d
        d *= .90
    at = t0 + .10
    for j in range(3):
        x.add(cut(HIT + "impactMetal_heavy_*.ogg", on=True, b=.35, pitch=-7 - j), at + .085 * j, .55 + .1 * j, -.3 + .3 * j)
        x.add(H.clunk(.9), at + .085 * j, .55)
    swing = cut(STRUCK + "Brake Drum/BrakeDrum1_Bowed_rr2_Mid.wav", 1.0, 2.4, pitch=-22 - k, lp=1200, inn=.1, out=.5)
    x.move(swing[:int(1.1 * SR)], at + .32, .34, -.5, .3)
    x.add(filt(noise(1.0), "band", [70, 500]) * np.sin(np.linspace(0, np.pi, int(1.0 * SR))), at + .30, .22)
    for j, n in enumerate(notes(("Bb3 F4 D5", "Bb3 F4 C5", "G3 D4 Bb4")[k])):  # gold, one supposes
        y = inst("vibow", n, 1.9, .5, .3, .30, .9)
        x.add(opening(y, .1, .7, 500), at + .45, .22, -.3 + .3 * j)
    coins(x, at + 1.0, 7, .34, .6)
    return x.out(.26, "long", 1.0)


@goods("till", "crate", "The old till", "Keys down, the bell, and a drawer that shoots out full of change.")
def till(k):
    x = Mix(2.4)
    for j in range(2 + k % 2):
        x.add(cut(HIT + "impactMetal_medium_*.ogg", on=True, b=.12, pitch=2 - j), .085 * j, .42, -.3 + .2 * j)
        x.add(H.clunk(.6, .6), .085 * j, .40)
    at = .30
    x.add(cut(HIT + "impactMetal_heavy_*.ogg", on=True, b=.2, pitch=2), at, .45)
    for j, t0 in enumerate((0, .055)):
        x.add(cut(HIT + "impactBell_heavy_*.ogg", on=True, out=.6, pitch=5 + k), at + .04 + t0, .55, .1)
        x.add(inst("glock", notes("Bb6 A6 C7")[k], 1.8, .60), at + .04 + t0, 1, .1)
    x.move(cut(CAS + "card-shove-*.ogg", 0, .4, pitch=-10, on=True), at + .13, .60, 0, .2)
    x.add(cut(HIT + "impactWood_medium_*.ogg", on=True, pitch=-3), at + .34, .75, .2)
    x.add(cut(RPG + "handleCoins.ogg", on=True, pitch=-1), at + .35, .75, .2)
    coins(x, at + .42, 12, .50, .75, .15)
    return x.out(.14, "near", .7)


@goods("tube", "crate", "Pneumatic post", "It comes a long way through the pipes in the walls, faster and faster. Thump. The cap hisses off.")
def tube(k):
    x = Mix(2.8)
    L = .95
    n = int(L * SR)
    u = np.linspace(0, 1, n)
    y = np.zeros(n)
    for a, b, w0, w1 in ((0, .5, .2, .6), (.4, 1, .6, 1)):
        y += filt(noise(L), "band", [300 + 500 * a, 1400 + 3000 * a]) * np.interp(u, [0, max(a, .001), min(b, .999), 1], [w0 if a == 0 else 0, w0, w1, 1 if b == 1 else 0])
    y *= .25 + .75 * u ** 2
    x.move(y * (1 + .4 * np.sin(2 * np.pi * np.cumsum(12 + 26 * u) / SR)), 0, .24, -.95, .1, 1.2)
    x.move(sweep(150, 520 + 40 * k, L, 1, 1.6, (1, .4, .2)) * u ** 2, 0, .12, -.95, .1)
    for j, t0 in enumerate((.16, .36, .53, .67, .79, .88)):  # the joints of the pipe
        x.add(cut(HIT + "impactTin_medium_*.ogg", on=True, b=.1, pitch=-6 + j), t0, .14 + .06 * j, -.8 + .15 * j, 1.5)
    x.add(cut(HIT + "impactTin_medium_*.ogg", on=True, pitch=-8), L, .85, .1)
    x.add(thud(74, .10), L, 1.0, .1)
    x.add(cut(HIT + "impactSoft_heavy_*.ogg", on=True), L, .6)
    hiss = filt(noise(.55), "band", [2200, 8500]) * env(int(.55 * SR), .01, .14)
    x.add(hiss, L + .24, .20, .2)
    x.add(cut(ESC + "4-215635-A-*.wav", .15, .30, pitch=-5), L + .24, .40, .2)
    x.add(cut(RPG + "handleSmallLeather2.ogg", on=True), L + .62, .40, .2)
    coins(x, L + .72, 6, .40, .4, .2)
    return x.out(.15, "near", .8)


@goods("winch", "crate", "Down on chains", "Out of the dark above you, link by link. It swings, touches down, and the chain goes slack.")
def winch(k):
    x = Mix(3.0)
    ch = cut(MISC + "chaingrindLoop.wav", 1.0 + 1.3 * k, 2.3 + 1.3 * k, pitch=-3, inn=.10, out=.10)
    x.add(ch * np.linspace(.35, 1, len(ch)), 0, .48, 0, 1.4)
    for j in range(8):
        x.add(cut(STRUCK + "Ratchet/Ratchet1_Crank_rr1_Mid.wav", 0, .05, on=True, pitch=-10), .14 * j, .30, .2, 1.4)
    x.move(cut(RPG + "creak2.ogg", pitch=-7), .55, .45, -.5, .4)
    at = 1.30
    lands(x, at, 1.0, 0, -2)
    x.add(cut(MISC + "metal_hit7.wav", 0, 1.2, on=True, out=.6), at, .30)
    x.move(cut(MISC + "chain_loop.wav", .2, 1.4, pitch=-4, out=.5), at + .22, .42, -.2, .3)
    x.add(cut(RPG + "metalLatch.ogg", on=True, pitch=-3), at + .95, .55)
    coins(x, at + 1.05, 5, .30, .3)
    return x.out(.26, "long", 1.0)


@goods("reels", "crate", "Three of a kind", "A fruit machine nobody plugged in. One reel stops, two, three. It pays out.")
def reels(k):
    x = Mix(3.2)
    n = int(1.02 * SR)
    whirl = np.zeros(n)
    t0 = 0
    while t0 < 1.0:
        H.put(whirl, H.tick(1500 + r(-100, 100), .5), t0)
        t0 += .021 if t0 < .5 else .021 + .02 * (t0 - .5)
    x.add(whirl, 0, .30, -.1)
    for j, (t0, nn) in enumerate(((.42, "Bb4"), (.72, "D5"), (1.04, "F5"))):
        x.add(cut(HIT + "impactMetal_medium_*.ogg", on=True, b=.16, pitch=-3), t0, .75, -.4 + .4 * j)
        x.add(H.clunk(.9), t0, .55, -.4 + .4 * j)
        x.add(crush(inst("vibhard", nn, .5, .5), 6, 14700), t0, .50, -.4 + .4 * j)
    at = 1.28
    for j in range(14):  # the bell on top
        x.add(inst("glock", notes("Bb6 D7")[j % 2] - (12 if k == 2 else 0), .5, .34 * (1 - j / 26)), at + .062 * j, .9, .3)
    coins(x, at + .05, 24, .55, 1.25, 0, .4)
    for j in range(6):
        x.add(cut(HIT + "impactTin_medium_*.ogg", on=True, b=.12, pitch=r(-2, 2)), at + .1 + .17 * j, .22, r(-.3, .3))
    return x.out(.20, "long", .9)


@goods("mimic", "crate", "It has teeth", "The lid creaks open, something wet breathes in there, it snaps shut. Then it burps up your supplies.")
def mimic(k):
    x = Mix(3.0)
    x.add(cut(ESC + "3-94355-A-*.wav", .1 + .8 * k, .85 + .8 * k, pitch=-6, hp=150, out=.1), 0, .50, -.1)
    g = cut(OGA + "NPC/gutteral beast/" + ("mnstr14.wav", "mnstr5.wav", "mnstr9.wav")[k], 0, 1.0, pitch=-9, lp=2200)
    x.add(np.tanh(1.8 * g), .50, .42, .1)
    x.add(cut(OGA + "NPC/slime/slime%d.wav" % (2 + k), pitch=-5), .62, .30)
    at = 1.42
    x.add(cut(STRUCK + "Slapstick/slapstick_rr%d.wav" % (k + 1), on=True, b=.2, pitch=-6), at, .75)
    x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True, pitch=-2), at, .90)
    x.add(thud(66, .08), at, .8)
    for j in range(2):
        x.add(cut(CAS + "die-throw-*.ogg", on=True, b=.06, pitch=-3), at + .11 + .06 * j, .30)
    x.add(cut(ESC + ("1-87565-A-*.wav", "1-87565-A-*.wav", "3-133977-A-*.wav")[k], *((1.0, 1.6), (2.55, 3.1), (0, .2))[k], pitch=-5), at + .32, .50)
    x.add(cut(OGA + "misc/burp.wav", pitch=-6 - k, lp=2600), at + .62, .70)
    coins(x, at + .82, 7, .45, .35)
    return x.out(.15, "near", .7)


@goods("glow", "crate", "A lid with light in it", "Hinges, and then the kind of light that isn’t in the room, only in the box.")
def glow(k):
    x = Mix(3.2)
    x.add(cut(RPG + "metalLatch.ogg", on=True, pitch=-2), 0, .6)
    x.add(cut(ESC + "5-173568-A-*.wav", .0, .75, pitch=-6, hp=180, out=.2), .09, .45)
    sc = notes(("Bb3 C4 D4 F4 G4 Bb4 C5 D5 F5 G5 Bb5 C6 D6 F6", "Bb3 D4 F4 A4 C5 D5 F5 A5 C6 D6 F6 A6", "G3 Bb3 D4 F4 A4 Bb4 D5 F5 G5 A5 Bb5 D6 F6 G6")[k])
    y = np.zeros(int(2.8 * SR))
    for j, n in enumerate(sc):
        H.put(y, inst("harp", n, 1.6, .34), .42 + .034 * j)
        H.put(y, inst("glock", n + 12, 1.0, .06), .42 + .034 * j)
    for n in notes("Bb3 F4 Bb4 D5"):
        H.put(y, ah(n, 2.2, .20, "ah", 0, .1, 5, .35, .7), .40)
    H.put(y, filt(noise(1.8), "band", [3000, 9500]) * env(int(1.8 * SR), .35, .5), .3, .05)
    x.add(opening(y, .10, .75, 380), 0, 1)
    coins(x, 1.05, 6, .30, .4)
    x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True, pitch=-3), 2.05, .60)
    x.add(thud(60, .07), 2.05, .5)
    return x.out(.24, "near", 1.0)


@goods("well", "crate", "Up from the well", "A bucket breaks the water, the rope complains, and it knocks on the stone all the way up.")
def well(k):
    x = Mix(3.2)
    x.add(cut(ESC + ("4-174797-A-*.wav", "3-164592-A-*.wav", "3-164594-A-*.wav")[k], *((.85, 1.7), (0, .5), (.09, .6))[k], pitch=-3), 0, .55, 0, 2.2)
    for j in range(4):
        x.add(cut(RPG + pick("creak1.ogg", "creak2.ogg"), .25, .62, pitch=-4 + j), .42 + .30 * j, .22 + .06 * j, .1, 1.4)
        x.add(cut(RPG + "beltHandle2.ogg", pitch=-7, lp=3000), .42 + .30 * j, .20, -.2)
        x.add(cut(HIT + "impactWood_medium_*.ogg", on=True, pitch=-3 + r(-1, 1)), .60 + .30 * j, .20 + .10 * j, .4 * (-1) ** j, 2.4 - .5 * j)
        x.add(cut(ESC + "4-188293-B-*.wav", .78, .86, pitch=r(-5, 3)), .55 + .27 * j + r(0, .06), .14, r(-.4, .4), 3)
    at = 1.72
    lands(x, at, .85, 0, 1)
    x.add(cut(ESC + "3-164593-A-*.wav", .13, .27, pitch=-2), at + .05, .35)
    coins(x, at + .30, 6, .38, .4)
    return x.out(.26, "long", 1.0)


@goods("jack", "crate", "Wound up", "Somebody winds it for you. It plays, it stops, you wait. There.")
def jack(k):
    x = Mix(3.2)
    for j in range(3):
        x.add(cut(STRUCK + "Ratchet/" + pick("Ratchet1_Crank_rr1_Mid.wav", "Ratchet1_Crank_rr3_Mid.wav"), 0, .16, on=True, pitch=-3), .19 * j, .40, .2)
    tune = notes(("F5 G5 A5 Bb5 A5 G5", "D5 F5 D5 F5 G5 F5", "Bb5 A5 G5 F5 Eb5 C5")[k])
    for j, n in enumerate(tune):
        t0 = .62 + .125 * j + .012 * j * j
        x.add(inst("kalimba", n - 12, 1.0, .40), t0, .9, -.1)
        x.add(inst("glock", n + 12, .8, .16), t0)
        x.add(H.tick(3600, .3), t0 + .04, .10)
    at = 2.02 + .06 * k
    x.add(cut(STRUCK + "Flexatone/flexatone_slap%d.wav" % (1 + k % 2), on=True, b=.7, pitch=-7), at, .50)
    x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True, pitch=1), at, .80)
    x.add(thud(70, .08), at, .8)
    coins(x, at + .05, 12, .50, .55)
    return x.out(.18, "near", .8)


@goods("locker", "crate", "Locker number ten", "Row after row of steel doors. Yours bangs open, and what was leaning on the inside falls out.")
def locker(k):
    x = Mix(2.6)
    x.add(cut(RPG + "metalLatch.ogg", on=True, pitch=-4), 0, .55)
    x.add(cut(RPG + "metalClick.ogg", on=True, pitch=-3), .07, .45)
    at = .22
    for d, v, w in ((0, 1, 1), (.115, .35, 2), (.21, .16, 3)):
        x.add(cut(MISC + ("metal_hit13.wav", "metal_hit14.wav", "metal_hit1.wav")[k], 0, 1.2, on=True, out=.7, pitch=-1), at + d, .60 * v, -.2, w)
    x.add(cut(HIT + "impactPlate_heavy_*.ogg", on=True, pitch=-3), at, .75, -.2)
    for j, (f, t0) in enumerate((("impactSoft_heavy_*.ogg", .34), ("impactPlank_medium_*.ogg", .46), ("impactTin_medium_*.ogg", .55), ("impactSoft_medium_*.ogg", .66), ("impactWood_light_*.ogg", .74))):
        x.add(cut(HIT + f, on=True, pitch=-3), at + t0, .75 - .08 * j, r(-.3, .3), .8)
    x.add(thud(60, .10), at + .34, .8)
    coins(x, at + .70, 8, .42, .5)
    x.add(cut(ESC + "1-51805-B-*.wav", 2.91, 3.32, pitch=-2), at + 1.20, .16, -.3)
    return x.out(.26, "long", 1.0)


# ================================================================ bundles
@goods("thrown", "bundle", "Thrown in through the door", "A door in the corridor opens, a bundle lands at your feet, and the door shuts. Nobody said anything.")
def thrown(k):
    x = Mix(2.4)
    pan = (-.7, .7, -.5)[k]
    x.add(cut(RPG + pick("doorOpen_1.ogg", "doorOpen_2.ogg"), .08, .7), 0, .55, pan)
    x.move(filt(noise(.26), "band", [300, 1500]) * np.sin(np.linspace(0, np.pi, int(.26 * SR))) ** 2, .30, .16, pan, 0)
    at = .54
    x.add(cut(RPG + "dropLeather.ogg", on=True, pitch=-3), at, .95)
    x.add(cut(HIT + "impactSoft_heavy_*.ogg", on=True, pitch=-3), at, .85)
    x.add(cut(RPG + pick("cloth1.ogg", "cloth4.ogg"), on=True), at + .02, .50)
    x.add(thud(66, .08), at, .8)
    x.move(cut(CAS + "card-slide-*.ogg", on=True, pitch=-6), at + .10, .40, 0, .2)
    x.add(cut(RPG + pick("doorClose_4.ogg", "doorClose_3.ogg"), on=True, pitch=-1), 1.06, .75, pan)
    x.add(cut(RPG + "metalLatch.ogg", on=True, pitch=-3), 1.20, .28, pan)
    return x.out(.24, "long", .9)


@goods("sack", "bundle", "Canvas and a strap", "A rolled blanket off somebody’s shoulder. A buckle, and it falls open.")
def sack(k):
    x = Mix(2.2)
    x.add(cut(OGA + "inventory/cloth-heavy.wav", on=True), 0, .55, -.2)
    x.add(cut(HIT + "impactSoft_heavy_*.ogg", on=True, pitch=-2), .13, .90)
    x.add(cut(RPG + "dropLeather.ogg", on=True), .13, .75)
    x.add(cut(RPG + pick("beltHandle1.ogg", "beltHandle2.ogg"), on=True, pitch=-2), .50, .55, .1)
    x.add(cut(HIT + "impactMetal_light_*.ogg", on=True, b=.2, pitch=2), .66, .40, .15)
    x.move(cut(RPG + pick("cloth2.ogg", "cloth3.ogg", "cloth4.ogg"), pitch=-1), .74, .70, -.2, .3)
    x.add(cut(OGA + "inventory/" + ("bottle.wav", "wood-small.wav", "metal-small1.wav")[k], on=True), .95, .45, .2)
    x.add(cut(RPG + "handleCoins2.ogg", on=True), 1.08, .50, .3)
    x.add(cut(HIT + "impactWood_light_*.ogg", on=True), 1.20, .35, .1)
    return x.out(.10, "near", .6)


@goods("tied", "bundle", "Ten pages, tied and stamped", "Ten sheets knocked square on the desk, string round them, and the stamp.")
def tied(k):
    x = Mix(2.4)
    for j in range(10):
        x.add(cut(CAS + "card-slide-*.ogg", on=True, b=.12, pitch=j * .4 - 1, hp=300), .042 * j, .42, -.5 + .1 * j)
    for j in range(2):
        x.add(cut(RPG + "bookPlace%d.ogg" % (1 + j), on=True, pitch=2), .56 + .13 * j, .70)
        x.add(cut(HIT + "impactWood_light_*.ogg", on=True), .56 + .13 * j, .45)
    n = int(.20 * SR)
    x.move(filt(noise(.20), "band", [900, 3500]) * np.linspace(.2, 1, n) * (.5 + .5 * np.sin(2 * np.pi * np.cumsum(np.linspace(60, 190, n)) / SR)), .88, .30, -.4, .4)
    at = 1.26
    x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True, pitch=-4), at, .95)
    x.add(cut(RPG + "bookClose.ogg", on=True, pitch=-4), at, .80)
    x.add(thud(58, .11), at, 1.0)
    x.add(inst("tubular", ("Bb4", "C5", "F4")[k], 1.8, .26), at + .02, .8, 0, 1.5)
    return x.out(.16, "near", .8)


@goods("lamps", "bundle", "Ten lamps", "From the far end of the hall, one lamp for each word, nearer every time. The tenth is over your head.")
def lamps(k):
    x = Mix(3.0)
    t0, d = 0.0, .125
    for j in range(10):
        near = j / 9
        c = filt(H.clunk(1.0, .5 + .5 * near), "low", 500 + 4500 * near ** 2)
        x.add(c, t0, .14 + .62 * near ** 1.5, (-1) ** j * .5 * (1 - near), 3.2 - 2.6 * near)
        x.add(H.tick(1500 + 40 * j, .6), t0, .08 + .4 * near ** 2, (-1) ** j * .5 * (1 - near), 1.5)
        t0 += d
        d *= .95
    at = t0 - d / .95
    for f, v in ((58.27, .5), (116.54, 1), (174.6, .6), (233.1, .5), (293.7, .35), (349.2, .3))[:6 if k != 1 else 5]:
        x.add(filt(H.hum(1.9, f, None, .6), "low", 2800) * env(int(1.9 * SR), .02, .45), at, .13 * v * 2)
    x.add(inst("vibhard", ("F5", "Bb5", "D6")[k], 1.6, .30), at + .03)
    return x.out(.20, "long", 1.0)


@goods("keys", "bundle", "A ring of keys", "Thrown, caught. The right one goes in, and turns.")
def keys(k):
    x = Mix(2.2)
    for j in range(5):
        x.add(cut(OGA + "inventory/" + pick("metal-small1.wav", "metal-small2.wav", "metal-small3.wav", "metal-ringing.wav"), on=True, b=.2, pitch=r(0, 4)), .07 * j + r(0, .02), .40, -.7 + .2 * j)
    x.add(cut(OGA + "inventory/chainmail1.wav", on=True, pitch=5), .44, .75, .2)
    x.add(cut(HIT + "impactSoft_medium_*.ogg", on=True), .44, .50, .2)
    for j in range(3):
        x.add(cut(OGA + "inventory/metal-small%d.wav" % (1 + j), on=True, b=.15, pitch=2), .74 + .08 * j, .24, .1)
    x.add(cut(RPG + "metalClick.ogg", on=True, pitch=-2), 1.05, .60)
    x.add(cut(RPG + "metalLatch.ogg", on=True, pitch=-5), 1.26, .85)
    x.add(H.clunk(1.0), 1.28, .75)
    x.add(cut(RPG + pick("creak1.ogg", "creak3.ogg"), .1, .6, pitch=-2 + k), 1.42, .35, -.3)
    return x.out(.18, "near", .8)


@goods("bells", "bundle", "A rope of small bells", "Somebody lets go of the end of it, and all of them come down into your hands.")
def bells(k):
    x = Mix(2.8)
    for j in range(16):
        t0 = .55 * (j / 16) ** .8
        x.add(cut(STRUCK + "Hand Bells, Nepalese/HB_%d.wav" % (1 + j % 3), on=True, b=.9, out=.4, pitch=7 - .8 * j + r(-.6, .6)), t0, .40 - .012 * j, .8 * np.cos(j))
    x.add(cut(STRUCK + "Sleigh Bells/Sleighbells_Hit_rr%d_Mid.wav" % (1 + k % 2), on=True), .10, .45)
    x.add(cut(STRUCK + "Sleigh Bells/Sleighbells_Hit_rr2_Mid.wav", on=True, pitch=-3), .60, .60)
    x.add(cut(RPG + "cloth2.ogg", on=True, pitch=-2), .60, .60)
    x.add(cut(HIT + "impactSoft_medium_*.ogg", on=True, pitch=-3), .60, .60)
    x.add(cut(STRUCK + "Gong 1/gong_p.wav", 0, 2, on=True, out=1.2, pitch=(0, -2, 2)[k]), .62, .40)
    return x.out(.24, "long", 1.0)


@goods("handed", "bundle", "Handed over", "Bare feet come up behind you and stop. Something is put down beside your hand. どうぞ, it says.")
def handed(k):
    x = Mix(3.0)
    side = (1, -1, 1)[k]
    for j in range(4):
        near = (j + 1) / 4
        x.add(cut(HIT + "footstep_carpet_*.ogg", on=True, pitch=-1, lp=1200 + 2200 * near), .26 * j, .30 + .50 * near, .5 * side * near, 2.4 - 1.8 * near)
    at = 1.16
    x.add(cut(RPG + pick("cloth1.ogg", "cloth3.ogg"), on=True), at, .55, .6 * side, .4)
    x.add(cut(RPG + "bookPlace3.ogg", on=True, pitch=-5), at + .12, .85, .5 * side, .5)
    x.add(cut(RPG + "handleSmallLeather.ogg", on=True, pitch=-2), at + .15, .45, .5 * side, .4)
    x.add(whisper("どうぞ", (1.0, .84, 1.16)[k], .95), at + .52, .60, 0, .35, side)
    for j in range(3):
        x.add(cut(HIT + "footstep_carpet_*.ogg", on=True, pitch=-1, lp=1500 - 400 * j), at + 1.05 + .17 * j, .30 - .08 * j, .5 * side, 1.6 + j)
    return x.out(.16, "near", .8)


@goods("moths", "bundle", "Moths, or pages", "A whole flock of paper wings goes up round your head and settles on the desk in one pile.")
def moths(k):
    x = Mix(2.8)
    for j in range(46):
        t0 = 1.15 * (j / 46) + r(0, .03)
        u = t0 / 1.2
        x.add(cut(pick(CAS + "card-slide-*.ogg", CAS + "card-place-*.ogg", RPG + "bookFlip3.ogg"), on=True, b=.07, pitch=2 + 7 * np.sin(np.pi * u) + r(-2, 2), hp=700), t0, (.10 + .30 * np.sin(np.pi * u) ** 1.3) * r(.5, 1), np.sin(9 * u + k) * (1 - .6 * u), .9)
    x.move(cut(CAS + ("card-fan-1.ogg", "card-shuffle.ogg", "card-fan-2.ogg")[k], pitch=3, hp=800), .15, .30, .8, -.8)
    x.add(cut(RPG + "bookPlace1.ogg", on=True, pitch=-3), 1.32, .90)
    x.add(cut(HIT + "impactSoft_medium_*.ogg", on=True, pitch=-4), 1.32, .60)
    for j in range(5):
        x.add(cut(CAS + "card-place-*.ogg", on=True, b=.1, pitch=3, hp=900), 1.42 + .10 * j + r(0, .04), .16 - .02 * j, r(-.6, .6))
    return x.out(.18, "near", .8)


@goods("carried", "bundle", "Carried in", "Two blows on a very large drum, and low voices. Whatever this is, it needed four people.")
def carried(k):
    x = Mix(3.0)
    BD = V + "Membranophones/Struck Membranophones/Bass Drum 1/"
    for t0, v in ((0, .85), (.36, 1.0)):
        x.add(cut(BD + "BDrumNew_hit_v7_rr%d_Sum.wav" % (1 + (t0 > 0)), 0, 1.4, on=True, out=.8), t0, .90 * v, 0, 1.4)
        x.add(cut(HIT + "impactWood_heavy_*.ogg", on=True, pitch=-7), t0, .35 * v, 0, 1.2)
    for j, n in enumerate(notes(("Bb2 F3 Bb3 D4", "G2 D3 Bb3 D4", "Eb3 Bb3 Eb4 G4")[k])):
        x.add(ah(n, 2.3, .5, "oh", 2.5, .16, 6, .05, .62, .92), .36, .40, -.6 + .4 * j, 1.6)
    x.add(cut(STRUCK + "Gong 1/gong_mf.wav", .3, 2.8, on=False, out=1.6), .36, .30, 0, 1)
    x.add(cut(OGA + "inventory/chainmail2.wav", on=True, pitch=-3), .42, .40, .3)
    return x.out(.40, "long", 1.4)


@goods("shutter", "bundle", "The shutter goes up", "A steel shutter rattles up its rails on a closed shop. There’s a light on in there, and your parcel.")
def shutter(k):
    x = Mix(2.6)
    t0, d, j = 0.0, .062, 0
    while t0 < .78:
        x.add(cut(HIT + pick("impactPlate_light_*.ogg", "impactMetal_light_*.ogg"), on=True, b=.09, pitch=-7 + 7 * t0 + r(-.6, .6)), t0, .50 - .12 * t0, .3 * (-1) ** j, .9)
        t0 += d
        d = max(.026, d * .94)
        j += 1
    n = int(.8 * SR)
    x.add(filt(noise(.8), "band", [250, 1600]) * np.interp(np.arange(n), [0, .1 * SR, .74 * SR, n], [.2, .7, 1, 0]), 0, .22)
    x.add(cut(HIT + "impactMetal_heavy_*.ogg", on=True, pitch=-2), .82, .85)
    x.add(H.clunk(.8), .82, .5)
    for f in (116.54, 233.1, 349.2):
        x.add(filt(H.hum(1.6, f, None, .5), "low", 2500) * env(int(1.6 * SR), .05, .45), .95, .11)
    x.add(H.tick(2200, .6), .95, .4)
    x.move(cut(CAS + "card-shove-*.ogg", 0, .4, on=True, pitch=-6), 1.18, .55, -.2, .2)
    x.add(cut(RPG + "bookPlace2.ogg", on=True, pitch=-4), 1.40, .75, .2)
    return x.out(.26, "long", .9)


@goods("slot", "bundle", "Through the letter box", "The flap squeaks, and ten letters come through it one on top of the other. It snaps shut.")
def slot(k):
    x = Mix(2.4)
    x.add(cut(ESC + "1-51805-B-*.wav", 2.91, 3.32, pitch=1 + k), 0, .38, .1)
    x.add(cut(HIT + "impactTin_medium_*.ogg", on=True, b=.12, pitch=2), .16, .28, .1)
    for j in range(10):
        t0 = .28 + .078 * j + r(0, .02)
        x.add(cut(CAS + "card-place-*.ogg", on=True, pitch=-5 + r(-1, 1)), t0, .75, r(-.25, .25), .8)
        x.add(cut(RPG + pick("bookPlace1.ogg", "bookPlace3.ogg"), on=True, b=.12, pitch=3 + r(-1, 1)), t0, .20 + .02 * j, 0, .8)
    x.add(cut(HIT + "impactTin_medium_*.ogg", on=True, pitch=-1), 1.24, .85, .1)
    x.add(cut(HIT + "impactMetal_medium_*.ogg", on=True, b=.25), 1.24, .55, .1)
    x.add(cut(HIT + "impactTin_medium_*.ogg", on=True, b=.12), 1.35, .30, .1)
    return x.out(.20, "long", .8)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    log = os.path.join(sys.argv[1], "used.json")
    used = json.load(open(log, encoding="utf-8")) if os.path.exists(log) else {}
    for key in (sys.argv[2].split(",") if len(sys.argv) > 2 else GOODS):
        for take in range(3):
            nm = f"{GOODS[key]['kind']}-{key}_{take + 1}"
            seed(nm)
            save(nm, GOODS[key]["make"](take), -15.6)
            used[nm] = sorted(USED)
    json.dump(used, open(log, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
