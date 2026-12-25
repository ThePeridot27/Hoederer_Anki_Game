"""The way in: a wall with a gap where the gate was, a chain across it, and behind the chain a town with half its chimneys out."""
import math

import numpy as np

import houses as H
import kit as K
import row
from kit import barrel, beam, block, crate, fbm, iron, lathe, plain, plank, smooth, tube, wall, wood

CAM = {"at": (0.0, 0.0, 1.66), "yaw": 0.0, "fov": 80.0, "horizon": .43}
SIZE = (2240, 1052)
FACING = 190.0
ORDER = ["sky", "glowE", "glowW", "sunE", "sunN", "sunW", "moon", "window"]


def lie(x, y):
    """The street climbs to the foot of the mountain."""
    return .050 * np.clip(np.asarray(y, float) - 9, 0, None) + .012 * np.abs(x) * smooth(10, 30, np.asarray(y, float))


def gap():
    """Two ends of a town wall, two posts, a chain; a sheet under oilcloth on the right one."""
    G = H.GRANITE
    for x0, x1, sd in ((-13.5, -3.62, 611), (3.72, 13.5, 612)):
        wall((x0, 8.10), (x1, 8.10), 2.30, -.05, step=.020, sd=sd, dust=.4, tones=G, course=(.20, .36), wide=(.34, .85), rough=.026)
        wall((x1, 8.80), (x0, 8.80), 2.30, -.05, step=.05, sd=sd + 5, dust=.3, tones=G)
        x, k = x0, 0  # coping stones, each laid by somebody else: a little higher, a little forward, one gone
        while x < x1 - .05:
            w = min(K.R.uniform(.72, 1.12), x1 - x)
            up, out = K.R.uniform(-.02, .02), K.R.uniform(-.03, .03)
            if (sd, k) not in ((611, 8), (612, 3)): block(x + .006, x + w - .006, 7.99 + out, 8.91, 2.235 + up, 2.43 + up, sd=sd + 30 + k, step=.022, tones=G, course=(.30, .40), wide=(1.5, 2.0), rough=.016, dust=.2)
            x, k = x + w, k + 1
    for x0, x1, h, sd in ((-3.70, -2.86, 2.86, 620), (2.92, 3.78, 2.78, 621)):  # the piers the gate hung on
        block(x0, x1, 7.94, 8.92, -.1, h, sd=sd, step=.018, tones=G, course=(.24, .38), wide=(.34, .62), rough=.024, dust=.35)
        block(x0 - .09, x1 + .09, 7.85, 9.01, h - .02, h + .17, sd=sd + 3, step=.02, tones=G, course=(.3, .4), wide=(1.5, 2.0), rough=.014, dust=.2)
        s_ = 1 if x0 < 0 else -1
        ex = x1 if s_ > 0 else x0
        for zz in (.55, 2.05):  # their hinges are still in the stone
            beam((ex, 8.02, zz), (ex + s_ * .10, 8.02, zz), .05, .07, iron())
            lathe([(.030, 0), (.030, .13), (.018, .13), (.018, 0)], iron(), (ex + s_ * .12, 8.02, zz - .065), n=16)
    oak = wood("oldpost", "#17100b", "#332419", "#5c4733", along=2)
    for x in (-2.55, 2.62): beam((x, 7.72, -.2), (x + .02, 7.72, 1.62), .22, .22, oak, rough=.012)
    I = iron("chain", "#3a3632", "#5a3a26", .55)
    n = 46  # links, hanging in their curve
    pts = [(-2.43 + 4.93 * t, 7.70, 1.24 - .44 * (1 - (2 * t - 1) ** 2)) for t in np.linspace(0, 1, n)]
    for i in range(n - 1):
        a, b = np.array(pts[i]), np.array(pts[i + 1])
        d = (b - a) / np.linalg.norm(b - a)
        side = np.array((0, 1, 0)) if i % 2 else np.cross(d, (0, 1, 0))
        c = (a + b) / 2
        h, r = .072, .030
        loop = [c + d * (h * math.cos(t)) + side * (r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 15)]
        tube([tuple(v) for v in loop], .0085, I, 6)
    for x in (-2.55, 2.62): lathe([(.05, 0), (.062, .01), (.062, .02), (.05, .03), (.04, .02), (.04, .01)], I, (x, 7.60, 1.24), n=20, tilt=(90, 0, 0))
    # the sheet
    x, y, z = 2.62, 7.595, 1.20
    U, V = np.meshgrid(np.linspace(-1, 1, 90), np.linspace(-1, 1, 130))
    ink = .8 * (np.sin(V * 52) > .35) * (np.abs(U) < .74) * (np.abs(V) < .80) * (fbm(U * 26, V * 9, 2, 8) > -.12)
    ink = np.maximum(ink, .9 * (np.abs(V - .86) < .045) * (np.abs(U) < .52))
    col = np.array(K.hexc("#c9bb98")) * (1 + .12 * fbm(U * 2, V * 2, 4, 9)[..., None]) * (1 - ink[..., None] * .75)
    K.mesh("sheet", np.stack([x + U * .105, y - .004 + 0 * U + .006 * np.sin(V * 4), z + V * .150], -1).reshape(-1, 3), K.grid_faces(90, 130), K.painted("paper", .85, grain=80, bump=.08), np.clip(col, 0, 1).reshape(-1, 3))
    oil = plain("oilcloth", "#3a3a2c", .35, vary=.4, scale=20, bump=.2)
    T, S = np.meshgrid(np.linspace(-1, 1, 40), np.linspace(0, 1, 26))
    K.sheet(np.stack([x + T * .135, y - .012 - .055 * np.sin(S * 1.5) - .01 * np.sin(T * 5), z + .215 - .085 * S - .015 * T ** 2], -1), oil, group="oilcloth", thick=.003)


def street():
    doors = ("#2f4a4c", "#5a2f26", "#3f4a33", "#26303f", "#6a5a36", "#43333f")
    # left: houses with people in them; right: the storehouse, then more houses, fewer and fewer lit
    y = 11.6
    for i in range(5):
        x = -5.2 - .35 * i
        H.cottage((x, y), (x + .25, y + 5.0), float(lie(x, y + 2.5)) - .03, 4.8, 2.5 + .2 * (i % 2), 2.1, 640 + 20 * i, (.6, 3.4)[i % 2], ((2.1, .74, .85, 1.66), (3.6, .62, .88, 1.64)) if i % 2 == 0 else ((.6, .74, .85, 1.66), (2.0, .62, .88, 1.64)), ((0,), (0, 1), (), (1,), ())[i], ((), (), (0,), (), (0, 1))[i], (.15, .85)[i % 2:i % 2 + 1], .024 if i < 2 else .034, colour=doors[i])
        y += 5.6
    # the storehouse: thick, one window, an iron door
    x0, x1, y0, y1 = 4.7, 11.5, 13.0, 21.5
    z = float(lie(x0, 15)) - .05
    wall((x0, y1), (x0, y0), 3.6, z, step=.024, sd=720, dust=.36, tones=H.GRANITE, course=(.24, .42), wide=(.4, 1.0), rough=.028, holes=((3.4, 4.75, 0, 2.15), (6.6, 7.1, 1.7, 2.25)))
    wall((x0, y0), (x1, y0), 5.6, z, step=.026, sd=721, dust=.36, tones=H.GRANITE, course=(.24, .42), wide=(.4, 1.0), rough=.028, top=lambda u: 3.6 + 2.0 * (1 - np.abs(u - 3.4) / 3.4))
    I = iron("doorplate", "#2d2a28", "#5a3622", .5)
    plank((x0 + .10, y1 - 4.075, z), (x0 + .10, y1 - 4.075, z + 2.15), 1.34, .05, up=(-1, 0, 0), mat=I)
    for zz in (.35, 1.05, 1.80): plank((x0 + .05, y1 - 3.42, z + zz), (x0 + .05, y1 - 4.73, z + zz), .09, .02, up=(-1, 0, 0), mat=iron())
    for zz in np.linspace(.12, 2.05, 9):
        for yy in (3.46, 4.69): lathe([(0, 0), (.018, 0), (.012, .012), (0, .015)], iron(), (x0 + .07, y1 - yy, z + zz), n=8, tilt=(0, -90, 0))
    beam((x0 - .02, y1 - 3.2, z + 2.25), (x0 - .02, y1 - 4.95, z + 2.25), .22, .24, wood("oak", "#1a110a", "#38261a", "#5f4631", along=2))
    for k in (-.12, .12): tube([(x0 + .05, y1 - 6.85 + k, z + 1.66), (x0 + .05, y1 - 6.85 + k, z + 2.30)], .013, iron(), 6)
    K.mesh("pane", [(x0 + .16, y1 - 6.6, z + 1.7), (x0 + .16, y1 - 7.1, z + 1.7), (x0 + .16, y1 - 7.1, z + 2.25), (x0 + .16, y1 - 6.6, z + 2.25)], [(0, 1, 2, 3)], plain("horn", "#8a6b3c", .35, vary=.5, scale=14, bump=.1), soft=False, group="window")
    slate = wood("slate", "#1c1e21", "#33363a", "#4c5054", along=1, rough=.7)
    cx = (x0 + x1) / 2
    for s in (-1, 1):
        T, S = np.meshgrid(np.linspace(0, 1, 70), np.linspace(0, 1, 30))
        X = cx + s * (x1 - cx + .35) * (1 - S)
        P = np.stack([X, y0 - .35 + (y1 - y0 + .7) * T, z + 3.6 - .2 + 2.2 * S + .03 * fbm(T * 6, S * 3, 3, 11)], -1)
        K.mesh("roof", P.reshape(-1, 3), K.grid_faces(70, 30)[:, ::s], slate)
    K.icicles((x0 - .35, y0 - .3, z + 3.36), (x0 - .35, y1 + .3, z + 3.36), 70, (.05, .42), 14)
    yy = 23.6
    for i in range(3):
        xx = 5.4 + .5 * i
        H.cottage((xx + .2, yy + 5.0), (xx, yy), float(lie(xx, yy + 2.5)) - .03, 4.8, 2.5, 2.1, 760 + 20 * i, 3.3, ((.6, .74, .85, 1.66), (2.0, .62, .88, 1.64)), ((1,), (), ())[i], ((), (0, 1), (0,))[i], (.2,), .034, colour=doors[(i + 3) % 6])
        yy += 5.7
    # kegs an old man sits on, a barrow, crates, shovels by a door
    for k, (x, yk) in enumerate(((4.15, 13.4), (4.2, 14.05), (3.75, 13.75))): barrel((x, yk, float(lie(x, yk))), .52, .20)
    barrel((4.0, 13.75, float(lie(4, 13.7)) + .52), .50, .19)
    crate((-4.35, 11.3, .06), (.70, .50, .42), .2)
    crate((-4.30, 11.35, .48), (.52, .40, .32), -.1)
    m = wood("haft", "#4a3018", "#85602f", "#b48c50", along=2)
    for i in range(3): tube([(-4.55 + .12 * i, 12.7 + .3 * i, .12), (-4.95, 12.9 + .3 * i, 1.38)], .016, m, 8)
    barrow((1.75, 12.6, float(lie(1.7, 12.6)) - .02), 118)


def barrow(at, rot):
    m = wood("board", "#22170e", "#493320", "#775839", along=2)
    with K.made() as it:
        for s in (-1, 1): beam((-.95, s * .30, .52), (.62, s * .16, .30), .05, .06, m)
        for k in range(4): plank((-.42, -.22 + k * .147, .47), (.36, -.15 + k * .10, .36), .13, .02, mat=m)
        for s in (-1, 1): plank((-.45, s * .30, .60), (.38, s * .20, .48), .20, .02, up=(0, 1, 0), mat=m)
        for s in (-1, 1): beam((-.40, s * .27, .44), (-.46, s * .27, 0), .045, .05, m)
        tube([(.62 + .22 * math.cos(t), 0, .22 + .22 * math.sin(t)) for t in np.linspace(0, 6.283, 30)], .022, iron(), 8)
        for k in range(6): beam((.62, 0, .22), (.62 + .20 * math.cos(k * 1.047), 0, .22 + .20 * math.sin(k * 1.047)), .03, .025, m)
        K.sack((-.08, 0, .44), (.24, .17, .16), .3, tie=False, col="#a89a78")
    K.turn(it, at, (0, 0, rot))


def ground():
    g = K.Ground(-9.5, 9.5, 2.6, 19.0, step=.0145, sd=97, swell=.08)
    g.Z += lie(g.X, g.Y).astype(np.float32) + (.20 * smooth(3.0, 6.5, np.abs(g.X)) * smooth(8.6, 7.0, g.Y) * (1 + .5 * fbm(g.X * .5, g.Y * .5, 3, 63))).astype(np.float32)
    g.drift([(-9.5, 7.7, -3.2, 7.6), (3.3, 7.6, 9.5, 7.8)], .30, .85)
    g.path([(.1, 9.2), (0, 12), (.2, 16), (.1, 19)], 1.5, .10, .75)
    g.path([(.1, 2.6), (.2, 5), (0, 7.4)], 1.1, .09, .45)
    g.rut([(-.2, 2.6), (-.1, 5.0), (.1, 7.2)], deep=.05)
    g.milling(.2, 6.2, 1.9, 90, .05)
    g.milling(0, 9.8, 1.8, 60, .045)
    for off in (-.7, -.2, .4, .9): g.walk([(off, 2.6), (off * .8, 5.0), (off, 7.2)], deep=.07)
    for off in (-1.0, .3, .9): g.walk([(off, 9.0), (off * .8, 13), (off, 19)], deep=.05)
    return g


def build(deep=False, variant=""):
    K.seed(97)
    g = ground()
    g.build(lod=[(0, 1), (6, 2), (10, 3)])
    K.THE_GROUND = g
    gap()
    street()
    big = [o for o in K.SCENE.objects if o.name.split(".")[0] in ("wall", "roof", "slab")]
    K.settle(big, -13.5, 13.5, 7.2, 42.0, .038, .30, .24, ground=None, steep=1.5, sd=3, thin=.75, floor=.3)
    small = [o for o in K.SCENE.objects if o.type == "MESH" and o not in big and o.name.split(".")[0] not in ("ground", "wall", "roof", "slab", "snowcap", "pane", "sheet", "ice", "stack")]
    K.settle(small, -5.6, 5.6, 7.3, 15.5, .0125, .05, .05, ground=g.field, sd=5)
    # behind: the works, more roofs, the mountain
    keep = row.fall
    row.fall = lambda y: lie(0, y)
    try: row.town()
    finally: row.fall = keep
    X, Y = np.meshgrid(np.linspace(-190, 190, 380), np.linspace(2.0, 210, 420))
    inside = smooth(-9.9, -9.3, X) * smooth(9.9, 9.3, X) * smooth(19.4, 18.8, Y) * smooth(2.2, 2.7, Y)
    Z = lie(X, Y) - .30 * (Y > 12) - .5 * inside + .4 * fbm(X * .05, Y * .05, 4, 93) * smooth(14, 30, Y) + .10 * fbm(X * .45, Y * .45, 3, 61)
    d = (.45 * smooth(.0, .5, fbm(X * .3, Y * .3, 4, 94)) * smooth(18, 34, Y))[..., None]
    K.mesh("floor", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(380, 420), K.snowy("snow"), (K.SNOW * (1 - d) + np.array(K.hexc("#4a4640")) * d).reshape(-1, 3))
    H.mountain(7, y0=110, high=470, lean=.10)


assert block
