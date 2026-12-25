"""Beside the halt: canvas drawn out from the loaded sledge, the war table under it, the medic's travelling chest."""
import math

import numpy as np

import halt
import kit as K
import rooms as R
from kit import barrel, cloth, crate, cup, lantern, lathe, log, plain, plank, rope, sack, sheet, smooth, tube, turn, wood
from sick import oil

FIRE = (6.9, 2.75)  # beside the reader, out of the picture: only its light is seen
CAM = {"at": (0.0, 0.0, 1.50), "yaw": 0.0, "fov": 75.0, "horizon": .53}
SIZE = (2240, 1052)
FACING = 160.0
ORDER = ["sky", "glowE", "glowW", "sunE", "sunN", "sunW", "moon", "fire1", "fire2", "fire3", "post", "wall"]
CROPS = {"day": (.105, .715, .272, .965), "kit_ribbon": (.550, .662, .592, .765), "kit_wax": (.594, .664, .630, .702), "kit_glass": (.781, .610, .815, .705), "kit_bell": (.530, .115, .568, .300), "kit_board": (.574, .115, .678, .400),
         "kit_kettle": (.612, .738, .716, .900), "kit_index": (.436, .800, .530, .975), "kit_almanac": (.196, .190, .246, .400), "kit_herbs": (.128, .110, .194, .370), "kit_satchel": (.822, .110, .906, .430),
         "kit_pins": K.crop_of(CAM, SIZE, 1.52, 2.04, 3.95, 4.0, 1.95, 2.52), "kit_slips": K.crop_of(CAM, SIZE, -1.10, -.88, 5.18, 5.36, 1.29, 1.45), "kit_lamp": K.crop_of(CAM, SIZE, -1.72, -1.50, 5.20, 5.38, 1.29, 1.50)}


def bought(what):
    """What comes from Dagmar's stall, at its place under the canvas."""
    import sick
    if what == "all":  # to look at
        for k in CROPS:
            if k != "day": bought(k[4:])
        return
    K.seed(36)
    t, yr = .78, 3.985  # the table's top; under the ridge
    if what == "ribbon": sick.ribbon((.50, 4.82, t + .030), 4.575)
    elif what == "wax": sick.bought("wax", (.585, 4.935, t))
    elif what == "glass": sick.sandglass((2.20, 4.84, t))
    elif what == "bell":
        with K.made() as it: sick.bought("bell", (-.35, .17, -.130))
        K.turn(it, (.31, yr, 2.23), (0, 4, 0), 1.35)
        rope((.31, yr, 2.22), (.31, yr, 2.53), .005, 0)
    elif what == "board": sick.slate((.80, yr, 2.04)); rope((.80, yr - .01, 2.37), (.80, yr, 2.54), .004, 0)
    elif what == "kettle":
        from yard import kettle
        kettle((.985, 3.90, .372), .78)
    elif what == "index": sick.drawers((-.14, 4.52, .0))
    elif what == "almanac": sick.almanac((-1.72, yr, 2.02)); rope((-1.72, yr - .01, 2.23), (-1.72, yr, 2.53), .003, 0)
    elif what == "herbs":
        for u, c, sd in ((-2.10, "#5c5a34", 41), (-1.95, "#4b5236", 42)): R.herbs((u, yr, 2.30), 15, .28, sd, c)
    elif what == "satchel": sick.satchel((2.24, yr + .06, 2.34))
    elif what == "pins":  # on a lath under the ridge, over the table, where the eyes go
        for u in (1.60, 1.96): rope((u, yr, 2.10), (1.78 + (u - 1.78) * .8, yr, 2.53), .003, 0)
        K.plank((1.55, yr + .008, 2.085), (2.01, yr + .008, 2.090), .050, .012, up=(0, -1, 0), mat=wood("lath", "#4a2f1b", "#6d4727", "#93683d", along=0))
        sick.notes((1.78, yr, 2.040))
    elif what == "slips": sick.slips((-1.02, 5.27, 1.306))
    elif what == "lamp": sick.oil(-1.61, 5.285, 1.306, s=1.0, lit=False)  # its flame is the page's (lit, in places.py)


def today(variant):
    """Her stool: what lies there is what she was at when somebody called."""
    x, y, z = -1.80, 4.08, .447
    if variant == "day1":
        R.tome((x + .01, y, z - .012), 24, .80, True, 71, "#3d2519")
        cup((x + .30, y - .26, .01), rot=.6)
    elif variant == "day2":
        lathe([(0, .008), (.10, .008), (.145, .08), (.156, .082), (.150, .088), (.140, .082), (.095, .018), (0, .018)], K.iron("tin", "#5b5a56", "#6b5138", .45), (x, y, z - .012), n=40)
        lathe([(0, .056), (.126, .056)], plain("water", "#1a2226", .05, vary=.1, bump=0), (x, y, z - .012), n=40)
        U, V = np.meshgrid(np.linspace(-1, 1, 40), np.linspace(0, 1, 50))
        sheet(np.stack([x + .10 + U * .07 + .01 * np.sin(V * 9), y - .10 - .055 * np.sin(np.minimum(V * 3, 1.57)), z + .080 + .012 * np.sin(U * 5) - np.clip(V - .3, 0, 1) * .26], -1), cloth("wrap", "#8b806c", "#5d5444", through=0), group="rag", thick=.003)
    elif variant == "day3":
        for i in range(5): lathe([(0, 0), (.030, 0), (.034, .02), (.034, .05), (.030, .07), (0, .07)], plain("bandage", "#a89c86", .95, vary=.2, scale=60, bump=.5), (x - .06 + .066 * (i % 3) + .03 * (i > 2), y + .02 - .06 * (i > 2), z - .010 + .070 * (i > 2) * 0), n=26)
        R.bottle((x + .09, y + .07, z - .010), .024, .13, "#1f3a34")
    else: sock((x, y, z))


def ground():
    g = K.Ground(-10.5, 11.0, 2.7, 17.0, step=.0125, sd=81, swell=.10)
    g.Z += (.22 * smooth(3.4, 7.5, np.abs(g.X)) * (1 + .5 * K.fbm(g.X * .5, g.Y * .5, 3, 63)) + .18 * smooth(12.5, 16.5, g.Y)).astype(np.float32)
    g.path([(10.8, 5.2), (6.4, 4.4), (3.6, 3.9), (.8, 3.7)], .60, .10, .45)
    g.rut([(10.8, 6.2), (5.2, 6.6), (1.4, 5.9), (-1.5, 5.3)], deep=.055)
    for x, y, a, b in ((.9, 5.0, 2.3, 1.35), (-1.7, 5.2, 1.7, 1.1)):  # what the canvas keeps dry, and many feet
        k = smooth(1.12, .72, np.hypot((g.X - x) / a, (g.Y - y) / b) * (1 + .22 * K.fbm(g.X * .9, g.Y * .9, 3, 71))).astype(np.float32)
        g.worn, g.dirt = np.maximum(g.worn, k), np.maximum(g.dirt, k * .62)
        g.Z -= .07 * k
    g.milling(1.0, 4.1, 1.5, 60, .05)
    g.milling(-1.5, 4.2, 1.0, 34, .045)
    for off in (-.25, 0, .22): g.walk([(9.6, 4.9 + off), (6.4, 4.2 + off), (3.0, 3.6 + off)], deep=.07)
    g.walk([(-1.8, 3.9), (-3.6, 3.7), (-5.4, 4.9), (-8.2, 7.6)], deep=.12)
    g.walk([(2.6, 7.6), (3.4, 9.6), (2.9, 13.0), (3.6, 16.6)], deep=.12)
    return g


def canvas():
    pole = wood("pole", "#2a1d12", "#55402b", "#86704f", along=2)
    linen = cloth("canvas", "#b3a17c", "#94825e", through=.34, seams=5, frost=.35)
    x0, x1, yf, zf, yb = -2.95, 2.75, 3.95, 2.50, 7.9
    for x, k in ((x0 + .10, 1), (x1 - .12, 0)):  # two forked poles in front, the ridge laid in them
        log((x - .02, yf + .02, -.1), (x + .02, yf, zf + .26), .042, cut=False)
        log((x + .02, yf, zf - .16), (x + .17, yf + .02, zf + .16), .026, cut=False)
    log((x0 - .30, yf, zf + .02), (x1 + .34, yf, zf + .07), .040, cut=False)
    nu, nv = 130, 78
    U, S = np.meshgrid(np.linspace(x0, x1, nu), np.linspace(0, 1, nv))
    top = zf + .055 + .05 * (U - x0) / (x1 - x0)
    between = np.abs(np.sin(np.pi * (U - x0) / (x1 - x0) * 5))  # it is tied down at six places and hangs a little between them
    sag = (.13 + .05 * between) * np.sin(np.pi * S) + .05 * between * S ** 2
    Z = top * (1 - S) + .16 * S - sag + .010 * K.fbm(U * 1.6, S * 5, 3, 12) + .006 * np.sin(U * 21 + 3 * np.sin(S * 4)) * S
    Y = yf - .06 + (yb - yf) * S
    for c, x in ((0, x0), (nu - 1, x1)):  # the sides pull in where they hang free
        U = U + (x * -.055) * np.exp(-np.abs(U - x) / .35) * np.sin(np.pi * S)
    P = np.stack([U, Y, Z], -1)
    sheet(P, linen, group="canvas")
    for c in (0, nu - 1):  # guyed out at the sides
        a = P[int(nv * .55), c]
        out = a + np.array(((-1 if c == 0 else 1) * 1.15, .25, 0))
        out[2] = .05
        rope(a, out, .008, .02)
        K.beam(out + np.array((.04, 0, -.12)), out + np.array((-.04, 0, .13)), .035, .03, pole)
    # an edge that hangs over the ridge, and what is hung there out of the wet
    n2, m2 = 130, 12
    U, S = np.meshgrid(np.linspace(x0, x1, n2), np.linspace(0, 1, m2))
    ragged = .15 + .035 * np.sin(U * 5.1) + .02 * np.sin(U * 13.7 + 1)
    sheet(np.stack([U, yf - .062 - .02 * S - .018 * np.sin(U * 9) * S, zf + .055 + .05 * (U - x0) / (x1 - x0) - ragged * S], -1), linen, group="canvas")
    for x, s, c in ((-2.52, 1, "#4b5236"), (-2.30, 2, "#5c5a34"), (-.42, 3, "#59502f")): R.herbs((x, yf + .03, zf - .20), 13, .25, s, c)
    for x, a in ((-1.10, 0), (-.86, 5)): snowshoe((x, yf + .04, zf - .10), a)
    lantern((1.32, yf + .05, 1.58), 1.35, "post", hook=.50)


def snowshoe(at, lean):
    """Hung up by its tail: a bent rim, gut laced across."""
    m, gut = wood("ash", "#2e2216", "#5c4830", "#8d7450", along=2, rough=.75), plain("gut", "#8a7a5a", .7)
    x, y, z = at
    prof = lambda t: (.135 * math.sin(math.pi * t) ** .62 * (1 - .25 * t), -.10 - .66 * t)  # noqa: E731
    pts = [prof(t) for t in np.linspace(0, 1, 26)]
    with K.made() as it:
        tube([(a, 0, b) for a, b in pts] + [(-a, 0, b) for a, b in reversed(pts[:-1])], .0095, m, 8)
        for t in (.30, .68): tube([(-prof(t)[0], 0, prof(t)[1]), (prof(t)[0], 0, prof(t)[1])], .010, m, 6)
        for i in range(11):
            t0, t1 = .10 + i * .075, .10 + i * .075 + .16
            for s in (-1, 1): tube([(s * prof(t0)[0], 0, prof(t0)[1]), (-s * prof(min(.97, t1))[0], 0, prof(min(.97, t1))[1])], .0022, gut, 4)
        rope((0, 0, -.10), (0, 0, .06), .004, 0)
    turn(it, at, (0, lean, 8))


def war_table():
    """A lid of planks across a barrel and a crate; the valley on it, on hide, and how far they have come."""
    x, y, h = 1.28, 4.92, .76
    wd = wood("board", "#22170e", "#493320", "#775839", along=2)
    barrel((x + .62, y + .05, 0), .72, .27)
    crate((x - .62, y + .02, 0), (.56, .52, .36), .06)
    crate((x - .60, y + .02, .36), (.52, .48, .35), -.05)
    for k in range(4): plank((x - 1.02 + .02 * (k % 2), y - .33 + k * .205, h), (x + 1.04 - .03 * (k % 3), y - .33 + k * .205, h), .195, .036, mat=wd)
    t = h + .020
    R.paper((x + .06, y - .02, t), 1.12, .66, -3, 5, .030, trail_chart, "#8f7448", 260)
    # carved counters, as many as there are pairs
    r = np.random.default_rng(3)
    for i in range(13):
        a, b = x - .24 + .085 * i + r.uniform(-.02, .02), y - .10 + .10 * math.sin(i * .9) + r.uniform(-.02, .02)
        lathe([(0, 0), (.0115, 0), (.012, .010), (.007, .016), (.0085, .024), (0, .028)], plain("peg", "#b89a68" if i % 5 else "#5a2a1c", .6, vary=.3), (a, b, t + .008), n=16)
    R.candle((x + .84, y + .20, t), .050, .018, "wall", True, .034)
    R.tome((x - .80, y - .12, t), 9, .86, True, 12, "#2b2018")
    R.quill((x - .57, y - .20, t + .020), 200, 24)
    cup((x + .72, y - .20, t), rot=1.1)
    K.bowl((x - .72, y + .22, t))
    tube([(x + .46, y + .14, t + .004), (x + .52, y + .12, t + .085)], .008, plain("grip", "#2a1c12", .6), 8)  # a knife holds the hide down
    crate((x - .30, y - 1.02, 0), (.44, .34, .36), .35)
    log((x + 1.05, y - .98, -.02), (x + 1.07, y - .98, .42), .17)


def trail_chart(U, V):
    k = R.chart(U * .9 + .08, V * .9)
    way = np.abs(V + .42 - .55 * smooth(-1, 1, U) - .10 * np.sin(U * 6))
    k = np.maximum(k * .8, .95 * smooth(.020, .010, way) * (np.sin(U * 34) > -.1) * (U < .35))
    for i in range(11):
        x = -.80 + i * .105
        y = -.42 + .55 * float(smooth(-1, 1, np.array(x))) + .10 * math.sin(x * 6)
        k = np.maximum(k, .9 * smooth(.034, .024, np.hypot((U - x) * 1.5, V - y)))
    return k


def chest(x, y, z, rot=0.0):
    """The medic's travelling chest, stood on end and opened like a cupboard: books on one side, glass on the other."""
    wd, brass = wood("chest", "#2a160d", "#5a3119", "#87552d", along=2, rough=.6), plain("brass", "#8a6a34", .35, 1.0, vary=.3, scale=14, bump=.15)
    w, d, h, t = .50, .23, .84, .016

    def half(sx, angle):
        with K.made() as it:
            to = lambda u, o, zz: (sx * (u + w / 2), -o, zz)  # noqa: E731  hinged at x = 0
            K.beam((sx * .004, -d / 2, 0), (sx * .004, -d / 2, h), d, t, wd, rough=.001) if False else None
            for u in (-w / 2 + t / 2, w / 2 - t / 2): plank((sx * (u + w / 2), -d / 2, 0), (sx * (u + w / 2), -d / 2, h), d, t, up=(1, 0, 0), mat=wd)
            plank((sx * w / 2, -t / 2, 0), (sx * w / 2, -t / 2, h), w - t, t, up=(0, 1, 0), mat=wd)
            for zz in (.010, .30, .575, h - .010): plank((sx * t, -d / 2, zz), (sx * (w - t), -d / 2, zz), d - .01, .014, mat=wd)
            for zz in (.012, h - .012):
                for u in (.02, w - .02): K.mesh("corner", R._box(sx * u, -d + .012, zz, .045, .028, .030), R.BOXF, brass, soft=False)
            if sx < 0:
                R.books(to, -.215, .20, .018, 31, (.16, .235), .03)
                R.books(to, -.215, .215, .308, 33, (.15, .225), .02)
                R.books(to, -.215, .06, .583, 35, (.13, .20), .03)
                R.crock(to(.13, .11, .583), .045, .11, "#6b5a48", True)
            else:
                for i in range(6): R.bottle(to(-.19 + i * .074, .11 + .02 * (i % 2), .308), .024 + .004 * (i % 2), .13 + .025 * (i % 3), ("#1f3a34", "#4a2c12", "#26303b")[i % 3])
                for i in range(4): R.crock(to(-.17 + i * .105, .11, .018), .042 + .006 * (i % 2), .10 + .03 * (i % 2), ("#6b5a48", "#7c6d57", "#51463a")[i % 3], i % 2 == 0)
                for i in range(4): lathe([(0, 0), (.028, 0), (.032, .02), (.032, .05), (.028, .066), (0, .066)], plain("bandage", "#a89c86", .95, vary=.2, scale=60, bump=.5), to(-.16 + .075 * i, .11, .583), n=24)
                R.bottle(to(.17, .12, .583), .026, .16, "#4a2c12")
        return turn(it, (0, 0, 0), (0, 0, angle))
    a = half(-1, 13) + half(1, -13)
    turn(a, (x, y, z), (0, 0, rot))


def load():
    crate((-.86, .0, .30), (.52, .62, .34), .03)
    sack((-.84, -.05, .64), (.27, .21, .19), .5)
    sack((-.50, .22, .30), (.22, .18, .30), 1.6)
    for x in (-1.02, -.70): rope((x, -.42, .28), (x + .02, .42, .28), .009, -.52)


DRY = []


def around(variant=""):
    K.sledge((-1.62, 5.35, .0), rot=.10, L=3.1, W=.92, load=load)
    crate((-1.30, 5.18, .30), (.86, .46, .16), .10)
    chest(-1.30, 5.38, .465, 5)
    # her corner: a crate for a table, the lamp, what she was mending
    x, y = -2.62, 4.62
    crate((x, y, 0), (.54, .42, .44), .2)
    oil(x - .10, y + .05, .445, "wall", .95)
    R.book((x + .16, y - .02, .447), .036, .13, .18, "#26303b", rot=70, flat=True)
    cup((x + .02, y - .13, .445), rot=.4)
    R.stool((-1.78, 4.10, 0), .43, 20)
    today(variant)
    # the rest of what twenty-six people pull
    barrel((-3.55, 5.75, 0), .84, .29)
    barrel((-4.15, 5.35, 0), .80, .28)
    sack((-3.45, 5.10, 0), (.27, .22, .30), .7)
    crate((3.45, 5.75, 0), (.70, .50, .42), -.25)
    crate((3.50, 5.75, .42), (.56, .42, .34), .15)
    with K.made() as it: sack((3.05, 5.00, 0), (.25, .20, .27), 2.2)
    DRY[:] = [o.name for o in it]  # half under the canvas: snow would lie on it in rags
    sack((3.55, 4.95, 0), (.23, .19, .25), .3, col="#6f5f46")
    m = wood("haft", "#4a3018", "#85602f", "#b48c50", along=2)
    for i in range(4): tube([(3.15 + i * .10, 6.45, .0), (3.02 + i * .07, 5.98, 1.98)], .015, m, 8)


def sock(at):
    x, y, z = at
    w = cloth("wool", "#5d5a50", "#3a372f", through=0)
    tube([(x + .10, y - .05, z + .030), (x + .02, y - .03, z + .034), (x - .06, y + .02, z + .030), (x - .10, y + .08, z + .024)], .030, w, 12, taper=.7)
    tube([(x + .02, y - .10, z + .060), (x + .07, y + .04, z + .064)], .0016, K.iron(), 5)


def build(deep=False, variant=""):
    K.seed(57)
    g = ground()
    g.build(lod=[(0, 1), (5.4, 2), (9.5, 3)])
    K.THE_GROUND = g
    canvas()
    war_table()
    around(variant)
    x, y = FIRE
    K.LIGHTS["fire"] = [(x - .14, y - .06, .40), (x + .15, y + .10, .44), (x, y, .80)]
    near = [o for o in K.SCENE.objects if o.type == "MESH" and o.name.split(".")[0] not in ("ground", "split")]
    keep = [o for o in near if o not in K.GROUPS.get("canvas", []) and o.name not in DRY]

    def dry(X, Y, Z):  # nothing under the canvas
        return 1 - smooth(-3.3, -2.9, X) * smooth(3.15, 2.7, X) * smooth(3.55, 3.95, Y) * smooth(8.0, 7.5, Y)
    K.settle(keep, -7.2, 7.4, 3.2, 14.8, .0125, .060, .055, ground=g.field, sd=5, bare=dry, group="snowcap")
    if variant.startswith("kit_"): bought(variant[4:])
    halt.woods(side=-1, sd=23, near=((-5.35, 7.6, .21, -.012), (5.95, 7.2, .18, .010)), lamp=False)
