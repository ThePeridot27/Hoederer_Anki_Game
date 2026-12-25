"""The hall of the old toll house: the hearth, the long tables, and a door on two barrels where plans are made."""
import math

import numpy as np

import kit as K
import rooms as R
from kit import barrel, beam, bowl, crate, cup, iron, lantern, lathe, log, lump, plain, plank, rope, sack, split_log, tube, wall
from yard import tube_ring

FIRE = (3.78, 7.55, .16)
FLAME = .82  # how big the fire is beside the one in the yard
CAM = {"at": (-.35, .0, 1.60), "yaw": 4.0, "fov": 80.0, "horizon": .515}
SIZE = (2240, 1052)
CROPS = {"day": K.crop_of(CAM, SIZE, -1.52, -1.04, 3.48, 3.96, .0, .86), "kit_pot": K.crop_of(CAM, SIZE, -2.64, -2.26, 4.72, 5.04, .745, 1.02)}
FACING = 250.0
INDOORS = True
ORDER = ["sky", "glowW", "sunW", "moon", "fire1", "fire2", "fire3", "tent", "post", "wall"]
LAMPS = {"tent": .5}
SUNS = {"glowW": (238, 24), "sunW": (226, 21), "moon": (222, 34)}
X0, X1, Y0, Y1, H = -4.3, 4.35, -1.2, 13.2, 3.25


def hearth():
    """In the right-hand wall: a mouth of dressed stone, a hood up into the roof, a pot on its crane."""
    x, y, _ = FIRE
    w, d = 1.9, .62
    f = X1 - d
    K.block(f, X1 + .2, y - w / 2 - .34, y - w / 2, 0, 1.42, 301, .018, "lfr", tones=R.WARM_STONE, dust=0, soot=((.3, 1.2, .5),))
    K.block(f, X1 + .2, y + w / 2, y + w / 2 + .34, 0, 1.42, 311, .018, "lfr", tones=R.WARM_STONE, dust=0, soot=((.3, 1.2, .5),))
    K.block(f + .10, X1 + .2, y - w / 2 - .36, y + w / 2 + .36, 1.40, 1.74, 315, .02, "flr", tones=R.WARM_STONE, dust=0)
    beam((f - .02, y - w / 2 - .46, 1.55), (f - .02, y + w / 2 + .46, 1.55), .26, .30, R.OAK(), bow=.01)
    # the hood leans back into the wall
    n = 60
    T, S = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, 70))
    half = (w / 2 + .40) * (1 - .52 * S)
    Z = 1.68 + 3.9 * S
    Xf = f + .02 + .30 * S + .012 * K.fbm(T * 5, S * 9, 4, 5)
    lime = np.ones(T.shape + (3,)) * np.array(K.hexc("#8b7e6a")) * (1 + .22 * K.fbm(T * 4, S * 7, 5, 6)[..., None])
    sm = K.smooth(.95, .05, S * 2.2 + .5 * np.abs(T - .5) + .25 * K.fbm(T * 3, S * 3, 4, 8))[..., None]
    lime = lime * (1 - .82 * sm)
    K.mesh("hood", np.stack([Xf, y + half * (1 - 2 * T), Z], -1).reshape(-1, 3), K.grid_faces(n, 70), K.painted("limewash", .95), np.clip(lime, 0, 1).reshape(-1, 3))
    for s in (-1, 1):
        V = [(f + .02 + .30 * t, y + s * (w / 2 + .40) * (1 - .52 * t), 1.68 + 3.9 * t) for t in (0, 1)] + [(X1 + .1, y + s * (w / 2 + .40) * (1 - .52 * t), 1.68 + 3.9 * t) for t in (1, 0)]
        K.mesh("hood", V, [(0, 1, 2, 3)], plain("limeside", "#6f6454", .95, vary=.4, scale=5, bump=.3), soft=False)
    # the back of the fire, black with years
    wall((X1 + .04, y + w / 2 + .1), (X1 + .04, y - w / 2 - .1), 1.7, step=.02, sd=321, dust=0, tones=("#0f0c0a", "#1b1613", "#2a231e"))
    K.slab(f - .55, X1, y - w / 2 - .30, y + w / 2 + .30, .07, 325, step=.02, tones=("#2b2621", "#4c443b", "#6c6256"), course=(.4, .6), wide=(.5, .9))
    K.block(f - .55, X1, y - w / 2 - .30, y - w / 2 - .29, -.02, .07, 327, .02, "f", dust=0)
    # what burns
    for a, l_, r_, h in ((84, .80, .060, .16), (100, .72, .052, .22), (70, .76, .055, .24), (118, .60, .046, .30), (60, .56, .042, .34)):
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        log((x - c * l_ / 2 + .06, y - s_ * l_ / 2, .13), (x + c * l_ / 2 - .02, y + s_ * l_ / 2, .13 + h), r_, bark="#1d1713", group="charlog", sawn="#2c221a")
    R.coals(x, y, .10, .42)
    for s_ in (-.36, .36):
        tube([(x - .34, y + s_, .07), (x - .34, y + s_, .40), (x - .36, y + s_, .46)], .016, iron(), 8)
        tube([(x - .34, y + s_, .20), (x + .30, y + s_, .20)], .014, iron(), 8)
    # crane and pot, pulled off the flames: there isn't much in it
    tube([(X1 - .10, y - .86, .3), (X1 - .10, y - .86, 1.34)], .018, iron(), 8)
    tube([(X1 - .10, y - .86, 1.26), (x - .10, y - .50, 1.28), (x - .30, y - .34, 1.27)], .014, iron(), 8)
    tube([(x - .28, y - .36, 1.27), (x - .28, y - .36, .98)], .006, iron(), 6)
    px, py, pz, r = x - .28, y - .36, .62, .17
    lathe([(0, 0), (r * .60, .012), (r * .95, .09), (r, .17), (r * .92, .255), (r * .98, .272), (r * .90, .272), (r * .86, .24), (0, .20)], iron("pot", "#1b1a19", "#3a2417", .5), (px, py, pz), n=46)
    tube([(px + r * .95 * math.cos(t), py, pz + .25 + .115 * math.sin(t)) for t in np.linspace(0, math.pi, 12)], .006, iron(), 6)
    # firewood, less than there should be
    for j in range(4):
        for i in range(6 - j):
            yy = y + w / 2 + .52 + i * .155 + j * .07
            split_log((X1 - .52, yy, .07 + j * .125), (X1 - .10, yy + K.R.uniform(-.02, .02), .07 + j * .125), .078)
    split_log((f - .75, y + .62, .07), (f - .40, y + .98, .08), .075)
    K.LIGHTS["fire"] = [(x - .10, y - .18, .42), (x - .04, y + .16, .52), (x + .02, y, .80)]


def wartable():
    """A door laid across two barrels."""
    x, y, h = .98, 3.35, .87
    barrel((x - .66, y + .02, 0), .845, .30)
    barrel((x + .66, y - .03, 0), .845, .30)
    with K.made() as it:
        oak = R.OAK()
        for k in range(5): plank((-1.04 + K.R.uniform(-.012, .012), -.42 + k * .21, 0), (1.04 + K.R.uniform(-.012, .012), -.42 + k * .21, 0), .203, .050, mat=oak)
        for u in (-.72, .74):
            plank((u, -.50, .029), (u, .50, .029), .075, .012, mat=iron())
            for v in (-.4, -.13, .13, .4): lathe([(0, 0), (.016, 0), (.010, .009), (0, .011)], iron(), (u, v, .034), n=8)
        tube([(.93 + .045 * math.cos(t), .045 * math.sin(t), .040) for t in np.linspace(0, 6.283, 16)], .008, iron(), 8)
    K.turn(it, (x, y, h), (0, 0, -3))
    t = h + .030
    R.paper((x - .06, y - .02, t), 1.02, .70, -5, 3, .020, R.chart)
    # what holds it down
    K.turn(lathe_knife(), (x - .52, y - .20, t + .012), (0, 0, 62))
    lump((x + .40, y - .30, t), (.055, .042, .032), plain("pebble", "#5d5850", .8, vary=.4, scale=9), .12)
    tin = iron("tin", "#5b5a56", "#6b5138", .45)
    lathe([(0, 0), (.042, 0), (.042, .034), (.044, .036), (.044, .048), (0, .050)], tin, (x + .38, y + .27, t), n=30)
    cup((x + .58, y + .32, t), rot=2.2)
    lantern((x - .82, y + .24, t), 1.30, "tent")
    R.candle((x + .84, y + .22, t), .062, .019, "tent", True, .030)
    R.tome((x + .60, y - .24, t), 14, .92, True, 7, "#3a2f22")
    lathe([(0, 0), (.026, 0), (.030, .012), (.024, .034), (.013, .040), (.014, .047), (.009, .047), (0, .036)], plain("inkpot", "#20242a", .25, vary=.2), (x + .86, y - .16, t), n=24)
    R.quill((x + .862, y - .155, t + .030), 200, 24)
    for u, v in ((.10, .10), (.155, .06), (.12, .155), (-.22, .16), (-.17, .20)):  # who stands where: hazelnuts
        lump((x + u, y + v, t + .012), (.011, .011, .011), plain("nut", "#6a4122", .5, vary=.3), .06, sub=3)
    # the brazier and the stool that is always the same man's
    R.brazier((-.78, 4.35, 0))
    R.stool((-1.28, 3.72, 0), .45, 10)
    R.stool((2.62, 3.55, 0), .47, 40)
    R.stool((1.75, 2.35, 0), .46, 80)


def lathe_knife():
    steel = plain("steel", "#8b8d90", .28, 1.0, vary=.2, scale=30, bump=.1, dist=.002)
    with K.made() as it:
        prof = [(.0, -.013), (.16, -.013), (.215, .001), (.17, .012), (.0, .013)]
        V = [(a, b, s * (.0018 if i not in (2,) else .0002)) for s in (-1, 1) for i, (a, b) in enumerate(prof)]
        n = len(prof)
        K.mesh("blade", V, [(0, 4, 3, 1), (1, 3, 2, 2), (5, 6, 8, 9), (6, 7, 8, 8)] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], steel, soft=False)
        beam((-.012, -.034, 0), (-.012, .034, 0), .014, .016, iron(), rough=0)
        tube([(-.018, 0, 0), (-.07, 0, .001), (-.12, 0, 0)], .0125, wood_grip(), 10)
        lathe([(0, 0), (.015, .002), (.017, .010), (.010, .020), (0, .022)], iron(), (-.120, 0, 0), n=14, tilt=(0, -90, 0))
    return it


def wood_grip():
    return plain("grip", "#3a2114", .55, vary=.5, scale=40, bump=.4, dist=.002)


def tables():
    """Where they eat."""
    for x, y, r in ((-2.35, 6.0, 90), (-2.45, 9.4, 91)):
        R.table((x, y, 0), 2.9, .82, .74, r)
        for s in (-1, 1): R.bench((x + s * .72, y + K.R.uniform(-.12, .12), 0), 2.7, r + K.R.uniform(-2.5, 2.5))
    z = .745
    for x, y in ((-2.20, 5.15), (-2.62, 5.75), (-2.12, 6.62), (-2.55, 8.75), (-2.30, 9.9)): bowl((x, y, z), fill=None)
    for x, y, q in ((-2.62, 5.30, 1), (-2.10, 6.05, 3), (-2.60, 6.95, 5), (-2.2, 9.2, 2)): cup((x, y, z), rot=q)
    R.candle((-2.36, 5.92, z), .085, .017, "wall", True, .034)
    R.candle((-2.42, 9.25, z), .06, .017, "wall", True, .034)
    K.turn(lathe_knife(), (-2.42, 5.48, z + .014), (0, 0, 200))
    # cards on the far table: somebody left in the middle of a hand
    ivory = plain("card", "#b9ab8c", .7, vary=.25, scale=30, bump=.1)
    for i in range(7):
        a, px, py = K.R.uniform(-.5, .5), -2.3 + K.R.uniform(-.12, .12), 8.45 + K.R.uniform(-.16, .16)
        c, s = math.cos(a), math.sin(a)
        K.mesh("card", [(px + c * p - s * q, py + s * p + c * q, z + .003 + i * .001) for p, q in ((-.03, -.045), (.03, -.045), (.03, .045), (-.03, .045))], [(0, 1, 2, 3)], ivory)


def walls():
    R.shell(X0, X1, Y0, Y1, H + .15, 331, left=((4.95, 5.85, 1.45, 2.65), (7.40, 8.30, 1.45, 2.65), (9.90, 10.80, 1.45, 2.65)), right=((Y1 - 8.5, Y1 - 6.6, 0, 1.45),), back=((3.35, 4.45, 0, 2.05),),
            soot=(((5.4, 2.9, .5),), ((5.6, 2.3, 1.6), (Y1 - 3.9, 1.2, .5)), ()), step=.02, tones=R.WARM_STONE)
    R.behind(X0, X1, Y0 - .4, H)
    for y in (4.20, 6.65, 9.15): R.window("l", y, 1.45, 2.65, .90, .55, 2, 74 if y < 5 else 80, x=X0)
    R.door("b", X0 + 3.9, 1.04, 2.02, Y1, 0, (), 5)
    R.rafters(X0, X1, .6, Y1, H, 5, 2.5)
    for y in (2.55, 7.95, 12.4):  # posts along the left, with their braces
        x = X0 + .16
        beam((x, y, 0), (x, y, H), .20, .20, R.OAK())
        beam((x + .02, y, H - .75), (x + .72, y, H - .05), .11, .11, R.OAK())
    # the gable: boards, and a hatch for the smoke with its shutter propped open
    cx, half, rise = (X0 + X1) / 2, (X1 - X0) / 2, 2.6
    N = 36
    for i in range(N):
        x = X0 + (i + .5) * (X1 - X0) / N
        top = H + .12 + rise * (1 - abs(x - cx) / half)
        if abs(x - cx) < .42:
            plank((x, Y1 - .02, H + .05), (x, Y1 - .02, H + .98), (X1 - X0) / N - .006, .03, up=(0, 1, 0), mat=R.BOARD())
            plank((x, Y1 - .02, H + 1.62), (x, Y1 - .02, top + .1), (X1 - X0) / N - .006, .03, up=(0, 1, 0), mat=R.BOARD())
        else:
            plank((x, Y1 - .02, H + .05), (x, Y1 - .02, top + .1), (X1 - X0) / N - .006, .03, up=(0, 1, 0), mat=R.BOARD())
    K.OPENINGS.append({"at": (cx, Y1 + .02, H + 1.3), "into": (0, -1, 0), "w": .84, "h": .64})
    banner(1.62, Y1 - .07, 3.28, 1.15, 1.75)
    # pegs with cloaks beside the door, spears in the corner, boots in a row: one place is empty
    plank((-2.55, Y1 - .03, 1.72), (-1.05, Y1 - .03, 1.72), .12, .03, up=(0, 1, 0), mat=R.OAK())
    for i, (x, w, l_, c) in enumerate(((-2.35, .52, 1.22, "#3a3230"), (-1.93, .46, 1.05, "#4a3a2a"), (-1.27, .50, 1.18, "#33383a"))): R.cloak((x, Y1 - .04, 1.72), w, l_, c, sd=i + 3)
    from yard import boots
    for i, x in enumerate((.42, .78, 1.14, 1.86, 2.22)): boots((x, Y1 - .30 + K.R.uniform(-.04, .04), .012), 180 + K.R.uniform(-14, 14))
    m = K.wood("haft", "#4a3018", "#85602f", "#b48c50", along=2)
    for i in range(5):
        a, b = (2.75 + i * .17, Y1 - .55 - .05 * i, 0), (2.95 + i * .15, Y1 - .07, 2.15 + K.R.uniform(-.1, .1))
        tube([a, b], .015, m, 8)
        lathe([(.014, 0), (.018, .02), (.012, .08), (.034, .14), (.024, .24), (.001, .34)], plain("steel", "#8b8d90", .3, 1.0, vary=.2, scale=30, bump=.1, dist=.002), b, n=4, soft=False)
    # what is left of the stores, and what has already gone: empty hooks
    for y in (3.45, 6.35, 9.25):
        for x in (-1.2, .4, 1.5):
            tube([(x, y, H - .06), (x, y, H - .16), (x + .03, y, H - .20), (x + .05, y, H - .16)], .005, iron(), 6)
    R.herbs((-1.2, 6.35, H - .40), 12, .26, 4)
    sack((-3.72, 3.15, 0), (.30, .24, .36), .4)
    sack((-3.70, 3.72, 0), (.28, .22, .16), 1.2, lean=(8, 0))
    crate((-3.62, 1.95, 0), (.62, .50, .42), .1)
    barrel((-3.66, 10.9, 0))
    barrel((-3.05, 12.3, 0), .8, .28)
    lantern((X0 + .42, 7.95, 1.92), 1.2, "wall", hook=.12)
    beam((X0 + .1, 7.95, 2.24), (X0 + .56, 7.95, 2.26), .05, .05, iron())
    R.straw(X0 + .3, X1 - .8, .8, Y1 - .3, 900, .006, 5)


def banner(x, y, top, w, h):
    """The company's colours: an ember in a broken ring."""
    n, m = 150, 210
    U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m))
    X, Zz = U * w / 2, -V * h
    col = np.ones((m, n, 3)) * np.array(K.hexc("#4f1d16")) * (1 + .25 * K.fbm(U * 3, V * 5, 5, 61))[..., None]
    a, b = X / .36, (Zz + h * .44) / .36
    d, t = np.hypot(a, b), np.arctan2(a, b)
    gap = np.minimum.reduce([np.abs((t - q + np.pi) % (2 * np.pi) - np.pi) for q in (0.0, 2.1, -2.1)])
    ring = K.smooth(.075, .045, np.abs(d - .92)) * K.smooth(.10, .16, gap)
    f = np.clip((b + .62) / 1.18, 0, 1)
    flame = K.smooth(.03, -.02, np.abs(a - .10 * np.sin(b * 4.2)) - .44 * np.sin(np.pi * f ** .62) ** .9 * (1 - f ** 2.2)) * (b > -.62) * (b < .56)
    core = K.smooth(.03, -.02, np.abs(a + .03) - .17 * np.sin(np.pi * np.clip((b + .60) / .62, 0, 1)) ** .8) * (b > -.60) * (b < .02)
    k = np.clip(np.maximum(ring, flame - core), 0, 1) * (.75 + .35 * K.fbm(U * 14, V * 20, 4, 62))
    k = np.clip(k, 0, 1)[..., None]
    col = col * (1 - k) + np.array(K.hexc("#b98a4a")) * k
    hem = K.smooth(.93, .97, np.maximum(np.abs(U), 1.0 * V))[..., None]
    col = col * (1 - .45 * hem)
    fold = .030 * np.sin(U * 5.2 + .8) * (.35 + V) + .014 * np.sin(U * 11 + 2)
    keep = (V[:-1, :-1] < 1 - .10 * (.5 + .5 * np.cos(U[:-1, :-1] * np.pi * 3)) - .03 * np.abs(K.fbm(U[:-1, :-1] * 9, U[:-1, :-1] * 0, 3, 63)))
    v, fc, c = K.compact(np.stack([x + X * (1 - .02 * V), y - .05 - fold, top + Zz], -1).reshape(-1, 3), K.grid_faces(n, m, keep), np.clip(col, 0, 1).reshape(-1, 3))
    K.mesh("banner", v, fc, K.painted("dyed", .95, grain=260, bump=.35, dist=.001), c)
    beam((x - w / 2 - .10, y - .05, top + .02), (x + w / 2 + .10, y - .05, top + .02), .035, .035, R.OAK())
    for q in (-1, 1): rope((x + q * w * .42, y - .05, top + .03), (x + q * .10, y, top + .34), .004, 0)


def today(variant):
    """On the stool that is always the same man's, another day."""
    x, y, t = -1.28, 3.72, .462
    if variant == "day1":  # his gloves, and a roll of bandage
        g = plain("glove", "#3a2415", .6, vary=.5, scale=12, bump=.4, dist=.003)
        for u, a in ((-.05, 14), (.06, -22)):
            with K.made() as it:
                K.lump((0, 0, .020), (.045, .062, .017), g, .06, sub=4)
                for k in range(4): tube([(-.030 + k * .020, .050, .020), (-.034 + k * .023, .110 - .010 * abs(k - 1.4), .014)], .0095, g, 8, taper=.8)
                tube([(.040, .0, .020), (.074, .040, .016)], .0105, g, 8, taper=.8)
                K.lathe([(.034, 0), (.038, .05), (.044, .085), (.040, .085)], g, (0, -.050, .020), n=20, tilt=(90, 0, 0), sq=.45)
            K.turn(it, (x + u, y - .01, t + (.018 if u > 0 else 0)), (0, 0, a))
    elif variant == "day2":  # a bowl scraped clean, the spoon in it
        K.bowl((x, y, t), .092, fill="#1c130d")
        tube([(x + .03, y - .02, t + .035), (x + .10, y - .07, t + .085), (x + .165, y - .115, t + .115)], .0055, plain("spoon", "#7c5a36", .7, vary=.4, scale=30), 8)
    elif variant == "day3":  # something half carved, the knife in the wood, shavings on the floor
        with K.made() as it: K.bird(False)
        K.turn(it, (x - .03, y + .02, t), (0, 0, 28))
        tube([(x + .02, y - .10, t + .012), (x + .11, y - .075, t + .012)], .0095, K.wood("haft", "#4a3018", "#85602f", "#b48c50", along=2), 8)
        K.mesh("blade", [(x - .075, y - .128, t + .010), (x + .02, y - .108, t + .010), (x + .02, y - .092, t + .013), (x - .055, y - .110, t + .012)], [(0, 1, 2, 3)], plain("steel", "#8b8d90", .3, 1.0, vary=.2, scale=30, bump=.1, dist=.002), soft=False)
        w = plain("whittled", "#94714a", .7, vary=.35, scale=26, bump=.7, dist=.004)
        K.seed(6)
        for _ in range(34):
            a, d = K.R.uniform(0, 6.28), K.R.uniform(.08, .34)
            px, py = x + d * math.cos(a), y - .05 + d * math.sin(a) * .8
            r_ = K.R.uniform(.010, .020)
            tube([(px + r_ * math.cos(q), py + .004 * q, .022 + r_ + r_ * math.sin(q)) for q in np.linspace(0, 4.6, 9)], .0022, w, 4)


def bought(what):
    if what == "pot":  # at his place at the long table, a lid on it: for whoever was away for a day
        from yard import warm_pot
        warm_pot((-2.45, 4.88, .745))


def build(deep=False, variant=""):
    K.seed(41)
    walls()
    hearth()
    wartable()
    tables()
    if variant.startswith("day"): today(variant)
    if variant.startswith("kit_"): bought(variant[4:])


assert tube_ring and rope
