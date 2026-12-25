"""On the wall: the walk, the corner post, and everything one watches from it: the slope, the frozen road, the river, the ridge."""
import math

import numpy as np

import kit as K
import rooms as R
from kit import barrel, beam, block, crate, cup, fbm, icicles, iron, lantern, lathe, lump, mesh, plain, plank, plant, rope, settle, slab, smooth, tube, wood
from yard import spears

CAM = {"at": (0.0, 0.0, 0.0), "yaw": 0.0, "fov": 82.0, "horizon": .50}
SIZE = (2240, 1052)
FACING = 170.0
ORDER = ["sky", "glowE", "glowW", "sunE", "sunN", "sunW", "moon", "post", "torch", "wall"]
LAMPS = {"post": .8, "wall": .7}
CROPS = {"day": (.325, .630, .500, .905)}  # the gap nearest to the reader
EYE = 1.62  # above the walk
TURN = 60.0  # degrees between the wall and the picture
STAND = (-1.75, .02)  # where one stands on it


def road(Y):
    """Where the road runs on the slope: x for every y."""
    return 16 * np.sin((Y - 20) / 34.0) * smooth(14, 60, Y) + 22 * smooth(90, 240, Y) - 6


def height(X, Y):
    z = -5.4 - 62 * smooth(6, 250, Y) ** .9 + 2.6 * fbm(X * .03, Y * .03, 4, 51) * smooth(8, 40, Y) + .5 * fbm(X * .22, Y * .22, 4, 52)
    z += 7 * smooth(20, 90, np.abs(X)) * fbm(X * .012 + 5, Y * .010, 3, 53)
    d = np.abs(X - road(Y))
    z -= .9 * smooth(4.2, 2.0, d) * smooth(10, 24, Y)
    r = smooth(232, 246, Y) * smooth(300, 286, Y)  # the river, flat under its ice
    return z * (1 - r) + (-68.5) * r


def slope():
    ys = np.concatenate([np.linspace(5, 40, 420), np.linspace(40.3, 130, 420), np.linspace(130.8, 330, 300)])
    ts = np.linspace(-1.35, 1.35, 1150)
    T, Y = np.meshgrid(ts, ys)
    X = T * (Y + 6)
    Z = height(X, Y)
    d = np.abs(X - road(Y))
    ruts = sum(smooth(.40, .12, np.abs(d - g)) for g in (.75, )) * smooth(8, 24, Y)
    Z = Z - .16 * ruts
    river = smooth(236, 246, Y) * smooth(298, 288, Y)
    bush = smooth(.12, .40, fbm(X * .16, Y * .16, 5, 57) - .10 + .10 * smooth(60, 180, Y)) * smooth(6, 9, d) * (1 - river)
    fine = smooth(-.1, .5, fbm(X * 1.7, Y * 1.3, 4, 58))
    k = np.clip(.62 * bush * fine + .34 * ruts + .14 * smooth(3.4, 1.2, d) * smooth(12, 24, Y), 0, .9)[..., None]
    col = K.SNOW * (1 - k) + np.array(K.hexc("#2c2a22")) * k
    ice = np.array(K.hexc("#5d6f78")) * (1 + .5 * fbm(X * .05, Y * .12, 5, 59))[..., None]
    lie = smooth(-.05, .35, fbm(X * .03, Y * .10, 5, 60))[..., None]
    col = col * (1 - river[..., None]) + (ice * (1 - lie) + K.SNOW * .95 * lie) * river[..., None]
    mesh("slope", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(X.shape[1], X.shape[0]), K.snowy("snow"), np.clip(col, 0, 1).reshape(-1, 3))
    # firs: few on the slope, where nobody has cut them yet
    kinds = [(3, 13.0, .34), (4, 15.0, .28), (6, 11.0, .40), (9, 8.0, .45)]
    rg = np.random.default_rng(12)
    n = 0
    while n < 95:
        y = float(26 + 205 * rg.random() ** .8)
        x = float(rg.uniform(-1.05, 1.05) * (y + 6))
        g = fbm(np.array([x * .018]), np.array([y * .018]), 3, 61)[0]
        if abs(x - float(road(np.array(y)))) < 8 or g < .02 or (abs(x) < 14 and y < 48): continue
        plant(kinds[int(rg.integers(4))], (x, y, float(height(np.array(x), np.array(y))) - .3), rg.uniform(0, 6.28), rg.uniform(.65, 1.1))
        n += 1
    # stumps and a bar across the road, a long way down
    y = 88.0
    x = float(road(np.array(y)))
    z = float(height(np.array(x), np.array(y)))
    for s in (-1, 1): beam((x + s * 4.4, y, z - .4), (x + s * 4.4, y, z + 1.6), .32, .32, R.OAK())
    beam((x - 4.6, y, z + 1.25), (x + 4.6, y, z + 1.30), .22, .22, R.OAK())


def today(variant):
    """In the gap of the parapet, another day."""
    x, y, z = .20, 1.78, 1.025
    snow = plain("heap", "#c3c9d2", .95, vary=.08, scale=5, bump=.25, dist=.012)
    K.seed(29)
    if variant == "day1":  # somebody's cup, forgotten where he watched
        cup((x + .10, y - .02, z + .01), rot=.6)
    elif variant == "day2":  # ammunition, in good order
        for a, b, c in ((-.16, -.08, 0), (0, -.09, 0), (.16, -.08, 0), (-.08, .05, 0), (.08, .05, 0), (-.08, -.04, .10), (.08, -.04, .10), (0, -.02, .185)):
            lump((x + .10 + a, y + b, z + .055 + c), (.064, .062, .058), snow, .10, sub=4, freq=2.2)
    elif variant == "day3":  # a bird, whittled on a long watch
        w = plain("whittled", "#94714a", .7, vary=.35, scale=26, bump=.7, dist=.004)
        with K.made() as it:
            lump((0, 0, .062), (.076, .044, .046), w, .05, sub=4, rot=(0, -18, 0), freq=2.2)
            lump((.066, 0, .112), (.032, .029, .030), w, .05, sub=4)
            lathe([(.013, 0), (.009, .016), (0, .036)], w, (.092, 0, .112), n=7, tilt=(0, 92, 0), soft=False)
            plank((-.045, 0, .052), (-.165, 0, .030), .050, .010, mat=w)
            for s_ in (-1, 1): lump((-.012, s_ * .036, .070), (.056, .012, .026), w, .06, sub=3, rot=(0, -10, s_ * 5))
            lump((0, 0, .012), (.060, .044, .020), w, .05, sub=3)
        K.turn(it, (x + .10, y - .02, z + .02), (0, 0, 172))


def works(deep=False, variant=""):
    """The parapet, the walk and the post, laid along x; turned afterwards."""
    oak = R.OAK()
    top, tooth = .92, 1.34
    u = -4.6
    i = 0
    while u < 7.2:  # merlons with a gap between
        block(u, u + .98, 1.55, 2.08, top - .02, tooth, 500 + i * 7, .009 if u < 2 else .014, "flrt", dust=.42, course=(.14, .24), wide=(.24, .52), rough=.019)
        K.cap(u, u + .98, 1.55, 2.08, tooth, (.13 + .05 * K.R.random()) * (2.3 if deep else 1), 700 + i, lean=.18)
        K.cap(u + .985, u + 1.715, 1.56, 2.09, top, (.09 + .03 * K.R.random()) * (3.2 if deep else 1), 720 + i, over=.004, lean=-.35 if i % 2 else .25)
        u += .98 + .74
        i += 1
    K.wall((-5, 1.55), (7.6, 1.55), top, step=.011, sd=491, dust=.42, course=(.15, .27), rough=.019)
    slab(-5, 7.6, 1.55, 2.08, top - .01, 495, .02, course=(.5, .55), wide=(.5, .9))
    K.wall((7.6, 2.08), (-5, 2.08), 6.5, z0=-5.6, step=.05, sd=497)
    # the corner: the wall turns back
    for k in range(3):
        a = 1.55 - .55 - k * 1.72
        block(7.08, 7.60, a - .98, a, top - .02, tooth, 560 + k * 7, .02, "flrt", dust=.5, course=(.14, .24), wide=(.24, .52))
        K.cap(7.08, 7.60, a - .98, a, tooth, .15, 740 + k)
    K.wall((7.08, 1.6), (7.08, -5), top, step=.02, sd=581, dust=.5)
    slab(7.08, 7.6, -5, 2.08, top - .01, 583, .03, course=(.5, .55), wide=(.5, .9))
    # boards under foot
    n = 74
    for k in range(n):
        x = -4.8 + (k + .5) * 12.4 / n
        plank((x, 1.60, -.04 + K.R.uniform(-.006, .006)), (x, -.75 + K.R.uniform(-.05, .02), -.04 + K.R.uniform(-.006, .006)), 12.4 / n - .012, .05, mat=oak)
    beam((-4.8, -.55, -.12), (7.0, -.55, -.12), .16, .18, oak)
    for x in (-3.4, -.9, 1.6, 4.1): beam((x, -.72, -.3), (x, -.72, .98), .09, .09, oak)
    for z in (.50, .92): beam((-4.8, -.72, z), (4.2, -.72, z + .01), .07, .06, oak)
    n, m = 150, 90
    X, Y = np.meshgrid(np.linspace(-6, 26, n), np.linspace(-26, -.6, m))
    Z = -3.05 + .10 * fbm(X * .5, Y * .5, 4, 81)
    mesh("yardsnow", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(n, m), K.snowy("snow"), (K.SNOW * (1 - .25 * smooth(0, .4, fbm(X * .9, Y * .9, 4, 82)))[..., None]).reshape(-1, 3))
    # the post: four uprights, a small roof of shingles, a bench box, a horn, a brazier
    x0, x1, y0, y1, h = 4.15, 6.75, -.45, 1.42, 2.25
    for x in (x0, x1):
        for y in (y0, y1): beam((x, y, -.05), (x, y, h + (.42 if y > .5 else .0)), .13, .13, oak)
    beam((x0 - .25, y0, h), (x1 + .25, y0, h), .13, .15, oak)
    beam((x0 - .25, y1, h + .42), (x1 + .25, y1, h + .42), .13, .15, oak)
    for x in (x0, x1):
        beam((x, y0 - .30, h + .02), (x, y1 + .38, h + .62), .10, .11, oak)
        beam((x, y1, h - .35), (x, y1 - .5, h + .20), .08, .08, oak)
    m = 24
    T, S = np.meshgrid(np.linspace(0, 1, 60), np.linspace(0, 1, 40))
    P = np.stack([x0 - .42 + (x1 - x0 + .84) * T, y0 - .46 + (y1 - y0 + 1.0) * S, h + .10 + .66 * S + .02 * fbm(T * 5, S * 3, 3, 71)], -1)
    mesh("roof", P.reshape(-1, 3), K.grid_faces(60, 40), wood("shingle", "#19130e", "#33281f", "#54483b", along=1))
    for k in range(m):
        x = x0 - .42 + (k + .5) * (x1 - x0 + .84) / m
        plank((x, y0 - .46, h + .075), (x, y1 + .54, h + .735), (x1 - x0 + .84) / m - .01, .03, up=(0, -.3, 1), mat=R.BOARD())
    icicles((x0 - .42, y0 - .46, h + .06), (x1 + .42, y0 - .46, h + .06), 40, (.04, .30), 9)
    # canvas on the weather side, stiff with ice
    nu, nv = 60, 46
    T, S = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
    P = np.stack([x1 + .10 + .03 * np.sin(S * 7 + T * 3), y0 + (y1 - y0) * T, (h + .05 + .40 * T) * (1 - S) + .015], -1)  # down to the boards, where the snow holds it
    K.sheet(P, K.cloth("canvas", "#b3a17c", "#75623f", through=.40, seams=5, frost=.55), group="canvas")
    R.brazier((4.75, .95, 0), .23, .56)
    crate((6.10, .98, 0), (.95, .50, .44), 0, True)
    K.blanket(np.stack([6.10 + (T := np.meshgrid(np.linspace(-.42, .42, 40), np.linspace(-1, 1, 40)))[0], .98 + np.clip(T[1], -.62, .62) * .42, .47 + .012 * np.sin(T[0] * 14) - np.clip(np.abs(T[1]) - .62, 0, 1) * .75], -1))
    cup((5.78, .84, .475), rot=1.0)
    # the horn, on its strap
    hx, hy, hz = x0 + .02, y1 - .10, 1.62
    pts = [(hx - .02 - .16 * math.sin(t), hy - .10, hz - .12 - .20 * (1 - math.cos(t))) for t in np.linspace(0, 1.9, 9)]
    tube(pts, .036, plain("horn", "#6b5a41", .45, vary=.6, scale=30, bump=.4), 14, taper=.30)
    rope(pts[0], (hx, hy - .04, hz + .14), .005, 0)
    rope(pts[-2], (hx, hy - .04, hz + .14), .005, .02)
    # a torch on the near upright, a lantern under the roof
    tube([(x0 - .02, y0 - .05, 1.55), (x0 - .10, y0 - .20, 1.68), (x0 - .13, y0 - .27, 1.82)], .014, iron())
    lathe([(.018, 0), (.028, .28), (.050, .32), (.055, .42), (.045, .44), (0, .43)], plain("pitch", "#17120e", .8), (x0 - .13, y0 - .27, 1.68), n=18, tilt=(8, 0, 0))
    K.FLAMES.append({"group": "torch", "at": (x0 - .13, y0 - .33, 2.17), "size": .18, "kind": "torch"})
    lantern((5.55, .25, 1.72), 1.2, "wall", hook=.42)
    # against the parapet: stones to throw, spears, a coil of rope, somebody's bow stave
    for k in range(17):
        a, b = K.R.uniform(-.30, .30), K.R.uniform(-.14, .14)
        s = K.R.uniform(.07, .115)
        lump((2.62 + a, 1.28 + b, .06 + (.12 if k > 10 else 0)), (s, s * .85, s * .75), plain("pebble", "#5d5850", .8, vary=.4, scale=9), .14, freq=1.4)
    for i in range(3):
        a, b = (3.15 + i * .13, 1.02, 0), (3.22 + i * .12, 1.50, 1.95 + .05 * i)
        tube([a, b], .015, wood("haft", "#4a3018", "#85602f", "#b48c50", along=2), 8)
        with K.made() as it: lathe([(.014, 0), (.018, .02), (.012, .08), (.034, .14), (.024, .24), (.001, .34)], plain("steel", "#8b8d90", .3, 1.0, vary=.2, scale=30, bump=.1, dist=.002), n=4, soft=False)
        d = (K.Vector(b) - K.Vector(a)).normalized()
        for o in it: o.matrix_world = K.Matrix.Translation(K.Vector(b)) @ K.Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4() @ o.matrix_world
    for k in range(5): tube([(1.02 + (.155 + .006 * k) * math.cos(t), 1.24 + (.150 + .005 * k) * math.sin(t), .03 + .026 * k) for t in np.linspace(0, 6.283, 26)], .012, plain("hemp", "#8a7448", .95, vary=.4, scale=90, bump=.6), 8)
    barrel((.42, 1.20, 0), .74, .25)
    K.cap(.42 - .245, .42 + .245, 1.20 - .245, 1.20 + .245, .775, .17 if deep else .085, 760, corners=2, over=0)


def build(deep=False, variant=""):
    K.seed(47)
    with K.made() as it:
        works(deep, variant)
        if variant.startswith("day"): today(variant)
        g = K.Ground(-4.9, 7.1, -.72, 1.54, step=.0105, sd=31, swell=.012)
        g.Z += .035
        g.drift([(-5, 1.62, 7.6, 1.62)], h=.20, reach=.42)
        g.drift([(6.70, -.6, 6.70, 1.5)], h=.16, reach=.45)  # against the canvas
        if deep:
            g.Z += (.20 + .10 * fbm(g.X * .9, g.Y * .9, 3, 77)).astype(np.float32)
            g.drift([(-5, 1.62, 7.6, 1.62)], h=.38, reach=.95)
        else:
            g.Z += .030
            g.path([(-4.8, .28), (-1.0, .22), (2.0, .30), (4.6, .35), (6.8, .40)], .55, .040, .5)
            g.milling(5.2, .35, .85, 34, .035)
            g.milling(.35, .70, .55, 16, .03)
            for off in (-.16, .05, .20): g.walk([(-4.6, .26 + off), (-1, .20 + off), (2, .28 + off), (4.5, .33 + off)], deep=.035)
            g.Z = np.maximum(g.Z, .008)  # nobody treads through to the boards
            k = smooth(.60, .38, np.hypot(g.X - 4.75, (g.Y - .95) * 1.15) + .05 * fbm(g.X * 5, g.Y * 5, 3, 78))  # but under the brazier it has melted
            g.Z -= (.10 * k).astype(np.float32)
        g.build()
        big = [o for o in K.SCENE.objects if o.name.split(".")[0] == "roof"]
        small = [o for o in K.SCENE.objects if o.type == "MESH" and o.name.split(".")[0] not in ("wall", "roof", "slab", "ground", "canvas", "sheet", "coals", "blanket", "snowcap", "heap")]
        settle(big, -5, 7.7, -5, 2.2, .014, .15, .10, ground=None, steep=1.5, sd=13, thin=.6, floor=.3)
        settle([o for o in small if o.location.x < 9], -4.8, 4.0, -.6, 1.52, .011, .045, .045, ground=g.field, sd=15)
    K.turn(it, (-STAND[0], -STAND[1], 0), (0, 0, 0))
    K.turn(it, (0, 0, -EYE), (0, 0, TURN))
    c, s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))
    for f in K.FLAMES: x, y, z = f["at"]; x, y = x - STAND[0], y - STAND[1]; f["at"] = (x * c - y * s, x * s + y * c, z - EYE)
    slope()
    from yard import beyond
    beyond(near=False)


assert spears
