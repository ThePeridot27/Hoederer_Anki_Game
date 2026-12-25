"""The ledger room: a storeroom with a desk in it. The shelves have been full, and somebody has chalked up what is left."""
import math

import numpy as np

import kit as K
import rooms as R
from kit import barrel, beam, crate, cup, iron, lantern, lathe, plain, plank, rope, sack, tube

CAM = {"at": (.05, -.55, 1.46), "yaw": -2.0, "fov": 78.0, "horizon": .515}
SIZE = (2240, 1052)
FACING = 230.0
INDOORS = True
ORDER = ["sky", "glowW", "sunW", "moon", "tent", "post", "wall"]
SUNS = {"glowW": (238, 24), "sunW": (228, 24), "moon": (222, 34)}
X0, X1, Y0, Y1, H = -2.55, 2.45, -1.3, 4.30, 2.40


def scales(at):
    """She weighs out what there is: a beam, two pans, the weights in a row."""
    B, I = plain("brass", "#8a6a34", .35, 1.0, vary=.3, scale=14, bump=.15), iron()
    x, y, z = at
    lathe([(0, 0), (.075, 0), (.078, .010), (.030, .022), (.012, .040), (.009, .34), (.014, .35), (0, .37)], B, at, n=32)
    tube([(x - .21, y, z + .325), (x, y, z + .345), (x + .21, y, z + .30)], .006, B, 8)
    for s, d in ((-1, .325), (1, .30)):
        px, pz = x + s * .21, z + d
        for a in (0, 2.1, 4.2): rope((px, y, pz), (px + .062 * math.cos(a), y + .062 * math.sin(a), pz - .19), .0016, 0)
        lathe([(0, 0), (.045, .004), (.070, .020), (.074, .022), (.070, .026), (.044, .010), (0, .006)], B, (px, y, pz - .215), n=36)
    for i, (r, h) in enumerate(((.022, .046), (.018, .038), (.014, .030), (.011, .023))): lathe([(0, 0), (r, 0), (r, h * .75), (r * .4, h * .82), (r * .55, h), (0, h * 1.05)], I, (x - .10 + .055 * i, y - .15, z), n=22)


def abacus(at, rot):
    m, bead = R.OAK(), (plain("bead", "#5a2a1c", .5, vary=.2), plain("bead2", "#b89a68", .5, vary=.2))
    with K.made() as it:
        for y in (-.075, .075): beam((-.17, y, .014), (.17, y, .014), .016, .026, m, rough=.001)
        for x in (-.17, .17): beam((x, -.075, .014), (x, .075, .014), .016, .026, m, rough=.001)
        for j in range(6):
            y = -.055 + j * .022
            tube([(-.165, y, .016), (.165, y, .016)], .0016, iron(), 5)
            k = (3, 7, 5, 9, 2, 6)[j]
            for i in range(10): lathe([(.003, -.0045), (.009, -.0015), (.009, .0015), (.003, .0045)], bead[(i // 5) % 2], ((-.150 + .0125 * i) if i < k else (.150 - .0125 * (9 - i)), y, .016), n=12, tilt=(0, 90, 0))
    K.turn(it, at, (0, 0, rot))


def desk():
    x, y = .28, 2.55
    R.table((x, y, 0), 1.86, .78, .77, 0, 4, trestle=False)
    t = .776
    ledger = R.tome((x - .16, y - .10, t), 3, 1.42, True, 44, "#43201b")
    assert ledger is not None
    R.quill((x + .20, y - .04, t + .036), 205, 30)
    lathe([(0, 0), (.028, 0), (.032, .012), (.026, .036), (.014, .042), (.015, .050), (.010, .050), (0, .038)], plain("inkpot", "#20242a", .25, vary=.2), (x + .30, y + .10, t), n=24)
    lantern((x + .62, y + .14, t), 1.18, "tent")
    R.candle((x - .74, y + .16, t), .040, .018, "wall", True, .032)
    scales((x - .50, y + .16, t))
    abacus((x + .40, y - .20, t), -14)
    for i, (c, r) in enumerate((("#3d2519", 6), ("#2a302c", -4), ("#564430", 10))): R.book((x + .84, y + .02, t + .042 * i), .042, .17, .235, c, rot=90 + r, flat=True)
    cup((x - .82, y - .14, t), rot=2.0)
    B = iron("keyiron", "#4a4640", "#5a3a22", .45)  # the company's keys, off her neck for once
    kx, ky = x + .08, y - .29
    tube([(kx + .030 * math.cos(a), ky + .030 * math.sin(a), t + .005) for a in np.linspace(0, 6.283, 22)], .0022, B, 6)
    for i, a in enumerate((-.5, -.95, -1.35, -1.8)):
        c, s, L = math.cos(a), math.sin(a), .075 + .012 * (i % 3)
        p = lambda d, o=0.0: (kx + c * (.030 + d) - s * o, ky + s * (.030 + d) + c * o, t + .005 + .002 * i)  # noqa: E731,B023
        tube([p(.004 + .011 * (1 - math.cos(q)), .011 * math.sin(q)) for q in np.linspace(0, 6.283, 12)], .0022, B, 5)
        tube([p(.024), p(L)], .0028, B, 6)
        for d in (L - .004, L - .016): tube([p(d), p(d, .013)], .0024, B, 5)
    R.stool((x - .62, y - .92, 0), .45, 12)  # where one sits to add up


def shelves():
    zs = (.12, .62, 1.10, 1.58)
    to = R.shelf((-.95, Y1 - .01, 0), 2.60, zs, .36, "b", True, 1.95)
    # what a company eats in winter, and the room where it was
    for u, z, s in ((-1.05, .12, 1.0), (-.72, .12, .95)): sack(to(u, .18, z), (.18 * s, .15 * s, .20), u * 5)
    for u in (-.20,): sack(to(u, .18, .12), (.17, .14, .11), 1.4, lean=(9, 0))
    for i, u in enumerate((-1.14, -.98, -.55)): R.crock(to(u, .17, .62), .068, .17 + .02 * (i % 2), ("#6b5a48", "#7c6d57", "#51463a")[i], i < 2)
    crate(to(.62, .18, .62), (.36, .30, .22), .06, False)
    for i, u in enumerate((-1.10, .05, .22)): R.bottle(to(u, .15, 1.10), .034, .19, ("#1f3a34", "#4a2c12", "#1f3a34")[i])
    R.crock(to(.95, .16, 1.10), .060, .13, "#6b5a48", False)
    R.books(to, -1.22, -.62, 1.58, 61, (.20, .28), .02)
    R.books(to, .60, 1.05, 1.58, 63, (.19, .27), .05)
    for i in range(3): R.paper(to(-.25 + .02 * i, .19, 1.585 + .006 * i), .22, .30, 80 + 9 * i, 71 + i, .010)
    # the right-hand wall: hooks for hams, and one ham's string
    for y in (1.6, 2.1, 2.6, 3.1): tube([(X1 - .02, y, 1.98), (X1 - .13, y, 1.95), (X1 - .16, y, 1.99)], .007, iron(), 6)
    plank((X1 - .015, 1.35, 1.98), (X1 - .015, 3.35, 1.98), .11, .028, up=(0, .01, 1), mat=R.OAK())
    rope((X1 - .15, 2.1, 1.97), (X1 - .15, 2.12, 1.58), .004, 0)


def tally():
    """Chalk on a board by the shelves: sacks, struck off in fives. The last row isn't finished."""
    n, m = 300, 380
    U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m))
    k = np.zeros_like(U)
    r = np.random.default_rng(8)

    def stroke(x0, y0, x1, y1, w=.013):
        t = np.clip(((U - x0) * (x1 - x0) + (V - y0) * (y1 - y0) * 1.6) / ((x1 - x0) ** 2 + 1.6 * (y1 - y0) ** 2), 0, 1)
        d = np.hypot(U - x0 - t * (x1 - x0), (V - y0 - t * (y1 - y0)) * 1.27)
        return K.smooth(w * 1.5, w * .4, d + .006 * K.fbm(U * 30, V * 30, 2, 5))
    for row in range(7):
        y, groups = .78 - row * .25, 4 if row < 5 else 3 if row == 5 else 1
        for q in range(groups):
            x = -.80 + q * .42
            for i in range(4 if row < 6 else 3):
                a = x + i * .062 + r.uniform(-.008, .008)
                k = np.maximum(k, stroke(a, y - .075 + r.uniform(-.01, .01), a + r.uniform(-.012, .012), y + .075))
            if row < 6: k = np.maximum(k, stroke(x - .035, y - .05, x + .23, y + .055))
        if row < 4: k = np.maximum(k, .8 * stroke(-.90, y + .02, .92, y - .015, .010))
    board = np.array(K.hexc("#241d18")) * (1 + .35 * K.fbm(U * 2, V * 7, 5, 6)[..., None])
    col = board * (1 - .8 * k[..., None]) + np.array(K.hexc("#cfc8b8")) * .8 * k[..., None]
    x, y, z, w, h = 1.34, Y1 - .055, 1.52, .62, .80
    K.mesh("sheet", np.stack([x + U * w / 2, y + 0 * U, z + V * h / 2], -1).reshape(-1, 3), K.grid_faces(n, m), K.painted("slateboard", .9, grain=60, bump=.15), np.clip(col, 0, 1).reshape(-1, 3))
    for a, b in (((x - w / 2, z - h / 2), (x + w / 2, z - h / 2)), ((x - w / 2, z + h / 2), (x + w / 2, z + h / 2)), ((x - w / 2, z - h / 2), (x - w / 2, z + h / 2)), ((x + w / 2, z - h / 2), (x + w / 2, z + h / 2))): beam((a[0], y, a[1]), (b[0], y, b[1]), .035, .04, R.OAK())


def room():
    R.shell(X0, X1, Y0, Y1, H + .1, 451, left=((2.55 - Y0, 3.25 - Y0, 1.45, 2.05),), step=.014, floor="flags", course=(.15, .26), wide=(.22, .52), rough=.012, relief=.6)
    R.behind(X0, X1, Y0 - .3, H)
    R.window("l", 2.90, 1.45, 2.05, .70, .58, 2, None, x=X0, splay=.07)
    R.joists(X0, X1, Y0, Y1, H, 7, .15)
    barrel((1.95, 3.72, 0), .86, .30)
    barrel((-2.12, 1.62, 0), .84, .29)
    crate((1.86, 2.85, 0), (.52, .60, .40), -.08, False)
    crate((-2.10, 3.02, 0), (.60, .46, .42), .1)
    crate((-2.12, 3.05, .42), (.50, .42, .34), -.12)
    sack((1.98, 1.62, 0), (.26, .21, .13), .9, lean=(6, 0))
    lantern((X0 + .34, 1.62, 1.86), 1.15, "post", hook=.20)
    beam((X0 + .02, 1.62, 2.12), (X0 + .46, 1.62, 2.14), .045, .045, iron())
    for i in range(3): R.herbs((1.05 + .30 * i, 3.0 + .12 * (i % 2), H - .30), 9, .20, 40 + i, ("#4b5236", "#5c5a34", "#59502f")[i])
    R.straw(X0 + .3, X1 - .3, .9, Y1 - .5, 240, .012, 7)


def build(deep=False, variant=""):
    K.seed(71)
    room()
    shelves()
    tally()
    desk()
