"""The passage behind the hall: a storeroom one man keeps an eye on, and at the end of it a door of old toll-house oak."""
import math

import kit as K
import rooms as R
from kit import barrel, beam, crate, cup, iron, lantern, log, plain, plank, tube, wood

CAM = {"at": (.12, -.30, 1.42), "yaw": 0.0, "fov": 76.0, "horizon": .51}
SIZE = (2240, 1052)
FACING = 160.0
INDOORS = True
ORDER = ["sky", "glowE", "moon", "tent", "post", "wall"]
SUNS = {"glowE": (124, 16), "moon": (150, 30)}
LIME = ("#574e40", "#7b6d58", "#94866d")
X0, X1, Y0, Y1, H = -1.42, 1.30, -1.2, 6.35, 2.38


def cards():
    """Two barrels: one to sit on, one to deal on. The backs are towards the reader."""
    barrel((-.72, 3.62, 0), .62, .25)
    barrel((-.48, 2.92, 0), .72, .27)
    t = .735
    x, y = -.48, 2.92
    lantern((x - .13, y + .10, t), 1.12, "tent")
    back, ink = plain("cardback", "#9a8a66", .8, vary=.15, scale=40), plain("lark", "#2c3a4a", .8, vary=.1)
    for i, (u, v, a) in enumerate(((.02, -.12, 14), (.10, -.10, -8), (.15, -.01, 40), (-.06, -.16, 60), (-.13, -.10, 110), (.05, .02, 5), (.052, .022, 7), (.054, .02, 4))):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        z = t + .002 + .0012 * i
        q = lambda p, w: (x + u + c * p - s * w, y + v + s * p + c * w, z)  # noqa: E731,B023
        K.mesh("card", [q(-.029, -.044), q(.029, -.044), q(.029, .044), q(-.029, .044)], [(0, 1, 2, 3)], back, soft=False)
        z += .0006
        K.mesh("lark", [q(-.016, -.004), q(.0, .012), q(.018, .020), (q(.006, .002)), q(.016, -.016), q(-.004, -.006), q(-.022, -.018)], [(0, 1, 3, 5), (1, 2, 3, 3), (3, 4, 5, 5), (0, 5, 6, 6)], ink, soft=False)
    cup((x + .17, y + .13, t), rot=.4)


def his_door():
    """A slab: four planks as thick as a hand, straps across it from the time when it had to hold."""
    w, h, c = 1.06, 2.02, .02
    m = wood("oldoak", "#120c08", "#2c1e14", "#57402b", along=2, wear=.8, bump=.9)
    I = iron("strap", "#33302c", "#4a2c1a", .55)
    for s in (-1, 1): beam((c + s * (w / 2 + .10), Y1 - .02, 0), (c + s * (w / 2 + .10), Y1 - .02, h + .12), .20, .24, m)
    beam((c - w / 2 - .24, Y1 - .02, h + .16), (c + w / 2 + .24, Y1 - .02, h + .16), .22, .26, m)
    ajar = math.radians(5)
    q = lambda v, d=0.0: (c - w / 2 + v * math.cos(ajar) + d * math.sin(ajar), Y1 + .03 + v * math.sin(ajar) - d * math.cos(ajar))  # noqa: E731
    for k in range(4): plank((*q((k + .5) * w / 4), .035), (*q((k + .5) * w / 4), h), w / 4 - .004, .085, up=(-math.sin(ajar), math.cos(ajar), 0), mat=m)
    for z in (.36, 1.02, 1.68):
        plank((*q(.02, .05), z), (*q(w - .08, .05), z), .085, .014, up=(-math.sin(ajar), math.cos(ajar), 0), mat=I)
        for v in (.10, .36, .64, .90): K.lathe([(0, 0), (.022, 0), (.015, .013), (0, .017)], I, (*q(v, .055), z), n=10, tilt=(90, 0, 0))
    r = q(w - .16, .06)
    K.lathe([(0, 0), (.036, 0), (.036, .012), (0, .018)], I, (*r, 1.14), n=18, tilt=(90, 0, 0))
    tube([(r[0] + .046 * math.cos(t * .5236), r[1] - .016, 1.095 + .046 * math.sin(t * .5236)) for t in range(13)], .007, I, 8)
    # a light in there; what comes out lies on the floor
    K.FLAMES.append({"group": "wall", "at": (c + .30, Y1 + 1.15, 1.05), "size": .04, "kind": "candle"})
    K.mesh("rear", [(c - 1.6, Y1 + .56, -.05), (c - 1.6, Y1 + 2.6, -.05), (c - 1.6, Y1 + 2.6, 2.8), (c - 1.6, Y1 + .56, 2.8)], [(0, 1, 2, 3)], plain("rearwall", "#4a4138", .95, vary=.2))
    K.mesh("rear", [(c + 1.6, Y1 + .56, -.05), (c + 1.6, Y1 + 2.6, -.05), (c + 1.6, Y1 + 2.6, 2.8), (c + 1.6, Y1 + .56, 2.8)], [(0, 1, 2, 3)], plain("rearwall", "#4a4138", .95, vary=.2))
    K.mesh("rear", [(c - 1.7, Y1 + 2.6, -.05), (c + 1.7, Y1 + 2.6, -.05), (c + 1.7, Y1 + 2.6, 2.8), (c - 1.7, Y1 + 2.6, 2.8)], [(0, 1, 2, 3)], plain("rearwall", "#4a4138", .95, vary=.2))
    for z in (-.02, 2.75): K.mesh("rear", [(c - 1.7, Y1 + .02, z), (c + 1.7, Y1 + .02, z), (c + 1.7, Y1 + 2.7, z), (c - 1.7, Y1 + 2.7, z)], [(0, 1, 2, 3)], plain("rearwall", "#4a4138", .95, vary=.2))


def walls():
    w, c = 1.06, .02
    R.shell(X0, X1, Y0, Y1, H + .1, 481, left=((4.20 - Y0, 5.12 - Y0, 0, 1.92),), right=((Y1 - 4.86, Y1 - 4.38, 1.12, 1.94),), back=((c - w / 2 - .02 - X0, c + w / 2 + .02 - X0, 0, 2.06),),
            step=.0105, floor="flags", course=(.11, .19), wide=(.16, .40), rough=.008, joint=.007, relief=.34, tones=LIME)
    R.behind(X0, X1, Y0 - .3, H)
    R.window("r", 4.62, 1.12, 1.94, .48, .60, 1, None, x=X1, splay=.05)
    R.joists(X0, X1, Y0, Y1, H, 10, .15)
    R.door("l", 4.66, .92, 1.90, X0, 0, (1.05,), 4)
    # old posts in the walls, and a rail where many hands have gone along
    for y in (.95, 2.55, 3.55, 5.72): beam((X0 + .05, y, 0), (X0 + .05, y, H), .15, .17, R.OAK())
    for y in (.95, 2.45, 3.95, 5.30): beam((X1 - .05, y, 0), (X1 - .05, y, H), .15, .17, R.OAK())
    for a, b in ((-1.0, .87), (1.03, 2.37), (2.53, 3.87)): plank((X1 - .025, a, .92), (X1 - .025, b, .92), .13, .03, up=(0, .01, 1), mat=R.OAK())
    for a, b in ((-1.0, .87), (1.03, 2.47), (2.63, 3.47)): plank((X0 + .025, a, .92), (X0 + .025, b, .92), .13, .03, up=(0, .01, 1), mat=R.OAK())


def build(deep=False, variant=""):
    K.seed(77)
    walls()
    his_door()
    cards()
    # a lamp turned low, on its bracket
    x, y = X1 - .30, 5.62
    beam((X1 + .02, y, 1.92), (X1 - .36, y, 1.94), .035, .035, iron())
    tube([(X1 - .02, y, 1.72), (X1 - .20, y, 1.90)], .010, iron(), 6)
    lantern((x, y, 1.50), 1.15, "post", hook=.30)
    crate((.98, 3.25, 0), (.46, .56, .40), .05)
    crate((.96, 3.22, .40), (.40, .44, .30), -.1)
    for i in range(5): log((.86 + .09 * i + K.R.uniform(-.01, .01), 1.62, .06 + .10 * (i % 2)), (.88 + .09 * i, 2.06, .06 + .10 * (i % 2)), .048)
    # a blanket on the boards before the door, folded back
    wool = K.cloth("wool", "#5d3a2c", "#2c211a", through=0, seams=0)
    import numpy as np
    U, V = np.meshgrid(np.linspace(0, 1, 60), np.linspace(0, 1, 90))
    X = -.98 + .86 * U + .03 * np.sin(V * 7)
    Y = 4.92 + 1.10 * V * (1 - .18 * (U > .6) * 0)
    Z = .030 + .030 * np.abs(K.fbm(U * 3, V * 4, 3, 9)) + .05 * np.exp(-((V - .12) / .07) ** 2) + .02 * np.sin(U * 9 + V * 3) ** 2
    K.sheet(np.stack([X, Y, Z], -1), wool, group="blanket", thick=.012)
    from yard import boots
    boots((.78, 5.95, .012), 172)
    R.straw(X0 + .2, X1 - .2, 1.0, Y1 - .4, 120, .012, 11)
