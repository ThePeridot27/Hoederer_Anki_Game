"""The edge of the halt: the way on between black pines, the land falling off beside it, a stream under the ice."""
import math

import numpy as np

import halt
import kit as K
import yard
from kit import fbm, lantern, log, lump, mesh, plain, plank, plant, smooth, tube, wood

FIRE = (-7.2, 2.55)  # the halt's own fire, beside the reader, out of the picture
HOLE = (2.55, 5.95)
CAM = {"at": (0.0, 0.0, 1.62), "yaw": 0.0, "fov": 82.0, "horizon": .515}
SIZE = (2240, 1052)
FACING = 196.0
ORDER = ["sky", "glowE", "glowW", "sunE", "sunN", "sunW", "moon", "fire1", "fire2", "fire3", "post"]
CROPS = {"day": (.275, .600, .455, .880)}


def way(y):
    """Where the trail runs."""
    return .15 + 2.7 * np.sin(np.clip(y - 5, 0, 60) / 13.0) * smooth(4, 16, y) + .05 * np.clip(y - 26, 0, 99)


def brook(y):
    return 2.95 + .45 * np.sin(y * .55 + 1.0) + .30 * np.clip(y - 7, 0, 60) + 1.5 * smooth(8, 22, y)


def land(X, Y):
    """The mountain's shoulder: up on the right, off and down on the left."""
    edge = -3.1 - .06 * Y + .8 * np.sin(Y * .21)  # where it begins to fall
    drop = np.clip(edge - X, 0, None)
    Z = .30 * smooth(3.6, 6.5, X - .2 * np.clip(Y - 6, 0, 20)) + 11 * smooth(6, 48, X - .25 * Y) + 2.6 * smooth(20, 60, Y) * smooth(-6, 10, X)
    Z = Z - .62 * drop * smooth(0, 5, drop) - .0008 * drop ** 2
    Z = Z - 26 * smooth(46, 130, Y) * smooth(30, -8, X)
    return Z + (.26 * fbm(X * .17, Y * .17, 4, 95) + 1.2 * fbm(X * .04, Y * .04, 3, 96) * smooth(12, 40, np.hypot(X, Y)))


def ground(deep=False):
    g = K.Ground(-7.5, 9.5, 2.6, 16.0, step=.0125, sd=67, swell=.09)
    g.Z += land(g.X, g.Y).astype(np.float32)
    b = np.abs(g.X - brook(g.Y))
    g.Z -= (.20 * smooth(1.15, .35, b)).astype(np.float32)  # the stream lies under it
    if deep:  # nobody came for days: the trail is a hollow, the hole a dimple with a skin of ice
        ys = np.linspace(2.6, 16, 18)
        g.path([(float(way(y)), float(y)) for y in ys], .75, .05, 0)
        k = smooth(.95, .30, np.hypot(g.X - HOLE[0], (g.Y - HOLE[1]) / .84) + .10 * fbm(g.X * 1.6, g.Y * 1.6, 3, 69))
        g.Z += (.16 + .05 * fbm(g.X * .7, g.Y * .7, 3, 73) - .17 * k).astype(np.float32)
        return g
    ys = np.linspace(2.6, 16, 18)
    g.path([(float(way(y)), float(y)) for y in ys], .52, .10, .42)
    g.rut([(float(way(y)) + .04, float(y)) for y in ys], deep=.055)
    for off in (-.22, .05, .24): g.walk([(float(way(y)) + off, float(y)) for y in ys[::2]], deep=.07)
    hx, hy = HOLE
    g.path([(float(way(4.4)), 4.4), (1.1, 5.0), (hx - .75, hy - .35)], .34, .07, .3)
    g.milling(hx - .75, hy - .35, .55, 18, .04)
    g.walk([(-.9, 5.2), (-2.2, 6.1), (-3.0, 7.2)], deep=.13)  # somebody went to the edge, and stood
    k = smooth(1.02, .52, np.hypot(g.X - hx, (g.Y - hy) / .84) + .10 * fbm(g.X * 1.6, g.Y * 1.6, 3, 69))  # banks of snow, round and soft
    g.Z += (.05 * smooth(1.5, 1.0, np.hypot(g.X - hx, (g.Y - hy) / .84)) * (1 - k)).astype(np.float32)
    g.Z -= (.46 * k).astype(np.float32)
    return g


def stream(deep=False):
    """Under the snow the stream goes on. Somebody has opened it again this morning: grey ice, a chopped hole, black water."""
    hx, hy = HOLE
    zz = float(land(np.array(hx), np.array(hy))) - .262
    F = K.THE_GROUND.field
    up = lambda x, y, d=0.0: float(F(np.array([[x]]), np.array([[y]]))[0, 0]) + d  # noqa: E731
    n, m = 260, 90
    A, S = np.meshgrid(np.linspace(0, 2 * np.pi, n), np.linspace(0, 1, m))
    if deep:
        yard.bucket((hx - .95, hy - .06, up(hx - .95, hy - .06, -.15)), .95)
        staff(hx, hy)
        return
    k = 15  # blows of the axe, round the rim
    rg = np.random.default_rng(5)
    turn_ = np.concatenate([np.sort((np.arange(k) + rg.uniform(-.3, .3, k)) / k * 2 * np.pi)])
    far = rg.uniform(.25, .40, k)
    edge = np.interp(A[0], np.concatenate([turn_ - 2 * np.pi, turn_, turn_ + 2 * np.pi]), np.tile(far, 3))[None]
    r = edge + (1.12 - edge) * S ** 1.5
    X, Y = hx + r * np.cos(A), hy + r * np.sin(A) * .84
    Z = zz + .006 * fbm(X * 3, Y * 3, 3, 65) - .055 * (S < .012)
    grey = np.array(K.hexc("#4e6570")) * (.62 + .30 * fbm(X * 4, Y * 4, 5, 66))[..., None] * (1 + .7 * smooth(.012, .10, S) * smooth(.22, .10, S))[..., None]  # paler where it was struck
    crack = smooth(.035, .0, np.abs(fbm(X * 2.2, Y * 2.2, 3, 68)))[..., None] * .35
    lie = smooth(.02, .42, fbm(X * 2.6, Y * 2.6, 4, 67) + 1.5 * (S - .42))[..., None]
    col = (grey + crack) * (1 - lie) + K.SNOW * .96 * lie
    mesh("ice", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(n, m), K.painted("ice", .14, grain=40, bump=.05), np.clip(col, 0, 1).reshape(-1, 3))
    mesh("water", [(hx + .55 * math.cos(a), hy + .48 * math.sin(a), zz - .045) for a in np.linspace(0, 6.283, 60, endpoint=False)] + [(hx, hy, zz - .045)], [(i, (i + 1) % 60, 60) for i in range(60)], plain("blackwater", "#020304", .03, vary=0, bump=0))
    # what was chopped out: plates, thrown to one side
    plate = plain("plate", "#8ba1a9", .10, vary=.35, scale=14, bump=.12)
    for i in range(9):
        a, d = K.R.uniform(-.5, 1.5), K.R.uniform(.80, 1.16)
        q, s = K.R.randrange(5, 8), K.R.uniform(.06, .13)
        px, py = hx + d * math.cos(a), hy + d * math.sin(a) * .9
        ring = [(s * K.R.uniform(.7, 1.15) * math.cos(t), s * K.R.uniform(.7, 1.15) * math.sin(t)) for t in np.linspace(0, 6.283, q, endpoint=False)]
        v = [(u, w, 0) for u, w in ring] + [(u * .94, w * .94, .028) for u, w in ring]
        f = [(0, t + 1, t) for t in range(1, q - 1)] + [(q, q + t, q + t + 1) for t in range(1, q - 1)] + [(t, (t + 1) % q, q + t) for t in range(q)] + [((t + 1) % q, q + (t + 1) % q, q + t) for t in range(q)]
        o = mesh("plate", v, f, plate, soft=False)
        K.turn([o], (px, py, up(px, py, .004)), (K.R.uniform(-24, 24), K.R.uniform(-24, 24), K.R.uniform(0, 360)))
    ax, ay, bx, by = hx - 1.42, hy - .66, hx - .56, hy - .40
    plank((ax, ay, up(ax, ay, .035)), (bx, by, up(bx, by, .045)), .26, .035, mat=wood("board", "#22170e", "#493320", "#775839", along=2))
    yard.bucket((hx - .95, hy - .06, up(hx - .95, hy - .06, .005)), .95)
    log((hx + .80, hy + .16, up(hx + .80, hy + .16, -.12)), (hx + 1.02, hy + .60, zz + 1.45), .020, cut=False)
    staff(hx, hy)


def staff(hx, hy):
    """A lantern on a staff, so that whoever fetches water in the dark finds it again."""
    x, y = hx + .95, hy + .95
    z = float(land(np.array(x), np.array(y)))
    log((x, y, z - .2), (x - .05, y, z + 1.95), .026, cut=False)
    tube([(x - .05, y, z + 1.86), (x - .22, y - .02, z + 1.92), (x - .30, y - .03, z + 1.84)], .008, K.iron(), 6)
    lantern((x - .30, y - .03, z + 1.36), 1.35, "post", hook=.16)


def woods():
    ys = np.concatenate([np.linspace(2.2, 60, 460), np.linspace(60.4, 260, 200)])
    T, Y = np.meshgrid(np.linspace(-1.5, 1.5, 700), ys)
    X = T * (Y + 9)
    inside = smooth(-7.9, -7.3, X) * smooth(9.9, 9.3, X) * smooth(16.4, 15.7, Y) * smooth(2.3, 2.8, Y)
    lie = .10 * smooth(.62, .2, np.abs(X - way(Y))) * smooth(15.4, 16.2, Y)
    Z = land(X, Y) + .10 * fbm(X * .45, Y * .45, 3, 61) - .55 * inside - lie
    d = np.clip(.34 * smooth(.1, .5, fbm(X * .9, Y * .9, 4, 93)) * smooth(15, 24, Y) + .30 * lie / .10 * smooth(60, 16, Y), 0, 1)[..., None]
    mesh("floor", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(X.shape[1], X.shape[0]), K.snowy("snow"), (K.SNOW * (1 - d) + np.array(K.hexc("#3a3328")) * d).reshape(-1, 3))
    kinds = [(3, 13.0, .34), (4, 15.0, .28), (6, 11.0, .40), (8, 17.0, .30), (9, 8.0, .45)]
    at = lambda x, y: float(land(np.array(float(x)), np.array(float(y))))  # noqa: E731
    for k, x, y, s in ((3, 7.0, 9.6, 1.0), (1, 8.6, 12.0, 1.05), (0, 5.6, 14.4, 1.0), (4, 8.9, 8.2, .8), (2, 9.8, 16.2, 1.1), (3, 7.4, 19.0, 1.0), (0, -1.6, 25.0, .95),
                       (3, 11.6, 10.2, 1.0), (2, 1.6, 29.5, 1.05), (4, -6.4, 14.0, .55), (4, -9.5, 19.0, .8), (1, -14.5, 24.0, .9), (4, -3.9, 19.5, .5)):
        plant(kinds[k], (x, y, at(x, y) - .05), K.R.uniform(0, 6.28), s)
    rg = np.random.default_rng(29)
    n = 0
    while n < 420:
        y = float(14 + 190 * rg.random() ** 1.3)
        x = float(rg.uniform(-1.15, 1.15) * (y + 7))
        if abs(x - float(way(y))) < 2.4 + .05 * y: continue
        thin = smooth(-3, -16, x)  # few on the open side, and lower down
        size = rg.uniform(.75, 1.2)
        if x < -.10 * y and at(x, y) + 14 * size > 1.6 + .16 * math.hypot(x, y) * (1 if x < -.3 * y else .2): continue  # the valley stays open: only tops that lie below it
        if rg.random() < .55 * float(thin) or fbm(np.array([x * .03]), np.array([y * .03]), 3, 97)[0] < -.25: continue
        plant(kinds[int(rg.integers(5))], (x, y, at(x, y) - .1), rg.uniform(0, 6.28), size)
        n += 1
    # two old ones at the edge, close by: between them the valley
    for x, y, r_, lean in ((-3.55, 5.3, .22, -.010), (-2.35, 10.4, .16, .008), (6.55, 7.0, .22, .012)):
        z0 = at(x, y)
        log((x, y, z0 - .4), (x + lean * 9, y, z0 + 10.5), r_, bark="#33291f", cut=False, root=.4)
        if K.THE_GROUND.box[0] < x < K.THE_GROUND.box[1]: K.heaped(x, y, r_, K.THE_GROUND.field, sd=int(abs(x) * 10))
        for i in range(17):
            a, z = K.R.uniform(0, 6.283), z0 + 1.7 + i * .33 + K.R.uniform(-.1, .1)
            L = K.R.uniform(.18, .9)
            tube([(x + r_ * .8 * math.cos(a), y + r_ * .8 * math.sin(a), z), (x + (r_ + L * .5) * math.cos(a), y + (r_ + L * .5) * math.sin(a), z - .05), (x + (r_ + L) * math.cos(a + .1), y + (r_ + L) * math.sin(a + .1), z - .16 * L)], .014, wood("twig", "#1d1712", "#362c23", "#54463a", along=2), 5, taper=.3)
    for x, y, r_ in ((3.9, 3.7, .26), (4.6, 4.1, .34), (-4.4, 6.2, .40), (5.0, 10.8, .42)):  # stones, snowed over
        lump((x, y, at(x, y) + r_ * .15), (r_, r_ * .8, r_ * .55), plain("stone", "#5b564c", .9, vary=.5, scale=6, bump=.6), .18, sub=4)


def today(variant):
    """By the path, another day."""
    K.seed(37)
    x, y = -1.36, 6.35
    z = float(land(np.array(x), np.array(y)))
    snow = plain("heap", "#c3c9d2", .95, vary=.08, scale=5, bump=.25, dist=.012)
    if variant == "day1":  # somebody had an hour, and nobody to salute him
        # rolled by hand in cold snow: flat where it sat, dented where it was held, patched where it broke
        lump((x, y, z + .145), (.235, .215, .175), snow, .16, sub=6, freq=2.6, flat=.3)
        lump((x + .022, y + .01, z + .385), (.150, .146, .122), snow, .17, sub=5, freq=2.9, rot=(6, 9, 0))
        lump((x + .006, y - .006, z + .565), (.098, .096, .084), snow, .15, sub=5, freq=2.7, rot=(-4, -7, 0))
        for _ in range(26):  # handfuls pressed on at the joins, and what fell off
            t, lvl = K.R.uniform(0, 6.28), K.R.choice([(.27, .165), (.29, .15), (.49, .105), (.03, .25), (.02, .30)])
            r_ = K.R.uniform(.018, .042)
            lump((x + lvl[1] * math.cos(t) + .01, y + lvl[1] * math.sin(t), z + lvl[0] + K.R.uniform(-.02, .02)), (r_ * 1.3, r_ * 1.2, r_ * .8), snow, .2, sub=3)
        for u, v in ((-.034, .585), (.036, .578)): lump((x + u + .006, y - .096, z + v), (.012, .008, .010), plain("coal", "#0c0b0b", .5), .22, sub=2)
        with K.made() as it: K.bowl((0, 0, 0), .095)
        K.turn(it, (x + .012, y, z + .690), (187, 9, 0))
        tube([(x + .13, y - .02, z + .41), (x + .30, y - .06, z + .52), (x + .36, y - .07, z + .62)], .008, wood("twig", "#1d1712", "#362c23", "#54463a", along=2), 5)
        tube([(x - .10, y - .02, z + .41), (x - .22, y - .07, z + .37), (x - .31, y - .08, z + .31)], .008, wood("twig", "#1d1712", "#362c23", "#54463a", along=2), 5)
        tube([(x + .33, y - .10, z + .02), (x + .36, y - .07, z + .92)], .010, wood("haft", "#4a3018", "#85602f", "#b48c50", along=2), 6)  # with a spear
    elif variant == "day2":  # firewood, put down for a moment
        for i in range(11):
            a = K.R.uniform(-.12, .12)
            log((x - .42 + .02 * i % .1, y - .16 + .075 * (i % 5) + .03 * (i // 5), z + .05 + .075 * (i // 5)), (x + .40 + a, y - .10 + .075 * (i % 5) + a * .4 + .03 * (i // 5), z + .06 + .075 * (i // 5)), K.R.uniform(.022, .040), cut=True)
        rope_ = plain("hemp", "#8a7448", .95)
        for u in (-.2, .2): tube([(x + u, y - .22, z), (x + u, y - .18, z + .15), (x + u, y + .02, z + .22), (x + u, y + .24, z + .14), (x + u, y + .28, z)], .009, rope_, 6)
    elif variant == "day3":  # boughs cut for the beds, and the axe that cut them
        for k_, (u, w, a, h_) in enumerate(((-.40, .06, 82, .10), (-.36, -.10, 76, .13), (-.30, .16, 90, .18), (-.38, .02, 79, .24), (-.26, -.06, 86, .30), (-.34, .10, 74, .35))):
            for o in K.plant((71 + k_ % 3, 1.5, .30), (x + u * .8 - .08, y + w * .8, z + h_ * .8), size=.50):
                o.rotation_euler = (math.radians(K.R.uniform(-12, 12)), math.radians(a), math.radians(K.R.uniform(-14, 14)))
        log((x + .27, y - .46, z - .02), (x + .28, y - .45, z + .22), .100, cut=True)
        K.turn(yard.axe(), (x + .25, y - .47, z + .25), (0, 0, -24))


def build(deep=False, variant=""):
    K.seed(63)
    g = ground(deep)
    g.build(lod=[(0, 1), (5.4, 2), (9.0, 3)])
    K.THE_GROUND = g
    stream(deep)
    woods()
    x, y = FIRE
    K.LIGHTS["fire"] = [(x - .14, y - .06, 1.0), (x + .15, y + .10, 1.1), (x, y, 1.5)]
    near = [o for o in K.SCENE.objects if o.type == "MESH" and o.name.split(".")[0] in ("stone", "log", "bark", "plank", "beam", "lump")]
    if near: K.settle(near, -7.2, 9.0, 2.7, 13.0, .0125, .19 if deep else .085, .13 if deep else .07, ground=g.field, sd=5)
    if variant.startswith("day"): today(variant)
    yard.beyond(near=False)


assert halt
