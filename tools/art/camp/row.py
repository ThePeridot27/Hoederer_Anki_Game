"""The Row: twenty cottages for one trade, going down the hill towards the town, one great black stack over all of it."""
import math

import numpy as np

import houses as H
import kit as K
from kit import barrel, beam, fbm, lantern, log, plain, plank, smooth, wood
from yard import FIRE, fire, tube_ring  # noqa: F401

CAM = {"at": (0.0, 0.0, 1.66), "yaw": 0.0, "fov": 82.0, "horizon": .46}
SIZE = (2240, 1052)
FACING = 214.0
ORDER = ["sky", "glowE", "glowW", "sunE", "sunN", "sunW", "moon", "fire1", "fire2", "fire3", "post", "window"]
W = 5.7  # from the middle of the road to the doors


def fall(y):
    """The road goes down."""
    y = np.asarray(y, float)
    return -.055 * np.clip(y - 9, 0, None) - .0006 * np.clip(y - 9, 0, 80) ** 2


def terrace(side):
    """Six on this side in sight. Each is a little lower than the last, and no two doors were ever painted together."""
    wide = 4.7
    doors = ("#2f4a4c", "#5a2f26", "#3f4a33", "#26303f", "#6a5a36", "#43333f")
    y = 3.1 if side < 0 else 4.6
    for i in range(7):
        z = float(fall(y + wide / 2)) - .02
        near, far = (side * W, y), (side * W, y + wide - .06)
        p, q = (near, far) if side < 0 else (far, near)
        flip = (i + (side > 0)) % 2
        dr = .55 if flip else 3.15
        ws = ((2.0, .74, .82, 1.62), (3.45, .62, .86, 1.60)) if flip else ((.55, .74, .82, 1.62), (1.85, .62, .86, 1.60))
        lit = {(-1, 0): (0,), (-1, 1): (0, 1), (-1, 3): (1,), (-1, 4): (0,), (1, 0): (), (1, 1): (0,), (1, 2): (0, 1), (1, 4): (1,), (1, 5): (0,)}.get((side, i), ())
        shut = {(1, 0): (0, 1), (-1, 2): (0, 1), (1, 3): (1,)}.get((side, i), ())
        H.cottage(p, q, z, 4.8, 2.30 + .08 * math.sin(i * 2.1 + side), 1.95, 300 + 20 * i + (7 if side > 0 else 0), dr, ws, lit, shut, (.12,) if flip else (.88,), .022 if i < 2 else .03, colour=doors[(i + (3 if side > 0 else 0)) % 6])
        y += wide


def town():
    """Below: roofs, half of them without smoke, the works, the wall."""
    r = np.random.default_rng(12)
    slate = plain("farroof", "#bcc3cc", .95, vary=.22, scale=.5, bump=.2)  # under snow, all of them
    stone = plain("farstone", "#514c46", .95, vary=.4, scale=.8, bump=.3)
    for i in range(46):
        x, y = r.uniform(-34, 40), r.uniform(46, 96)
        if abs(x) < 4.5 + .03 * y or math.hypot(x - 12, y - 70) < 9: continue
        w, d, h, a = r.uniform(4, 7.5), r.uniform(4, 5.5), r.uniform(2.6, 5.2), r.uniform(-.35, .35) + (1.57 if r.random() < .3 else 0)
        z = float(fall(y)) - .4 - .02 * abs(x)
        c, s = math.cos(a), math.sin(a)
        q = lambda u, v, zz: (x + c * u - s * v, y + s * u + c * v, z + zz)  # noqa: E731,B023
        R_ = 1.9
        K.mesh("house", [q(-w / 2, -d / 2, 0), q(w / 2, -d / 2, 0), q(w / 2, d / 2, 0), q(-w / 2, d / 2, 0), q(-w / 2, -d / 2, h), q(w / 2, -d / 2, h), q(w / 2, d / 2, h), q(-w / 2, d / 2, h)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], stone, soft=False)
        K.mesh("gable", [q(-w / 2, -d / 2, h), q(-w / 2, d / 2, h), q(-w / 2, 0, h + R_), q(w / 2, -d / 2, h), q(w / 2, d / 2, h), q(w / 2, 0, h + R_)], [(0, 1, 2, 2), (3, 5, 4, 4)], stone, soft=False)
        K.mesh("roof", [q(-w / 2 - .2, -d / 2 - .3, h - .2), q(w / 2 + .2, -d / 2 - .3, h - .2), q(w / 2 + .2, 0, h + R_), q(-w / 2 - .2, 0, h + R_), q(w / 2 + .2, d / 2 + .3, h - .2), q(-w / 2 - .2, d / 2 + .3, h - .2)], [(0, 1, 2, 3), (3, 2, 4, 5)], slate, soft=False)
        cx, cy, cz = q(w * .32, 0, h + R_)
        K.beam((cx, cy, cz - .6), (cx, cy, cz + 1.0), .7, .6, stone)
        if r.random() < .38:  # somebody is in
            u = r.uniform(-w * .3, w * .1)
            K.mesh("pane", [q(u, -d / 2 - .02, h * .35), q(u + .7, -d / 2 - .02, h * .35), q(u + .7, -d / 2 - .02, h * .35 + .85), q(u, -d / 2 - .02, h * .35 + .85)], [(0, 1, 2, 3)], plain("horn", "#8a6b3c", .35, vary=.5, scale=14, bump=.1), soft=False, group="farwindow")
    H.stack(12.0, 72.0, float(fall(72)) - 2.0, 27.0, 2.3)
    H.headframe(25.0, 78.0, float(fall(78)) - 1.0, 1.25, 24)


def ground():
    g = K.Ground(-W - .02, W + .02, 2.6, 24.0, step=.0135, sd=91, swell=.06)
    g.Z += fall(g.Y).astype(np.float32) + (.12 * smooth(3.6, 5.6, np.abs(g.X)) * (1 + .6 * fbm(g.X * .6, g.Y * .6, 3, 92))).astype(np.float32)
    g.path([(.2, 2.6), (-.2, 8), (.1, 16), (0, 24)], 1.35, .11, .6)
    g.rut([(-.5, 2.6), (-.8, 9), (-.4, 17), (-.5, 24)], deep=.05)
    for off in (-.9, -.5, .3, .8, 1.1): g.walk([(off, 2.6), (off * .7 - .2, 8), (off, 16), (off * .8, 24)], deep=.055)
    for side, ys in ((-1, (4.1, 11.1, 13.5, 20.6)), (1, (7.0, 12.2, 16.6, 21.6))):
        for y in ys: g.path([(side * .6, y - .5), (side * 3.2, y), (side * (W - .3), y + .1)], .34, .08, .45)
    fx, fy = FIRE
    g.milling(fx, fy, 1.9, 60, .045)
    g.Z -= (.06 * smooth(2.0, .9, np.hypot(g.X - fx, g.Y - fy))).astype(np.float32)
    g.thaw(fx, fy, .62, 1.2, floor=-.12)
    return g


def around():
    # a bench somebody carried out, bowls on it; a gatepost; snow shovelled to the side
    with K.made() as it:
        plank((-1.0, 0, .44), (1.0, 0, .44), .28, .045, mat=wood("board", "#22170e", "#493320", "#775839", along=2))
        for x in (-.78, .78): plank((x, 0, 0), (x, 0, .42), .24, .04, up=(1, 0, 0), mat=wood("oak", "#1a110a", "#38261a", "#5f4631", along=2))
        for x, y in ((-.55, .02), (-.18, -.03), (.42, .03)): K.bowl((x, y, .463))
    K.turn(it, (.05, 8.15, 0), (0, 0, 64))
    log((3.05, 8.55, .15), (3.55, 7.25, .15), .16)
    for k, (x, y) in enumerate(((-4.95, 6.3), (-5.05, 6.95), (4.95, 8.9))): barrel((x, y, float(fall(y)) + .05), .74 + .05 * (k % 2), .27)
    beam((-3.7, 3.6, -.1), (-3.68, 3.6, 1.22), .20, .20, plain("post", "#57524b", .95, vary=.5, scale=5, bump=.8))
    m = wood("haft", "#4a3018", "#85602f", "#b48c50", along=2)
    K.tube([(4.95, 5.1, .05), (5.25, 5.35, 1.30)], .017, m, 8)  # a good shovel, back where it belongs
    plank((4.88, 5.03, -.02), (4.98, 5.12, .30), .24, .012, up=(-.6, .7, 0), mat=K.iron())
    # a lamp on a hook by the first door
    lantern((-W + .42, 7.55, 1.72 + float(fall(7.5))), 1.3, "post", hook=.14)
    K.tube([(-W + .02, 7.55, 2.02), (-W + .30, 7.55, 2.10), (-W + .42, 7.55, 2.06)], .010, K.iron(), 6)
    snow = plain("heap", "#c3c9d2", .95, vary=.10, scale=2.5, bump=.35, dist=.03)
    rr = np.random.default_rng(5)
    for side in (-1, 1):
        for i in range(26):
            y = 3.2 + i * .85 + rr.uniform(-.3, .3)
            if any(abs(y - d) < .75 for d in ((4.1, 11.1, 13.5, 20.6) if side < 0 else (7.0, 12.2, 16.6, 21.6))): continue
            s = rr.uniform(.28, .55)
            K.lump((side * rr.uniform(3.7, 4.6), y, float(fall(y)) + .08), (s * 1.3, s, s * .62), snow, .14, sub=4, freq=1.8)


def build(deep=False, variant=""):
    K.seed(91)
    g = ground()
    g.build(lod=[(0, 1), (6, 2), (11, 3)])
    K.THE_GROUND = g
    terrace(-1)
    terrace(1)
    big = [o for o in K.SCENE.objects if o.name.split(".")[0] in ("wall", "roof")]
    K.settle(big, -11.4, 11.4, 2.6, 38.5, .036, .30, .24, ground=None, steep=1.5, sd=3, thin=.75, floor=.3)
    fire(variant)
    before = set(K.SCENE.objects)
    around()
    K.settle([o for o in K.SCENE.objects if o not in before and o.type == "MESH" and o.name.split(".")[0] not in ("snow", "lump")], -5.6, 5.6, 3.0, 11.0, .0125, .05, .05, ground=g.field, sd=5, bare=lambda X, Y, Z: smooth(1.2, 2.6, np.hypot(X - FIRE[0], Y - FIRE[1])))
    town()
    far = [o for o in K.SCENE.objects if o.name.split(".")[0] in ("house", "gable")]
    assert far
    H.mountain(17, high=380)
    # the slope the town lies on
    X, Y = np.meshgrid(np.linspace(-160, 160, 300), np.linspace(23.4, 190, 260))
    Z = fall(Y) - .45 - .02 * np.abs(X) + .5 * fbm(X * .05, Y * .05, 4, 93)
    d = (.45 * smooth(.0, .5, fbm(X * .3, Y * .3, 4, 94)) * smooth(30, 50, Y))[..., None]
    K.mesh("floor", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(300, 260), snow_mat(), (K.SNOW * (1 - d) + np.array(K.hexc("#4a4640")) * d).reshape(-1, 3))


def snow_mat():
    return K.snowy("snow")
