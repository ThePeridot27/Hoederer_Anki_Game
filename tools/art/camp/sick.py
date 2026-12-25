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


def oil(x, y, z, group="tent", s=1.0):
    B = plain("brass", "#8a6a34", .32, 1.0, vary=.3, scale=14, bump=.15)
    lathe([(0, 0), (.058 * s, 0), (.060 * s, .008 * s), (.030 * s, .020 * s), (.026 * s, .036 * s), (.052 * s, .056 * s), (.058 * s, .084 * s), (.046 * s, .108 * s), (.024 * s, .118 * s), (.026 * s, .132 * s), (0, .134 * s)], B, (x, y, z), n=40)
    tube([(x + .024 * s, y, z + .122 * s), (x + .044 * s, y - .006, z + .122 * s)], .003, B, 6)
    K.FLAMES.append({"group": group, "at": (x, y, z + .165 * s), "size": .040 * s, "kind": "candle"})


def skull(at):
    """Horned: a ram's, small, gone yellow. She teaches from it."""
    B = plain("bone", "#a3957a", .8, vary=.35, scale=22, bump=.35)
    x, y, z = at
    lump((x, y, z + .055), (.036, .050, .042), B, .06, sub=5, flat=.5)
    lump((x, y - .060, z + .036), (.020, .042, .024), B, .06, sub=4, flat=.5)
    for s in (-1, 1):
        lump((x + s * .021, y - .034, z + .060), (.009, .010, .010), plain("inside", "#0a0807", vary=.1, bump=0), .03, sub=3)
        tube([(x + s * (.024 + .030 * math.sin(t * .9)), y + .018 + .028 * math.sin(t), z + .088 + .026 * math.cos(t) - .010) for t in np.linspace(-.4, 4.1, 12)], .0105, plain("horn", "#5a4a38", .7, vary=.5, scale=60, bump=.6), 10, taper=.25)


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
    from yard import beyond
    beyond()
    for o in K.GROUPS.get("far", []):  # let down, so that the window has some sky
        o.scale.z = .40


assert lantern
