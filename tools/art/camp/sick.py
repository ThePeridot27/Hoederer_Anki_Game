"""The infirmary: one cot, one narrow window towards the ridge, the medic's desk and the books she kept."""
import math

import numpy as np

import kit as K
import rooms as R
from kit import beam, cup, iron, lantern, lathe, lump, plain, plank, tube

CAM = {"at": (.10, -.35, 1.46), "yaw": 1.0, "fov": 78.0, "horizon": .505}
SIZE = (2240, 1052)
FACING = 170.0
INDOORS = True
ORDER = ["sky", "glowE", "glowW", "sunN", "moon", "tent", "post", "wall"]
LAMPS = {"wall": .5, "tent": .62, "post": .6}
SUNS = {"sunN": (176, 21), "moon": (168, 33)}
X0, X1, Y0, Y1, H = -2.35, 2.55, -1.1, 4.35, 2.42
LIME = ("#5d564a", "#8b806d", "#aa9d86")


def desk():
    x, y = 1.18, 3.98
    R.table((x, y, 0), 1.62, .62, .76, 0, 3, trestle=False)
    t = .766
    R.tome((x - .22, y - .08, t), 6, 1.05, True, 21, "#26303b")
    R.quill((x + .16, y + .06, t + .028), 210, 26)
    lathe([(0, 0), (.026, 0), (.030, .012), (.024, .034), (.013, .040), (.014, .047), (.009, .047), (0, .036)], plain("inkpot", "#20242a", .25, vary=.2), (x + .155, y + .062, t), n=24)
    R.paper((x + .10, y - .14, t), .20, .27, -22, 8, .010, lambda U, V: .75 * (np.sin(V * 46) > .55) * (np.abs(U) < .78 + .12 * np.sin(V * 9)) * (np.abs(V) < .85))
    # the lamp she looks at people by: brass, a glass chimney
    oil(x + .52, y - .02, t)
    R.crock((x + .72, y + .12, t), .05, .11, "#6b5a48", True)
    cup((x - .66, y + .10, t), rot=2.6)
    for i, (u, v, w, c) in enumerate(((-.60, -.10, .040, "#4d1f1a"), (-.60, -.095, .030, "#574a37"))):
        R.book((x + u, y + v, t + (.0 if i == 0 else .040)), w, .15, .21, c, rot=8 + 14 * i, flat=True)
    # shelves over it
    to = R.shelf((x + .02, Y1 - .01, 0), 1.76, (1.16, 1.52, 1.88), .25, "b", posts=False)
    for u in (-.80, 0, .80):
        for z in (1.16, 1.52, 1.88):
            beam(to(u, .015, z - .19), to(u, .015, z - .03), .035, .035, R.OAK())
            beam(to(u, .03, z - .16), to(u, .20, z - .035), .025, .025, R.OAK())
    R.books(to, -.86, .20, 1.16, 3, (.17, .25), .03)
    R.books(to, .44, .86, 1.16, 8, (.16, .23), .03)
    R.books(to, -.60, .84, 1.52, 5, (.16, .26), .05)
    for i, u in enumerate((-.84, -.76, -.67)): R.bottle(to(u, .10, 1.52), .026 + .004 * (i % 2), .13 + .03 * (i % 3), ("#1f3a34", "#4a2c12", "#26303b")[i])
    for i, u in enumerate((-.82, -.70, -.57, -.42, -.30, -.19)): R.crock(to(u, .12, 1.88), .040 + .010 * (i % 3), .09 + .02 * (i % 2), ("#6b5a48", "#7c6d57", "#51463a")[i % 3], i % 2 == 0)
    R.books(to, .02, .58, 1.88, 11, (.15, .21), .06)
    skull(to(.71, .12, 1.88))
    for i in range(4): lathe([(0, 0), (.030, 0), (.034, .02), (.034, .05), (.030, .07), (0, .07)], plain("bandage", "#a89c86", .95, vary=.2, scale=60, bump=.5), to(.30 + .045 * i - .02 * (i > 1), .12 - .05 * (i % 2), 1.16 + (.0)), n=26, tilt=(0, 0, 0))


def oil(x, y, z, group="tent", s=1.0, lit=True):
    B = plain("brass", "#8a6a34", .32, 1.0, vary=.3, scale=14, bump=.15)
    lathe([(0, 0), (.058 * s, 0), (.060 * s, .008 * s), (.030 * s, .020 * s), (.026 * s, .036 * s), (.052 * s, .056 * s), (.058 * s, .084 * s), (.046 * s, .108 * s), (.024 * s, .118 * s), (.026 * s, .132 * s), (0, .134 * s)], B, (x, y, z), n=40)
    tube([(x + .024 * s, y, z + .122 * s), (x + .044 * s, y - .006, z + .122 * s)], .003, B, 6)
    if lit: K.FLAMES.append({"group": group, "at": (x, y, z + .165 * s), "size": .040 * s, "kind": "candle"})


def skull(at):
    """Horned: a ram's, small, gone yellow. She teaches from it."""
    B = plain("bone", "#a3957a", .8, vary=.35, scale=22, bump=.35)
    x, y, z = at
    lump((x, y, z + .055), (.036, .050, .042), B, .06, sub=5, flat=.5)
    lump((x, y - .060, z + .036), (.020, .042, .024), B, .06, sub=4, flat=.5)
    for s in (-1, 1):
        lump((x + s * .021, y - .034, z + .060), (.009, .010, .010), plain("inside", "#0a0807", vary=.1, bump=0), .03, sub=3)
        tube([(x + s * (.024 + .030 * math.sin(t * .9)), y + .018 + .028 * math.sin(t), z + .088 + .026 * math.cos(t) - .010) for t in np.linspace(-.4, 4.1, 12)], .0105, plain("horn", "#5a4a38", .7, vary=.5, scale=60, bump=.6), 10, taper=.25)


# what comes from Dagmar's stall and belongs to the shelf: each at its own spot, so that they never lie on one another
CROPS = {"kit_ribbon": (.604, .690, .641, .805), "kit_bell": (.686, .655, .718, .738), "kit_glass": (.571, .630, .601, .716), "kit_wax": (.654, .698, .685, .738), "kit_kettle": (.729, .640, .782, .752),
         "kit_herbs": (.452, .210, .502, .400), "kit_board": (.459, .415, .519, .610), "kit_almanac": (.748, .400, .798, .580), "kit_index": (.592, .790, .690, .968), "kit_satchel": (.168, .455, .240, .700)}
CROPS["kit_pins"] = K.crop_of(CAM, SIZE, .70, 1.22, Y1 - .04, Y1, .92, 1.13)
CROPS["kit_slips"] = K.crop_of(CAM, SIZE, 1.36, 1.56, 3.70, 3.86, .766, .90)
CROPS["kit_lamp"] = K.crop_of(CAM, SIZE, .48, .68, 3.80, 3.98, .80, 1.04)
CROPS["day"] = K.crop_of(CAM, SIZE, -.60, -.20, Y1 - .02, Y1 + .06, 1.02, 1.40)


def bought(what, desk_=(1.18, 3.98, .766)):
    if what == "all":  # to look at
        for k in CROPS: bought(k[4:], desk_)
        return
    K.seed(35)
    x, y, t = desk_
    B = plain("brass", "#8a6a34", .32, 1.0, vary=.3, scale=14, bump=.15)
    if what == "ribbon": ribbon((x - .20, y - .10, t + .034), y - .325)
    elif what == "bell":
        with K.made() as it:
            lathe([(.052, 0), (.050, .004), (.041, .016), (.034, .040), (.024, .060), (.008, .068), (.006, .072), (.0, .072)], B, n=40)
            lathe([(.010, .072), (.012, .078), (.008, .092), (.012, .112), (.010, .126), (0, .130)], R.OAK(), n=20)
        K.turn(it, (x + .35, y - .17, t), (0, 0, 0), 1.0)
    elif what == "glass": sandglass((x - .385, y + .17, t))
    elif what == "wax":
        W = plain("wax", "#7d1a14", .35, vary=.2, scale=20, bump=.1)
        tube([(x + .10, y - .23, t + .010), (x + .20, y - .20, t + .010)], .0075, W, 10)
        lathe([(0, 0), (.015, .001), (.017, .004), (.013, .006), (0, .005)], W, (x + .15, y - .275, t + .004), n=22, wob=.12)
        lathe([(0, 0), (.011, 0), (.011, .010), (.007, .016), (.010, .034), (.008, .048), (0, .050)], R.OAK(), (x + .215, y - .265, t), n=18)
    elif what == "kettle":
        from yard import kettle
        kettle((x + .715, y - .13, t), .62)
    elif what == "herbs":
        for u, v, c, sd in ((-.06, 3.45, "#5c5a34", 41), (.10, 3.47, "#4b5236", 42)): R.herbs((u, v, H - .30), 15, .30, sd, c)
    elif what == "board": slate((.075, Y1 - .035, 1.37))
    elif what == "almanac": almanac((2.17, Y1 - .025, 1.47))
    elif what == "index": drawers((x + .02, y - .12, 0))
    elif what == "satchel": satchel((-1.98, Y1 - .06, 1.60))
    elif what == "pins": notes((x - .23, Y1 - .012, 1.03))
    elif what == "slips": slips((x + .27, y - .20, t))
    elif what == "lamp": oil(x - .60, y - .085, t + .073, s=.86, lit=False)  # its flame is drawn by the page (lit, in places.py): a light of its own would end at the edge of the piece
        # on the two books nobody has asked for


def notes(at, wall=True):
    """Somebody's own words, pinned up where the eyes go: slips of paper, each with its pin."""
    x, y, z = at
    P = plain("pin", "#b9b4a6", .25, 1.0, vary=.1, bump=0)
    for i, (u, v, w, h, a) in enumerate(((-.19, .01, .080, .105, 4), (-.09, -.025, .095, .070, -6), (.01, .02, .070, .095, 2), (.10, -.01, .090, .075, 7), (.19, .015, .075, .100, -3))):
        p = R.paper((0, 0, 0), w, h, 0, 40 + i, .004, lambda U, V, i=i: .75 * (np.sin(V * (17 + 3 * i) + i) > .40) * (np.abs(U) < .72 + .10 * np.sin(V * 7 + i)) * (np.abs(V) < .78), ("#c2b48e", "#b8a77e", "#cabd9a")[i % 3], 60)
        K.turn(p, (x + u, y - .006, z + v), (90, 0, a if wall else 0))
        lump((x + u, y - .016, z + v + h * .40), (.0055, .0055, .0055), P, .02, sub=2)


def slips(at):
    """The rest is for having to answer her."""
    x, y, z = at
    T = iron("tin", "#77756f", "#6b5138", .35)
    with K.made() as it:
        lathe([(0, .002), (.048, .002), (.050, .006), (.050, .060), (.052, .062), (.052, .066), (.048, .066), (.046, .010), (0, .008)], T, n=44)
        for i in range(12):  # strips of paper, standing in it like spills by a stove
            a, r_ = i * 2.4, .012 + .026 * ((i * 5) % 7) / 6
            u, v, h_ = r_ * math.cos(a), r_ * math.sin(a), .096 + .030 * ((i * 3) % 5) / 4
            t_, w = a + .6 * math.sin(i), .0105
            du, dv = w * math.cos(t_), w * math.sin(t_)
            K.mesh("slip", [(u - du, v - dv, .01), (u + du, v + dv, .01), (u * 1.5 + du, v * 1.5 + dv, h_), (u * 1.5 - du, v * 1.5 - dv, h_)], [(0, 1, 2, 3)], plain("slip" + str(i % 3), ("#c2b48e", "#a99870", "#d0c4a2")[i % 3], .9, vary=.15), soft=False)
        lathe([(0, 0), (.053, 0), (.053, .012), (.050, .012), (.050, .003), (0, .003)], T, (.092, -.022, .002), n=44)  # its lid beside it
    K.turn(it, (x, y, z), (0, 0, 14))


def today(variant):
    """On the sill, another day: whoever lies there has something to look at."""
    x, y, z = -.40, Y1 + .02, 1.035
    if variant == "day1":  # a twig of spruce in a bottle
        R.bottle((x, y, z), .030, .13, "#1f3a34", False)
        K.seed(9)
        for a, h_, d in ((20, .30, 0), (-24, .26, 1), (4, .34, 2)):
            tip = (x + math.sin(math.radians(a)) * h_ * .6, y - .01 * d, z + .11 + h_ * .62)
            tube([(x, y, z + .08), ((x + tip[0]) / 2, y, z + .16 + h_ * .3), tip], .0035, plain("twig_", "#2d2119", .9), 6, taper=.4)
            for k in range(34):
                q = .22 + .78 * k / 34
                px, pz = x + (tip[0] - x) * q, z + .10 + (tip[2] - z - .10) * q
                for s_ in (-1, 1): tube([(px, y, pz), (px + s_ * .030 * (1.15 - q * .6), y + K.R.uniform(-.012, .012), pz + .020)], .0014, plain("needle_", "#22331f", .7, vary=.4), 4)
    elif variant == "day2":  # a horse out of firewood, for somebody's child
        w = plain("whittled", "#94714a", .7, vary=.35, scale=26, bump=.7, dist=.004)
        with K.made() as it:
            lump((0, 0, .085), (.062, .024, .028), w, .05, sub=4)
            tube([(.045, 0, .095), (.070, 0, .130), (.082, 0, .150)], .017, w, 10, taper=.75)
            lump((.100, 0, .152), (.030, .012, .014), w, .05, sub=3, rot=(0, 24, 0))
            for s_ in (-1, 1):
                for u in (-.042, .042): tube([(u, s_ * .013, .080), (u + .004, s_ * .015, .0)], .0085, w, 8, taper=.75)
                tube([(.078, s_ * .006, .160), (.074, s_ * .008, .178)], .0035, w, 5)
            tube([(-.058, 0, .095), (-.078, 0, .070), (-.080, 0, .040)], .005, w, 6)
        K.turn(it, (x, y - .01, z), (0, 0, 12))
    elif variant == "day3":  # three apples, wrinkled, the last ones
        for u, r_, c in ((-.075, .036, "#7a2f1c"), (.005, .038, "#8a5a22"), (.080, .033, "#6f2a1e")):
            lump((x + u, y, z + r_ * .9), (r_, r_, r_ * .92), plain("apple" + c, c, .45, vary=.35, scale=16, bump=.25), .06, sub=4)
            tube([(x + u, y, z + r_ * 1.7), (x + u + .006, y, z + r_ * 1.7 + .016)], .0016, plain("twig_", "#2d2119", .9), 5)


def ribbon(at, edge):
    """Red, in the book where one stopped, and out over the edge of the desk."""
    x, y, z = at
    s = np.linspace(0, 1, 60)
    Y = np.where(s < .45, y - (y - edge) * s / .45, edge - .012 - .004 * np.sin((s - .45) * 14))
    Z = np.where(s < .45, z - .026 * (s / .45) ** 2 + .006, z - .020 - (s - .45) * .30)
    X = x + .018 * np.sin(s * 6)
    P = np.stack([np.stack([X + o, Y, Z + .001 * abs(o) * 60], -1) for o in (-.011, -.004, .004, .011)])
    K.sheet(P, K.cloth("ribbon", "#9a1c14", "#5c100c", through=0), group="ribbon", thick=.0015)


def sandglass(at):
    x, y, z = at
    m = R.OAK()
    for zz in (0, .150): lathe([(0, 0), (.040, 0), (.043, .004), (.043, .010), (.038, .014), (0, .014)], m, (x, y, z + zz), n=36)
    for a in (.4, 2.5, 4.6): tube([(x + .034 * math.cos(a), y + .034 * math.sin(a), z + .012), (x + .034 * math.cos(a), y + .034 * math.sin(a), z + .152)], .0032, m, 8)
    bulb = [(.0245 * math.sin(math.pi * (.10 + .86 * q)) ** .7 + .0022, .014 + .068 * q) for q in np.linspace(0, 1, 14)]
    G = plain("sandglass", "#8b9a9a", .08, vary=.05, bump=0)
    G.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = .92
    lathe(bulb, G, (x, y, z), n=34)
    lathe([(r, .164 - h) for r, h in reversed(bulb)], G, (x, y, z), n=34)
    S = plain("sand", "#b08a4c", .95, vary=.2, scale=120, bump=.3)
    lathe([(0, .016), (.017, .016), (.020, .026), (.012, .038), (0, .046)], S, (x, y, z), n=26)
    lathe([(0, .096), (.004, .098), (.013, .110), (.019, .122), (0, .120)], S, (x, y, z), n=26)


def slate(at):
    """What was lost today, written up once more: strokes, no words."""
    x, y, z = at
    n, m = 190, 240
    U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m))
    k = np.zeros_like(U)
    r = np.random.default_rng(4)
    for i in range(7):
        v, e = .74 - i * .24, r.uniform(.1, .72)
        on = (np.abs(V - v - .015 * np.sin(U * 30 + i)) < .045 * (.5 + .5 * np.abs(np.sin(U * 41 + i * 2)))) * (U > -.80) * (U < e) * (K.fbm(U * 14 + i, V * 3, 2, 6) > -.18)
        k = np.maximum(k, on * .8)
        if i in (1, 2, 4): k = np.maximum(k, .8 * (np.abs(V - v) < .010) * (U > -.86) * (U < e + .05))
    base = np.array(K.hexc("#1d2224")) * (1 + .3 * K.fbm(U * 2, V * 2, 5, 7)[..., None]) + .035 * K.smooth(.0, .6, K.fbm(U * 1.2, V * 1.6, 3, 8))[..., None]
    col = base * (1 - k[..., None]) + np.array(K.hexc("#c9c6ba")) * k[..., None]
    w, h = .36, .46
    K.mesh("sheet", np.stack([x + U * w / 2, y + 0 * U, z + V * h / 2], -1).reshape(-1, 3), K.grid_faces(n, m), K.painted("slateboard", .85, grain=60, bump=.12), np.clip(col, 0, 1).reshape(-1, 3))
    for a, b in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1))): beam((x + a[0] * w / 2, y, z + a[1] * h / 2), (x + b[0] * w / 2, y, z + b[1] * h / 2), .032, .030, R.OAK())
    K.rope((x - .12, y, z + h / 2 + .01), (x, y - .01, z + h / 2 + .10), .003, 0); K.rope((x + .12, y, z + h / 2 + .01), (x, y - .01, z + h / 2 + .10), .003, 0)


def almanac(at):
    x, y, z = at
    p = R.paper((0, 0, 0), .19, .27, 0, 12, .006, lambda U, V: .75 * (np.maximum(np.abs(np.sin(U * 11)), 0) < .10) * (V < .55) * (np.abs(U) < .85) + .75 * (np.abs(np.sin(V * 10)) < .08) * (V < .55) * (np.abs(U) < .85) + .6 * (np.hypot(U * .7, V - .78) < .13), "#bfae86", 120)
    K.turn(p, (x, y - .01, z), (90, 0, 2))
    plank((x - .10, y - .014, z + .135), (x + .10, y - .014, z + .138), .022, .012, up=(0, 1, 0), mat=R.OAK())
    K.rope((x - .07, y - .01, z + .14), (x, y - .01, z + .21), .002, 0); K.rope((x + .07, y - .01, z + .14), (x, y - .01, z + .21), .002, 0)


def drawers(at):
    """Two drawers, one language in each."""
    x, y, z = at
    m = wood_("cabinet")
    w, d, h = .46, .32, .34
    K.mesh("cabinet", R._box(x, y, z + h / 2, w, d, h), R.BOXF, m, soft=False)
    plank((x - w / 2 - .015, y, z + h + .010), (x + w / 2 + .015, y, z + h + .010), d + .03, .022, mat=m)
    for k in (0, 1):
        zz = z + .095 + k * .155
        K.mesh("drawer", R._box(x, y - d / 2 - .006, zz, w - .05, .016, .130), R.BOXF, R.BOARD(), soft=False)
        lathe([(0, 0), (.014, 0), (.011, .014), (.016, .024), (0, .030)], plain("brass", "#8a6a34", .32, 1.0, vary=.3, scale=14, bump=.15), (x, y - d / 2 - .014, zz - .012), n=18, tilt=(90, 0, 0))
        K.mesh("label", R._box(x, y - d / 2 - .0150, zz + .034, .085, .002, .030), R.BOXF, plain("label", "#c2b48e", .9, vary=.1), soft=False)


def satchel(at):
    x, y, z = at
    L = plain("satchel", "#5a3019", .55, vary=.45, scale=9, bump=.35, dist=.004)
    tube([(x, y + .03, z + .10), (x, y - .06, z + .09)], .010, iron(), 8)
    for s in (-1, 1): tube([(x, y - .03, z + .10), (x + s * .07, y - .03, z - .02), (x + s * .135, y - .035, z - .22)], .010, L, 8)
    lump((x, y - .05, z - .36), (.165, .055, .150), L, .035, sub=5, flat=.4)
    n, m = 30, 24
    T, S = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m))
    K.sheet(np.stack([x + T * (.168 - .02 * S ** 3), y - .055 - .058 * np.sin(np.clip(S * 2.2, 0, 1.5)) - .004 * np.cos(T * 3), z - .235 - .170 * S ** 1.2 - .012 * T ** 2 * S], -1), L, group="flap", thick=.005)
    for s in (-1, 1): plank((x + s * .075, y - .124, z - .34), (x + s * .075, y - .122, z - .45), .020, .005, up=(1, 0, 0), mat=plain("strap", "#2a1c12", .6)); lathe([(.012, 0), (.012, .004), (.008, .004), (.008, 0)], plain("brass", "#8a6a34", .32, 1.0, vary=.3, scale=14, bump=.15), (x + s * .075, y - .128, z - .42), n=16, tilt=(90, 0, 0))


def wood_(name):
    return K.wood(name, "#1f130c", "#4a2d1a", "#7c5532", along=0, rough=.55)


def bed():
    R.cot((-1.42, 2.42, 0), 1.98, .80, .44, -90)
    # by its head: a crate on end with a candle, a cup, and a book full of somebody's own hand
    x, y = -.62, 3.62
    kx = K.crate((x, y, 0), (.46, .40, .50), .12)
    assert kx is None or kx
    t = .505
    R.candle((x + .12, y + .08, t), .055, .018, "wall", True, .034)
    cup((x - .12, y + .09, t), rot=.9)
    R.book((x + .0, y - .09, t), .034, .125, .175, "#5a3a24", rot=64, flat=True)
    R.stool((-.42, 2.55, 0), .45, 30)
    # a basin on the floor, a cloth over its rim
    lathe([(0, .008), (.11, .008), (.16, .09), (.172, .092), (.166, .098), (.155, .092), (.105, .018), (0, .018)], iron("tin", "#5b5a56", "#6b5138", .45), (-.62, 1.72, 0), n=44)
    lathe([(0, .058), (.138, .058)], plain("water", "#1a2226", .05, vary=.1, bump=0), (-.62, 1.72, 0), n=44)


def room():
    R.shell(X0, X1, Y0, Y1, H + .1, 401, right=((Y1 - 2.72, Y1 - 1.80, 0, 1.92),), back=((-.62 - X0, -.18 - X0, 1.02, 1.98),), step=.013, tones=LIME, floor="boards", course=(.11, .20), wide=(.17, .42), rough=.009, joint=.008, relief=.42)
    R.behind(X0, X1, Y0 - .3, H)
    R.window("b", -.40, 1.02, 1.98, .44, .62, 0, 104, x=Y1, splay=.05)
    R.joists(X0, X1, Y0, Y1, H, 7, .14)
    R.door("r", 2.09, .92, 1.90, X1, 0, (), 4)
    # what hangs from the beams
    for x, y, c, s in ((-.92, 3.45, "#4b5236", 1), (-.66, 3.47, "#5c5a34", 2), (.46, 3.44, "#4a4a30", 3), (1.98, 2.66, "#59502f", 4), (2.18, 2.68, "#4b5236", 5)):
        R.herbs((x, y, H - .30), 13, .27, s, c)
    # a coat on a peg between the window and the shelf; it isn't the medic's size
    R.cloak((-1.45, Y1 - .02, 1.78), .54, 1.18, "#2f2a29", "b", 7)
    # by the door: a small brazier, and wood for one more hour
    R.brazier((2.02, 1.72, 0), .17, .46)
    for i in range(3): K.split_log((2.18 + .11 * i, 1.12, .05), (2.20 + .10 * i, 1.44, .05), .052)
    plank((X0 + .13, 1.35, 1.45), (X0 + .13, 3.35, 1.45), .20, .026, mat=R.BOARD())
    for i in range(9):
        yy = 1.55 + i * .20
        (R.bottle if i % 3 else R.crock)((X0 + .12, yy, 1.463), .028 + .006 * (i % 2), .12 + .025 * (i % 3))
    R.straw(-1.9, -.9, 1.3, 3.4, 60, .004, 9)


def build(deep=False, variant=""):
    K.seed(43)
    room()
    desk()
    bed()
    if variant.startswith("kit_"): bought(variant[4:])
    if variant.startswith("day"): today(variant)
    from yard import beyond
    beyond()
    for o in K.GROUPS.get("far", []):  # let down, so that the window has some sky
        o.scale.z = .40


assert lantern
