"""The yard of the old toll house: the fire, the stores under canvas, the well, the barred gate, the hall."""
import math

import numpy as np

import kit as K
from kit import (Vector, barrel, beam, blanket, block, bowl, cloth, crate, cup, fbm, hang, icicles, iron, lantern, lathe, log, lump, made, mesh, plain,
                 plank, plant, rope, sack, settle, sheet, slab, sledge, smooth, split_log, tube, turn, wall, wood)

FIRE = (1.75, 7.5)
CAM = {"at": (0.0, 0.0, 1.66), "yaw": 0.0, "fov": 84.0, "horizon": .445}  # horizon: how far up the picture it lies
SIZE = (2592, 1216)
FACING = 170.0  # the compass bearing the reader looks along (180 is south)


def ground(deep=False):
    g = K.Ground(-10.5, 11.0, 2.7, 17.0, step=.0125, sd=11, swell=.055)
    g.drift([(-11.2, 9.6, -3.9, 15.6), (-3.9, 16.2, 12, 15.4), (10.2, 6.5, 9.4, 15.6)], h=.42 if not deep else .75, reach=1.0 if not deep else 1.7)
    g.drift([(-7.3, 8.5, -3.9, 6.8)], h=.12, reach=.35)
    if deep:
        for x, y, r in ((FIRE[0], FIRE[1], 1.5), (5.9, 9.6, 1.4), (4.3, 5.4, 1.5), (-.1, 7.6, 1.0)):
            g.hollow(x, y, r, r, -.10)
        g.Z += .11
        g.hollow(FIRE[0], FIRE[1], .62, .62, .30)
        return g
    fx, fy = FIRE
    g.path([(.1, 2.6), (.25, 4.2), (.9, 5.9)], .42, .06, .30)
    g.path([(fx - 1.6, fy + .2), (-1.8, 9.2), (-2.6, 11.3), (-3.6, 13.2), (-5.1, 13.4)], .50, .09, .55)  # to the hall's door
    g.path([(fx + 1.0, fy + 1.0), (4.0, 9.2), (5.1, 9.2)], .40, .08, .40)  # to the well
    g.path([(1.2, 9.2), (-.4, 11.8), (-1.5, 14.8)], .48, .08, .45)  # to the gate
    g.path([(-2.4, 7.9), (-.9, 7.4), (.6, 7.3)], .45, .08, .55)  # to the stores
    g.path([(-.8, 13.6), (3.4, 13.9), (7.3, 13.4)], .42, .07, .35)  # along the wall to the stair
    for a, b, c in ((fx, fy, 2.0), (-2.4, 7.7, .7), (5.0, 9.0, .6)):
        k = smooth(c * 1.15, c * .55, np.hypot(g.X - a, g.Y - b) * (1 + .25 * fbm(g.X * .9, g.Y * .9, 3, 71)))
        g.worn = np.maximum(g.worn, k.astype(np.float32))
        g.dirt = np.maximum(g.dirt, (k * .55).astype(np.float32))
        g.Z -= (.07 * k).astype(np.float32)
    g.milling(fx, fy, 2.1, 70, .045)
    g.milling(-2.3, 7.7, .8, 24, .035)
    g.milling(5.0, 9.0, .6, 14, .04)
    g.milling(-1.5, 14.6, .9, 12, .04)
    for off in (-.18, .05, .22, .34):
        g.walk([(.1 + off, 2.5), (.25 + off, 4.2), (.95 + off * .7, 5.9)], deep=.055)
    g.walk([(-1.5, 2.6), (-1.25, 4.8), (-1.9, 6.7)], deep=.085)
    g.walk([(3.2, 2.7), (2.7, 4.4), (2.4, 5.7)], deep=.085)
    g.walk([(-2.6, 5.4), (-1.2, 5.6), (.1, 6.2)], deep=.08)
    g.walk([(6.8, 5.2), (5.6, 6.8), (5.2, 8.6)], deep=.085)
    for off in (-.16, .16):
        g.walk([(fx - 1.6, fy + .2 + off), (-1.8, 9.2 + off), (-2.6 + off, 11.3), (-3.6 + off, 13.2)], deep=.05)
        g.walk([(1.2 + off, 9.2), (-.4 + off, 11.8), (-1.5 + off, 14.8)], deep=.05)
        g.walk([(fx + 1.0, fy + 1.0 + off), (4.0, 9.2 + off), (5.0, 9.2 + off)], deep=.05)
    g.rut([(4.35, 5.3), (4.9, 8.0), (3.0, 11.4), (-1.3, 14.9)], deep=.045)
    g.thaw(fx, fy, .62, 1.25, floor=-.13)
    return g


def hall():
    """The long wall behind the stores, with its door, two lit windows and a roof under snow."""
    p, q, h = (-11.4, 9.4), (-3.9, 15.4), 3.7
    d = np.array(q) - np.array(p)
    L = float(np.hypot(*d))
    d = d / L
    n = np.array((d[1], -d[0]))
    at = lambda u, z, o=0.0: (p[0] + d[0] * u + n[0] * o, p[1] + d[1] * u + n[1] * o, z)  # noqa: E731
    doors, wins = (7.55, 8.60, 0, 1.75, .55), ((2.9, 3.5, 1.55, 2.5), (5.35, 5.95, 1.55, 2.5))
    wall(p, q, h, step=.018, sd=21, dust=.30, holes=(doors,) + wins, soot=((8.1, 2.6, .7),))
    dark = plain("inside", "#0a0807", vary=.1, bump=0)
    glass = plain("horn", "#8a6b3c", .35, vary=.5, scale=14, bump=.1)
    oak = wood("oak", "#1a110a", "#38261a", "#5f4631", along=2)
    for u0, u1, v0, v1 in wins:
        for a, b, w in ((u0, u0, .10), (u1, u1, .10)): beam(at(a, v0 - .05, -.02), at(b, v1 + .05, -.02), w, .16, oak)
        beam(at(u0 - .14, v0 - .04, .02), at(u1 + .14, v0 - .04, .02), .10, .20, oak)
        beam(at(u0 - .16, v1 + .06, .01), at(u1 + .16, v1 + .06, .01), .15, .18, oak)
        c = [at(u0, v0, -.10), at(u1, v0, -.10), at(u1, v1, -.10), at(u0, v1, -.10)]
        mesh("pane", c, [(0, 1, 2, 3)], glass, uv=np.array(((0, 0), (1, 0), (1, 1), (0, 1))), soft=False, group="window")
        for t in (.5,): beam(at(u0 + (u1 - u0) * t, v0, -.075), at(u0 + (u1 - u0) * t, v1, -.075), .035, .035, oak)
        for t in (.33, .66): beam(at(u0, v0 + (v1 - v0) * t, -.075), at(u1, v0 + (v1 - v0) * t, -.075), .03, .03, oak)
        # a shutter folded back
        for k in range(3): plank(at(u0 - .62 + k * .19, v0, .06), at(u0 - .62 + k * .19, v1, .05), .18, .028, up=(n[0], n[1], 0), mat=wood("shutter", "#1f1510", "#3b2a1e", "#6b5641", along=2))
        for z in (v0 + .18, v1 - .18): plank(at(u0 - .73, z, .085), at(u0 - .12, z, .075), .07, .022, up=(n[0], n[1], 0), mat=iron())
    # the door, a little open
    u0, u1, _, v1, _ = doors
    for k in range(5):
        a = .05 + .0 * k
        plank(at(u0 + .02 + (k + .5) * .205, .06, -.12 - a * .2), at(u0 + .02 + (k + .5) * .205, v1 + .55 * math.sqrt(max(.02, 1 - ((k - 2) / 2.7) ** 2)), -.12), .20, .05, up=(n[0], n[1], 0), mat=oak)
    for z in (.45, 1.65): plank(at(u0, z, -.085), at(u1 - .12, z, -.085), .075, .02, up=(n[0], n[1], 0), mat=iron())
    lathe([(0, 0), (.02, 0), (.02, .02)], iron(), at(u1 - .16, 1.05, -.07), n=12)
    slab(at(8.08, 0)[0] - .8, at(8.08, 0)[0] + .9, at(8.08, 0)[1] - .95, at(8.08, 0)[1] + .2, .11, 23)
    # roof: rafters, boards, then snow
    rise, run, over = 3.3, 3.6, .75
    top = np.array((-n[0], -n[1])) * run
    a0, a1 = -.5, L + .5
    ea, eb = at(a0, h - .10, over), at(a1, h - .10, over)
    ra, rb = (at(a0, 0)[0] + top[0], at(a0, 0)[1] + top[1], h + rise), (at(a1, 0)[0] + top[0], at(a1, 0)[1] + top[1], h + rise)
    nu, nv = 90, 40
    T, S = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
    P = ((1 - S)[..., None] * ((1 - T)[..., None] * np.array(ea) + T[..., None] * np.array(eb)) + S[..., None] * ((1 - T)[..., None] * np.array(ra) + T[..., None] * np.array(rb)))
    P[..., 2] += .05 * fbm(T * 6, S * 3, 3, 5) - .10 * np.sin(np.pi * T) * S
    mesh("roof", P.reshape(-1, 3), K.grid_faces(nu, nv), wood("shingle", "#19130e", "#33281f", "#54483b", along=1))
    for k in range(17):
        u = a0 + .2 + k * (a1 - a0 - .4) / 16
        beam(at(u, h - .02, -.35), at(u, h - .20, over - .05), .11, .13, oak)
    beam(at(a0, h - .16, over), at(a1, h - .16, over), .05, .15, oak, bow=-.03)
    icicles(at(a0, h - .24, over), at(a1, h - .24, over), 85, (.05, .42), 5)
    b0 = np.array(q)
    b1 = b0 - n * run * 2
    wall(tuple(b0), tuple(b1), h + rise, step=.03, sd=24, dust=.3, top=lambda u: h + rise * (1 - np.abs(u - run) / run) - .06)
    P2 = P.copy()
    P2[..., 0], P2[..., 1] = P[..., 0] - 2 * n[0] * (run * (1 - S) + over * (1 - S)), P[..., 1] - 2 * n[1] * (run * (1 - S) + over * (1 - S))
    mesh("roof", P2.reshape(-1, 3), K.grid_faces(nu, nv)[:, ::-1], wood("shingle", "#19130e", "#33281f", "#54483b", along=1))
    # chimney
    cx, cy, _ = at(4.4, 0, -2.6)
    block(cx - .5, cx + .5, cy - .5, cy + .5, h + 1.4, h + 4.0, 31, .03, soot=((.5, 2.6, 1.0),))
    lantern(at(7.0, 1.62, .30), 1.25, "wall", hook=.12)
    beam(at(7.0, 1.98, -.05), at(7.0, 1.98, .36), .05, .05, iron())
    tube([at(7.0, 1.72, .02), at(7.0, 1.80, .20), at(7.0, 1.96, .30)], .010, iron())
    return at


def rampart():
    """The wall towards the valley with its walk, the gatehouse and the stair."""
    oak = wood("oak", "#1a110a", "#38261a", "#5f4631", along=2)
    p, q = np.array((-4.4, 16.6)), np.array((12.4, 15.5))
    d = (q - p) / np.hypot(*(q - p))
    n = np.array((d[1], -d[0]))
    L = float(np.hypot(*(q - p)))
    at = lambda u, z, o=0.0: (p[0] + d[0] * u + n[0] * o, p[1] + d[1] * u + n[1] * o, z)  # noqa: E731
    walk = 3.05
    merl = lambda u: np.where(((u + .3) % 1.55) < .95, walk + 1.75, walk + .95)  # noqa: E731
    wall(tuple(p), tuple(q), walk + 1.9, step=.026, sd=41, top=merl, dust=.36)
    back = at(0, 0, -.5), at(L, 0, -.5)
    wall(back[0][:2], back[1][:2], walk + 1.9, step=.05, sd=43, top=merl)
    k = 0
    while k * 1.55 - .3 < L:  # the tops and cheeks of the merlons
        a, b = k * 1.55 - .3, k * 1.55 + .65
        for u0, u1, z in ((a, b, walk + 1.75), (b, b + .6, walk + .95)):
            c = [at(max(0, u0), z, .02), at(min(L, u1), z, .02), at(min(L, u1), z, -.52), at(max(0, u0), z, -.52)]
            mesh("cap", c, [(0, 1, 2, 3)], plain("capstone", "#6a645a", .9, vary=.35, scale=5, bump=.5, dist=.02), soft=False)
        for u in (a, b):
            if 0 < u < L:
                c = [at(u, walk + .95, .02), at(u, walk + .95, -.52), at(u, walk + 1.75, -.52), at(u, walk + 1.75, .02)]
                mesh("cheek", c, [(0, 1, 2, 3)], plain("capstone", "#6a645a", .9, vary=.35, scale=5, bump=.5, dist=.02), soft=False)
        k += 1
    # the walk: posts, brackets, boards, a rail
    for i in range(12):
        u = .55 + i * 1.46
        if .6 < u < 5.0 or u > L - .1: continue
        beam(at(u, -.1, 1.22), at(u, walk - .14, 1.18), .17, .17, oak)
        beam(at(u, walk - .10, -.02), at(u, walk - .12, 1.42), .15, .17, oak)
        beam(at(u, walk - .85, 1.18), at(u + .55, walk - .18, 1.18), .10, .10, oak)
        beam(at(u, walk - .85, 1.18), at(u - .55, walk - .18, 1.18), .10, .10, oak)
        beam(at(u, walk, 1.32), at(u, walk + .98, 1.34), .085, .085, oak)
    for a, b in ((4.95, L),):
        beam(at(a, walk - .20, 1.18), at(b, walk - .20, 1.18), .16, .18, oak, bow=-.02)
        for z in (walk + .52, walk + .95): beam(at(a, z, 1.34), at(b, z + .01, 1.33), .07, .06, oak)
        m = int((b - a) / .24)
        for i in range(m): plank(at(a + (i + .5) * (b - a) / m, walk + .02, -.02), at(a + (i + .5) * (b - a) / m, walk + .02 - K.R.uniform(0, .02), 1.38 + K.R.uniform(0, .10)), (b - a) / m - .015, .045, mat=oak)
    # the gatehouse
    gx0, gx1, gy = -3.55, .55, 15.35
    H = 5.05
    arch = (.75, 3.35, 0, 2.05, .85)
    wall((gx0, gy + .12), (gx1, gy - .12), H, step=.022, sd=51, course=(.20, .36), wide=(.30, .75), holes=(arch, (.80, .96, 3.75, 4.5), (3.12, 3.28, 3.75, 4.5)), soot=((.40, 2.9, .8), (3.70, 2.9, .8)))
    wall((gx1, gy - .12), (gx1 + .15, gy + 3.4), H, step=.03, sd=53)
    wall((gx0 - .15, gy + 3.4), (gx0, gy + .12), H, step=.03, sd=54)
    # the arch's own thickness
    r, cx = 1.3, gx0 + 2.05
    prof = [(cx - r, 0)] + [(cx - r * math.cos(t), 2.05 + r * .85 * math.sin(t)) for t in np.linspace(0, math.pi, 24)] + [(cx + r, 0)]
    V = [(x, gy + (.0 if s == 0 else .75), z) for s in (0, 1) for x, z in prof]
    m = len(prof)
    mesh("reveal", V, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], plain("capstone", "#6a645a", .9, vary=.35, scale=5, bump=.5, dist=.02))
    for i in range(9):  # the doors and their three beams
        x = cx - r + (i + .5) * 2 * r / 9
        top = 2.05 + r * .85 * math.sqrt(max(.02, 1 - ((x - cx) / r) ** 2))
        plank((x, gy + .62, .03), (x, gy + .62, top), 2 * r / 9 - .012, .07, up=(0, -1, 0), mat=wood("gateoak", "#140d08", "#2c1d13", "#4e3826", along=2))
    for z in (.62, 1.32, 2.0):
        beam((cx - r - .02, gy + .47, z), (cx + r + .02, gy + .47, z + K.R.uniform(-.03, .03)), .17, .15, oak)
        for s in (-1, 1): plank((cx + s * (r - .16), gy + .36, z - .14), (cx + s * (r - .16), gy + .36, z + .14), .06, .018, up=(0, -1, 0), mat=iron())
    for s in (-1, 1):
        for z in (.9, 1.7): plank((cx + s * .10, gy + .575, z), (cx + s * (r - .05), gy + .575, z), .08, .015, up=(0, -1, 0), mat=iron())
    # its roof
    ax, ay, az = (gx0 + gx1) / 2, gy + 1.7, H + 2.25
    e = .55
    c = [(gx0 - e, gy - e, H - .02), (gx1 + e, gy - e, H - .02), (gx1 + e, gy + 3.9, H - .02), (gx0 - e, gy + 3.9, H - .02)]
    tiles = wood("shingle", "#19130e", "#33281f", "#54483b", along=1)
    for i in range(4):
        a, b = np.array(c[i]), np.array(c[(i + 1) % 4])
        T, S = np.meshgrid(np.linspace(0, 1, 40), np.linspace(0, .985, 30))
        P = (1 - S)[..., None] * ((1 - T)[..., None] * a + T[..., None] * b) + S[..., None] * np.array((ax, ay, az))
        P[..., 2] += .03 * fbm(T * 5 + i, S * 4, 3, 9)
        mesh("roof", P.reshape(-1, 3), K.grid_faces(40, 30), tiles)
    beam((gx0 - e, gy - e, H - .10), (gx1 + e, gy - e, H - .10), .07, .14, oak)
    for i in range(9): beam((gx0 - e + .15 + i * (gx1 - gx0 + 2 * e - .3) / 8, gy + .1, H - .06), (gx0 - e + .15 + i * (gx1 - gx0 + 2 * e - .3) / 8, gy - e + .04, H - .13), .09, .11, oak)
    icicles((gx0 - e, gy - e, H - .17), (gx1 + e, gy - e, H - .17), 46, (.04, .34), 8)
    mesh("dark", [(gx0, gy + 1.2, 2.9), (gx1, gy + 1.2, 2.9), (gx1, gy + 1.2, H), (gx0, gy + 1.2, H)], [(0, 1, 2, 3)], plain("inside", "#0a0807", vary=.1, bump=0))
    tube([(ax, ay, az - .3), (ax, ay, az + 1.75)], .035, wood("pole", "#2a1d12", "#55402b", "#86704f", along=2), 10)
    lathe([(.02, 0), (.055, .03), (.055, .08), (.02, .11), (.01, .22), (0, .24)], iron(), (ax, ay, az + 1.75), n=14)
    nu, nv = 60, 26
    T, S = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
    P = np.stack([ax + .04 + 1.55 * T, ay - .10 * np.sin(T * 7.5) * T, az + 1.62 - .82 * S * (1 - .55 * T) - .22 * T - .10 * np.sin(T * 5.0 + 1) * T], -1)
    sheet(P, cloth("pennant", "#7d2a1e", "#4c1a14", through=.25, frost=0), group="flag")
    # torches either side of the gate
    for x in (gx0 + .42, gx1 - .42):
        tube([(x, gy - .02, 2.0), (x, gy - .20, 2.12), (x, gy - .30, 2.30)], .016, iron())
        lathe([(.018, 0), (.030, .30), (.055, .34), (.06, .44), (.05, .46), (0, .45)], plain("pitch", "#17120e", .8), (x, gy - .30, 2.12), n=18, tilt=(8, 0, 0))
        K.FLAMES.append({"group": "torch", "at": (x, gy - .36, 2.62), "size": .20, "kind": "torch"})
    # the stair up to the walk
    sx, sy = 9.9, 14.0
    for i in range(13):
        x = sx - 3.4 + i * .27
        z = .10 + i * (walk - .1) / 12.6
        block(x, x + .29, sy - .55, sy + .62, max(-.1, z - .30), z, 60 + i, .03, "flt")
    wall((sx - 3.4, sy - .52), (sx + .2, sy - .52), walk, step=.03, sd=77, top=lambda u: np.maximum(.02, (np.floor(u / .27) + 1) * (walk - .1) / 12.6 - .16))
    lantern((8.35, 14.05, walk + .28), 1.3, "wall", hook=.06)
    return at


def stores(shelves=True):
    """Canvas over a ridge pole, a lamp inside. The long side is towards the reader."""
    A, B = np.array((-6.55, 9.85)), np.array((-3.15, 8.15))
    d = (B - A) / np.hypot(*(B - A))
    n = np.array((d[1], -d[0]))
    L = float(np.hypot(*(B - A)))
    ridge, eave, half = 2.55, 1.35, 1.35
    at = lambda u, o, z: np.array((A[0] + d[0] * u + n[0] * o, A[1] + d[1] * u + n[1] * o, z))  # noqa: E731
    pole = wood("pole", "#2a1d12", "#55402b", "#86704f", along=2)
    linen = cloth("canvas", "#b3a17c", "#75623f", through=.40, seams=5, frost=.55)
    old = cloth("canvas2", "#a59370", "#675536", through=.40, seams=2, frost=.5)
    for u in (.06, L - .06):
        for s in (-1, 1): log(at(u, s * .95, -.05), at(u, -s * .10, ridge + .18), .034, cut=False)
    log(at(-.22, 0, ridge), at(L + .30, 0, ridge + .03), .038, cut=False)
    nu, nv = 104, 66
    for s in (1, -1):
        U, S = np.meshgrid(np.linspace(-.05, L + .10, nu), np.linspace(0, 1, nv))
        cut = .56  # share of the cloth that is roof
        roof = np.clip(S / cut, 0, 1)
        down = np.clip((S - cut) / (1 - cut), 0, 1)
        P = np.zeros((nv, nu, 3))
        o = half * roof + .16 * down
        z = ridge + .045 - (ridge - eave) * roof - (eave - .02) * down
        P[..., 0], P[..., 1], P[..., 2] = A[0] + d[0] * U + s * n[0] * o, A[1] + d[1] * U + s * n[1] * o, z
        pins = np.zeros((nv, nu), bool)
        pins[0] = True
        row = int(round(cut * (nv - 1)))
        ties = [int(round(t * (nu - 1))) for t in (0, .24, .49, .74, 1)]
        for c in ties:
            pins[row, c] = True
        for c in range(0, nu, 13): pins[-1, c] = True
        pins[row:, -1] = True
        P = hang(P, pins, 620, 1.035, (s * n[0] * 1.6, s * n[1] * 1.6, 0), gust=2.2, sd=5 + s)
        sheet(P, linen if s > 0 else old, group="canvas" if s > 0 else "canvasback")
        for c in ties:
            a = P[row, c]
            out = a + np.array((n[0] * s * 1.15, n[1] * s * 1.15, 0))
            out[2] = .06
            rope(a, out, .008, .02)
            beam(out + np.array((-n[0] * s * .05, -n[1] * s * .05, -.12)), out + np.array((n[0] * s * .05, n[1] * s * .05, .12)), .035, .03, pole)
    # the end towards the fire: one half closed, the other tied back
    for s in (1, -1):
        nu2, nv2 = 34, 60
        T, S = np.meshgrid(np.linspace(0, 1, nu2), np.linspace(0, 1, nv2))
        P = np.zeros((nv2, nu2, 3))
        width = half * (1.0 if s > 0 else 1.02)
        flare = .16 * np.clip((S - .5) / .5, 0, 1) if s > 0 else 0
        zt = ridge + .02 - (ridge - eave) * T
        o = s * (width + flare) * T
        z = zt * (1 - S) + .03 * S
        base = at(L + .06, 0, 0)
        P[..., 0], P[..., 1], P[..., 2] = base[0] + n[0] * o, base[1] + n[1] * o, z
        pins = np.zeros((nv2, nu2), bool)
        pins[0] = True
        pins[:, -1] = True
        if s < 0:
            tie = int(nv2 * .55)
            keep = np.clip(1 - np.abs(np.linspace(0, 1, nv2) - .55) / .55, 0, 1)[:, None] ** .8
            target = at(L + .04, s * (width - .12), 0)
            for j in range(nv2):
                k = keep[j] * .93
                if j == 0: k = 0
                P[j, :, 0] = P[j, :, 0] * (1 - k) + (target[0] + .05 * np.sin(np.arange(nu2) * 1.3) * n[0] + .05 * np.cos(np.arange(nu2) * 1.3) * d[0]) * k
                P[j, :, 1] = P[j, :, 1] * (1 - k) + (target[1] + .05 * np.sin(np.arange(nu2) * 1.3) * n[1] + .05 * np.cos(np.arange(nu2) * 1.3) * d[1]) * k
            pins[tie] = True
            P = hang(P, pins, 260, 1.0)
        else:
            pins[-1, ::6] = True
            P = hang(P, pins, 420, 1.03, (d[0] * 1.2, d[1] * 1.2, 0), gust=2, sd=8)
        sheet(P, old, group="canvasend")
    # inside: a counter, shelves, sacks, the lamp
    wd = wood("board", "#22170e", "#493320", "#775839", along=2)
    for u, o in ((L - .75, .55), (L - .75, -.95)): barrel(at(u, o, 0), .80, .27)
    for k in range(3): plank(at(L - .95 + k * .19, .92, .83), at(L - .95 + k * .19, -1.18, .83), .18, .035, mat=wd)
    if not shelves:  # on the march everything stays in its crates
        for u, o, z, s_ in ((.7, -.95, 0, (.62, .46, .42)), (1.35, -1.0, 0, (.58, .44, .42)), (.95, -.95, .43, (.60, .44, .38)), (2.0, -.95, 0, (.60, .44, .42))):
            q = at(u, o, z)
            crate(tuple(q), s_, .5)
    for z in (.95, 1.45) if shelves else ():
        plank(at(.35, -.95, z), at(2.4, -.95, z), .30, .03, mat=wd)
    for u in (.38, 1.4, 2.38) if shelves else (): beam(at(u, -.95, 0), at(u, -.95, 1.65), .05, .05, wd)
    for u, z, r_ in () if not shelves else ((.6, .97, .08), (.85, .97, .06), (1.1, .97, .09), (1.7, .97, .07), (2.0, .97, .09), (.7, 1.47, .07), (1.2, 1.47, .08), (1.9, 1.47, .06), (2.2, 1.47, .08)):
        lathe([(0, 0), (r_ * .8, 0), (r_, r_ * .5), (r_ * .9, r_ * 1.8), (r_ * .5, r_ * 2.2), (r_ * .55, r_ * 2.5), (0, r_ * 2.5)], plain("crock", "#6b5a48", .45, vary=.4), at(u, -.95, z), n=26)
    for u, o in ((1.3, -.70), (1.75, -.62), (2.3, -.55)): sack(at(u, o, 0), rot=u * 3)
    # someone stands between the lamp and the canvas, in one line with the reader's eye, so that the shadow keeps a person's shape
    who = at(2.0, .70, 0)
    eye = np.array(CAM["at"])
    line = (who - eye) * (1, 1, 0)
    line /= np.linalg.norm(line)
    lamp = who + line * 1.95
    lamp[2] = 1.07
    barrel((lamp[0], lamp[1], 0), .80, .24)
    crate((lamp[0], lamp[1], .80), (.30, .28, .13), .3)
    lantern((lamp[0], lamp[1], .945), 1.35, "tent")
    K.INSIDE = {"lamp": tuple(lamp), "who": tuple(who), "facing": (-float(line[1]) * -1, float(line[0]) * -1)}
    return at


HEAPS = {  # what burns, by the work done today: bearing, length, thickness, how high it leans
    "logs1": ((20, .60, .040, .10), (215, .56, .038, .09)),
    "logs2": ((20, .74, .052, .22), (150, .74, .052, .20), (290, .66, .046, .22)),
    "": ((20, .74, .052, .26), (95, .70, .048, .30), (150, .78, .056, .24), (215, .68, .045, .28), (290, .76, .055, .25), (330, .60, .040, .33)),
    "logs3": ((12, .86, .062, .34), (48, .78, .052, .44), (95, .84, .058, .40), (128, .76, .052, .47), (160, .88, .064, .33), (200, .82, .056, .42), (232, .78, .052, .46), (268, .86, .060, .36), (300, .80, .054, .43), (335, .78, .050, .48)),
}


def fire(variant=""):
    x, y = FIRE
    K.seed(5)
    heap = HEAPS.get(variant, HEAPS[""])
    soot = plain("sootstone", "#3b3733", .9, vary=.45, scale=7, bump=.5, dist=.02)
    for i in range(13):
        a = i / 13 * 2 * math.pi + K.R.uniform(-.08, .08)
        s = K.R.uniform(.105, .165)
        lump((x + .56 * math.cos(a), y + .56 * math.sin(a), -.06), (s, s * K.R.uniform(.75, 1), s * K.R.uniform(.6, .85)), soot, .17, rot=(0, 0, K.R.uniform(0, 360)), flat=.4, freq=1.5, sub=5)
    # ash and embers: a shallow heap
    n = 90
    U, V = np.meshgrid(np.linspace(-.46, .46, n), np.linspace(-.46, .46, n))
    r = np.hypot(U, V)
    Z = -.12 + .10 * np.clip(1 - (r / .46) ** 2, 0, 1) + .022 * fbm(U * 14, V * 14, 4, 3) + .012 * fbm(U * 40, V * 40, 3, 4)
    glow = np.clip(smooth(.40, .05, r) * (.75 + 1.1 * fbm(U * 18, V * 18, 4, 6)), 0, 1)
    ash = np.array(K.hexc("#6d675f")) * (.6 + .5 * fbm(U * 9, V * 9, 4, 5))[..., None] * (1 - .75 * glow[..., None])
    K.mesh("ash", np.stack([x + U, y + V, Z], -1).reshape(-1, 3), K.grid_faces(n, n, (r[:-1, :-1] < .46)), K.painted("ash", grain=150, bump=.5), np.clip(ash, .004, 1).reshape(-1, 3), group="embers")
    with made() as it:
        for a, l_, r_, h in heap:
            t = math.radians(a)
            log((x + .36 * math.cos(t), y + .36 * math.sin(t), -.08), (x - .10 * math.cos(t), y - .10 * math.sin(t), h), r_, bark="#1c1613", group="charlog", sawn="#2c221a")
        if variant != "logs1":
            log((x - .42, y - .16, .02), (x + .40, y - .20, .03), .066, bark="#211a15", group="charlog", sawn="#2c221a")
        log((x - .30, y + .20, .02), (x + .38, y + .16, .04), .060, bark="#1d1713", group="charlog", sawn="#2c221a")
        if variant == "logs3":
            log((x - .38, y - .30, .09), (x + .30, y - .02, .13), .062, bark="#2a211a", group="charlog", sawn="#2c221a")
            log((x - .26, y + .04, .12), (x + .40, y - .28, .10), .058, bark="#241c16", group="charlog", sawn="#2c221a")
    # three poles, a chain, the kettle
    I = iron()
    top = (x + .02, y + .05, 1.62)
    for a in (200, 330, 85):
        t = math.radians(a)
        tube([(x + .86 * math.cos(t), y + .74 * math.sin(t), -.10), (top[0] - .05 * math.cos(t), top[1] - .05 * math.sin(t), top[2] + .10)], .017, I, 10)
    lathe([(.05, -.03), (.058, 0), (.05, .03)], I, top, n=20)
    z = top[2] - .02
    k = 0
    while z > .98:
        turn(tube_ring(.017, .0042, I), (top[0], top[1], z), (90, 0, 90 * (k % 2)))
        z -= .030
        k += 1
    kettle((top[0], top[1], .66))
    K.LIGHTS["fire"] = [(x - .14, y - .06, .34), (x + .15, y + .02, .36), (x + .01, y + .05, .66)]


def tube_ring(r, w, mat, sq=1.55, n=14):
    pts = [(r * math.cos(a), r * sq * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, n + 1)]
    return [tube(pts, w, mat, 6)]


def kettle(at, s=1.0):
    I = plain("blackiron", "#1b1917", .55, .55, vary=.4, scale=20, bump=.3, dist=.003)
    with made() as it:
        lathe([(0, 0), (.10, 0), (.16, .015), (.205, .07), (.21, .13), (.19, .19), (.165, .225), (.170, .24), (.178, .245), (.172, .252), (.158, .245), (0, .244)], I, n=48)
        lathe([(.160, .246), (.150, .262), (.08, .285), (.02, .290), (.018, .300), (.028, .312), (.02, .322), (0, .322)], I, n=40)
        tube([(-.185, 0, .21), (-.20, 0, .30), (-.13, 0, .40), (0, 0, .435), (.13, 0, .40), (.20, 0, .30), (.185, 0, .21)], .0085, I, 8)
    return turn(it, at, (0, 0, 25), s)


def boots(at, rot=0.0):
    """A pair, put to dry: the foot from heel to toe in slices, the shaft soft and a little fallen in."""
    L = plain("leather", "#33241a", .58, vary=.55, scale=11, bump=.45, dist=.006)
    S = plain("sole", "#14100d", .9, vary=.3, scale=20)

    def swept(ys, ws, zs, z0, mat, cx, n=28):
        V = []
        for y, w, z in zip(ys, ws, zs):
            for i in range(n):
                t = 2 * math.pi * i / n
                c, d = math.cos(t), math.sin(t)
                px = cx(y) + w * math.copysign(abs(c) ** .75, c)
                pz = z0 + (z - z0) * (.5 + .5 * math.copysign(abs(d) ** (.62 if d > 0 else .35), d))
                V.append((px, y, pz))
        m = len(ys)
        F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)]
        for j in (0, m - 1):  # closed at the heel and the toe
            F += [(j * n + i, j * n + (i + 1) % n, j * n + n - 2 - i, j * n + (n - 1 - i) % n) for i in range(n // 2 - 1)]
        o = mesh("boot", V, F, mat)
        for q in o.data.polygons:
            q.use_smooth = True
        return o
    with made() as it:
        for sx, turn_, lean, side in ((-.085, 8, .02, 1), (.095, -14, -.05, -1)):
            ys = np.array((.078, .070, .045, .010, -.030, -.075, -.120, -.160, -.190, -.208, -.214))
            ws = np.array((.012, .030, .039, .040, .037, .041, .047, .046, .036, .020, .006))
            zs = np.array((.070, .115, .135, .135, .118, .092, .078, .070, .062, .050, .040))
            bend = lambda y, k=side: k * .012 * (max(0, -y) / .2) ** 1.4  # noqa: E731
            with made() as one:
                swept(ys, ws, zs, .016, L, bend)
                swept(ys * 1.03 - .001, ws * 1.12 + .002, np.full(11, .020), .0, S, bend)
                K.beam((bend(.05), .078, .004), (bend(.05), .018, .004), .070, .022, S)
                n = 30
                V = []
                hs = np.linspace(.085, .345, 16)
                for h in hs:
                    u = (h - .085) / .26
                    r_ = .046 + .012 * u + .004 * math.sin(u * 9 + side)
                    for i in range(n):
                        t = 2 * math.pi * i / n
                        w = 1 + .05 * math.sin(3 * t + 14 * u + side) * (1 - u * .4)
                        V.append((r_ * .92 * w * math.cos(t) + .018 * side * u ** 2, .022 + r_ * 1.08 * w * math.sin(t) + .012 * u, h - .014 * math.sin(t) * u))
                m = len(hs)
                o = mesh("boot", V, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)], L)
                for q in o.data.polygons:
                    q.use_smooth = True
                k_ = o.modifiers.new("t", "SOLIDIFY")
                k_.thickness = .005
            turn(one, (sx, lean, 0), (0, 0, turn_))
    return turn(it, at, (0, 0, rot))


def today(variant):
    """Small things that lie differently from one day to the next. The crate by the fire is where hands put them down."""
    x, y = FIRE
    cx, cy, top = x + 1.72, y - .35, .425
    K.seed(31)
    if variant == "day1":  # two have been playing cards
        ivory = plain("card", "#b9ab8c", .7, vary=.25, scale=30, bump=.1)
        for i, (u, v, a) in enumerate(((-.20, -.02, 20), (-.14, .03, 42), (-.17, -.08, -12), (.02, .05, 5), (.05, .055, 15), (.035, .05, 28))):
            c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            w, h, z = .032, .046, top + .002 + i * .0012
            mesh("card", [(cx + u + c * p - s_ * q, cy + v + s_ * p + c * q, z) for p, q in ((-w, -h), (w, -h), (w, h), (-w, h))], [(0, 1, 2, 3)], ivory)
        plank((cx + .16, cy - .06, top + .010), (cx + .16, cy + .035, top + .010), .062, .020, mat=ivory)
        cup((cx + .20, cy + .10, top), rot=2.0)
        cup((cx - .24, cy + .11, top), rot=.3)
    elif variant == "day2":  # somebody carves
        wood_ = wood("fresh", "#8a6b45", "#b08e60", "#cdae80", along=2)
        lathe([(0, 0), (.020, .004), (.028, .02), (.020, .036), (.0, .04)], wood_, (cx - .06, cy - .02, top + .004), n=18)
        plank((cx - .04, cy - .02, top + .014), (cx + .15, cy + .03, top + .014), .016, .012, mat=wood_)
        plank((cx + .02, cy - .11, top + .008), (cx + .12, cy - .085, top + .008), .020, .003, mat=iron())
        plank((cx + .12, cy - .085, top + .010), (cx + .20, cy - .065, top + .010), .022, .018, mat=wood("oak", "#1a110a", "#38261a", "#5f4631", along=2))
        for i in range(34):
            a, r_ = K.R.uniform(0, 6.283), abs(K.R.gauss(0, .13))
            px, py = cx - .02 + r_ * math.cos(a), cy - .02 + r_ * .6 * math.sin(a)
            tube([(px + .010 * math.cos(t) * (1 + t * .1), py + .004 * t, top + .010 + .008 * math.sin(t)) for t in np.linspace(0, 4.2, 7)], .0022, wood_, 5)
        cup((cx + .22, cy + .11, top), rot=1.2)
    elif variant == "day3":  # wet boots, and a bowl scraped clean
        boots((x + .98, y - .34, .01), 24)
        bowl((cx - .10, cy + .02, top), fill=None)
        bowl((cx + .13, cy - .04, top), fill=None)
    elif variant == "day4":  # a book, face down, so as not to lose the page
        paper, red = plain("paper", "#b8a888", .85, vary=.2, scale=25), plain("binding", "#4a1f1a", .7, vary=.4, scale=12, bump=.2)
        for s_ in (-1, 1):
            plank((cx - .05 + s_ * .004, cy - .09, top + .046), (cx - .05 + s_ * .004, cy + .09, top + .046), .006, .004, mat=red)
            plank((cx - .05 + s_ * .058, cy - .09, top + .024), (cx - .05 + s_ * .058, cy + .09, top + .024), .118, .008, up=(s_ * .36, 0, .93), mat=red)
            plank((cx - .05 + s_ * .055, cy - .084, top + .017), (cx - .05 + s_ * .055, cy + .084, top + .017), .106, .008, up=(s_ * .36, 0, .93), mat=paper)
        cup((cx + .19, cy + .06, top), rot=.8)


def bought(what):
    """Things from Dagmar's stall, where they belong. They lie at the same spots wherever the camp is."""
    K.seed(33)
    if what == "boots":  # two good pairs, at the mouth of the canvas
        boots((-2.02, 7.02, .012), 28)
        boots((-1.60, 7.24, .012), 6)
    elif what == "baskets":  # set down by the end of the far log, the yoke leant on it
        straw = plain("wicker", "#7a5c36", .9, vary=.5, scale=70, bump=1.0, dist=.004)
        for px, py in ((-1.06, 7.64), (-.80, 7.18)):
            n, m = 60, 26
            A, S = np.meshgrid(np.linspace(0, 2 * np.pi, n), np.linspace(0, 1, m))
            r_ = .145 + .055 * S + .007 * np.sin(A * 15 + np.pi * np.floor(S * 13)) - .012 * smooth(.9, 1, S)
            mesh("basket", np.stack([px + r_ * np.cos(A), py + r_ * np.sin(A), .015 + .27 * S], -1).reshape(-1, 3), K.grid_faces(n, m), straw)
            tube([(px + .20 * math.cos(t), py + .20 * math.sin(t), .285) for t in np.linspace(0, 6.283, 30)], .012, straw, 8)
            mesh("floor_of_it", [(px + .15 * math.cos(t), py + .15 * math.sin(t), .10) for t in np.linspace(0, 6.283, 20, endpoint=False)], [tuple(range(20))], plain("inside", "#0a0807", vary=.1, bump=0))
            for s_ in (-1, 1): rope((px + s_ * .19, py, .285), (px + s_ * .02, py - .16, .20), .005, .03)  # its cords let go
        tube([(-1.30, 7.02, .035), (-1.06, 7.20, .19), (-.84, 7.38, .33), (-.62, 7.54, .43), (-.46, 7.66, .475)], .022, wood("haft", "#4a3018", "#85602f", "#b48c50", along=0), 12)
    elif what == "pot":  # by the fire's edge, a lid on it
        warm_pot((FIRE[0] + .96, FIRE[1] - .44, .015))
    elif what == "whetstone":  # on the block, a wet mark round it
        stone = plain("whet", "#565c60", .55, vary=.35, scale=60, bump=.25, dist=.001)
        beam((-2.735, 5.175, .462), (-2.555, 5.215, .466), .062, .046, stone, rough=.001)
        lathe([(0, 0), (.030, 0), (.034, .004), (.034, .040), (.030, .042), (.028, .006), (0, .006)], iron("tin", "#5b5a56", "#6b5138", .45), (-2.835, 5.215, .438), n=26)


def warm_pot(at, s=1.0):
    """Clay, black from below, a lid and a cloth over the lid."""
    C, S_ = plain("potclay", "#6a4a34", .6, vary=.45, scale=9, bump=.25), plain("potsoot", "#15110e", .9, vary=.3)
    with K.made() as it:
        lathe([(0, 0), (.085, 0), (.118, .035)], S_, n=40)
        lathe([(.118, .035), (.138, .085), (.136, .130), (.108, .172), (.112, .186), (.100, .186), (.096, .170)], C, n=44)
        lathe([(.118, .186), (.112, .198), (.060, .212), (.016, .216), (.018, .236), (.010, .244), (0, .244)], C, n=40)
        for s_ in (-1, 1): tube([(s_ * .128, 0, .142), (s_ * .160, 0, .150), (s_ * .160, 0, .112), (s_ * .136, 0, .100)], .010, C, 10)
    K.turn(it, at, (0, 0, 20), s)


def seats(deep=False, variant=""):
    x, y = FIRE
    K.seed(8)
    log((x - 2.35, y - .30, .17), (x - 1.02, y + 1.18, .18), .185, group="seat")
    log((x + .05, y + 1.75, .17), (x + 1.75, y + 1.42, .18), .175, group="seat")
    crate((x + 1.72, y - .35, 0), (.60, .42, .40), .5)
    if variant.startswith("day"):
        today(variant)
    else:
        bowl((x + 1.62, y - .32, .425))
    if deep:  # whoever sat here has taken them inside
        return
    # a blanket thrown over the near log
    n1, n2 = 74, 88
    a, b = np.array((x - 2.12, y - .04)), np.array((x - 1.50, y + .65))
    d = (b - a) / np.hypot(*(b - a))
    o = np.array((d[1], -d[0]))
    T, S = np.meshgrid(np.linspace(0, .86, n1), np.linspace(-.50, .66, n2))
    P = np.stack([a[0] + d[0] * T + o[0] * S, a[1] + d[1] * T + o[1] * S, .60 + .05 * fbm(T * 4, S * 2, 3, 5) + .035 * np.sin(T * 21 + 2 * fbm(T * 3, S * 2, 2, 8))], -1)
    ax0 = np.array((x - 2.35, y - .30, .17))
    ax1 = np.array((x - 1.02, y + 1.18, .18))
    dv = (ax1 - ax0) / np.linalg.norm(ax1 - ax0)

    def push(P):
        rel = P - ax0
        t = rel @ dv
        c = ax0 + t[..., None] * dv
        r = P - c
        m = np.linalg.norm(r, axis=-1)
        k = np.maximum(m, .212) / (m + 1e-9)
        return c + r * k[..., None]
    P = hang(P, np.zeros(P.shape[:2], bool), 520, 1.0, floor=.03, push=push, stiff=.06)
    blanket(P, cloth("wool", "#6d3a30", "#46231d", through=0, stripe="#a99a80"), .014)
    cup((x - 1.27, y + .90, .362), rot=1.0)
    # boots drying, a poker, split wood
    lathe([(0, 0), (.13, 0), (.14, .03), (.145, .20), (.15, .22), (.14, .22), (.132, .03), (0, .02)], wood("pail", "#22170e", "#4a3421", "#74573a", along=2), (x + 2.35, y + .62, 0), n=26)
    for i in range(11):
        a_ = K.R.uniform(-.25, .25)
        px, py = x - .75 + K.R.uniform(-.16, .16), y + 1.95 + K.R.uniform(-.14, .14)
        split_log((px - .22, py + a_ * .3, .05 + .085 * (i // 4)), (px + .22, py - a_ * .3, .05 + .085 * (i // 4)), .075)


def well():
    x, y = 6.0, 9.9
    r0, r1 = .62, .88
    K.seed(12)
    K.round_wall(x, y, r1, .80, sd=17, inner=r0)
    mesh("water", [(x + r0 * math.cos(a), y + r0 * math.sin(a), .30) for a in np.linspace(0, 6.283, 40, endpoint=False)] + [(x, y, .30)], [(i, (i + 1) % 40, 40) for i in range(40)], plain("blackwater", "#020304", .04, vary=0, bump=0), group="water")
    oak = wood("oak", "#1a110a", "#38261a", "#5f4631", along=2)
    for s in (-1, 1): beam((x + s * .78, y, .4), (x + s * .80, y, 2.05), .13, .13, oak)
    log((x - .95, y, 1.40), (x + .95, y, 1.40), .085, cut=True)
    for k in range(14): turn(tube_ring(.095, .011, plain("hemp", "#6d5a3c", .95, vary=.35, scale=90, bump=.8), 1.0), (x - .16 + k * .024, y, 1.40), (0, 90, 0))
    rope((x + .10, y - .095, 1.40), (x + .10, y - .095, .93), .011, 0)
    tube([(x + .95, y, 1.40), (x + 1.10, y, 1.40), (x + 1.10, y, 1.12), (x + 1.28, y, 1.12)], .014, iron())
    bucket((x + .10, y - .09, .62))
    # a little roof
    rx, ry, h0, h1 = 1.15, .78, 1.98, 2.55
    for s in (-1, 1):
        for k in range(8): plank((x - rx + (k + .5) * 2 * rx / 8, y + s * ry, h0 - .02), (x - rx + (k + .5) * 2 * rx / 8, y - s * .03, h1), 2 * rx / 8 - .01, .03, up=(0, s * .6, .8), mat=oak)
        beam((x + s * .80, y - ry * .92, h0), (x + s * .80, y, h1 - .05), .07, .08, oak)
        beam((x + s * .80, y + ry * .92, h0), (x + s * .80, y, h1 - .05), .07, .08, oak)
    icicles((x - rx, y - ry, h0 - .03), (x + rx, y - ry, h0 - .03), 26, (.04, .22), 4)


def bucket(at, s=1.0):
    w = wood("pail", "#22170e", "#4a3421", "#74573a", along=2)
    with made() as it:
        lathe([(0, 0), (.115, 0), (.12, .01), (.145, .24), (.148, .25), (.138, .25), (.112, .02), (0, .02)], w, n=30)
        for z, r in ((.05, .127), (.19, .143)): lathe([(r, z), (r + .004, z), (r + .004, z + .025), (r, z + .025)], iron(), n=30)
        tube([(-.146, 0, .235), (-.13, 0, .36), (0, 0, .42), (.13, 0, .36), (.146, 0, .235)], .006, iron(), 6)
    return turn(it, at, scale=s)


def loaded():
    """The sledge on the right, loaded and lashed."""
    def load():
        sack((-.45, .02, .30), (.24, .19, .20), .4)
        sack((-.02, -.06, .30), (.25, .19, .22), 1.7)
        crate((.38, .02, .30), (.46, .44, .30), .05)
        sack((-.24, .02, .56), (.22, .18, .16), 2.4, tie=False)
        for x in (-.42, .02, .40): rope((x, -.30, .28), (x + .03, .30, .28), .009, -.38)
    sledge((4.35, 5.35, .0), rot=2.05, load=load)


def block_and_axe(deep=False):
    cx, cy = -2.75, 5.35
    log((cx, cy, -.05), (cx + .01, cy, .42), .23)
    turn(axe(), (cx - .02, cy - .02, .42), (0, 0, -18))
    for i in range(0 if deep else 15):
        a, r = K.R.uniform(0, 6.283), K.R.uniform(.35, .95)
        px, py, t = cx + r * math.cos(a) * 1.2, cy + r * math.sin(a) * .7, K.R.uniform(0, 3.14)
        split_log((px - .2 * math.cos(t), py - .2 * math.sin(t), .03), (px + .2 * math.cos(t), py + .2 * math.sin(t), .05), .075)


def foreground(deep=False, variant=""):
    K.seed(21)
    if variant != "out1": loaded()  # when a pair is on the road, so is the sledge
    block_and_axe(deep)
    # the woodpile, dry under the walk
    for row in range(9):
        for k in range(17 - row // 3):
            px = 2.75 + k * .15 + (row % 2) * .07 + K.R.uniform(-.02, .02)
            split_log((px, 14.55, .07 + row * .122), (px + K.R.uniform(-.02, .02), 14.95, .07 + row * .122), .078)
    for x in (2.62, 5.42): beam((x, 14.7, 0), (x, 14.7, 1.35), .07, .07)
    # barrels and crates by the hall and the well
    barrel((1.05, 14.6, 0))
    barrel((1.72, 14.85, 0))
    crate((1.40, 13.95, 0), (.7, .5, .45), .3)
    crate((7.6, 8.4, 0), (.75, .55, .5), -.35)
    crate((7.5, 8.45, .52), (.55, .42, .36), .2)
    barrel((8.35, 8.9, 0))
    spears((7.15, 12.9), 7)
    a, b = np.array((3.35, 14.2, 2.18)), np.array((5.20, 9.95, 1.98))
    rope(a, b, .008, .10)
    for t0, wide, high, mt in ((.30, .40, .62, cloth("shirt", "#9c9484", "#6f675a", through=.2)), (.52, .10, .70, cloth("wrap", "#8b806c", "#5d5444", through=.2)), (.60, .10, .58, cloth("wrap", "#8b806c", "#5d5444", through=.2)), (.74, .34, .46, cloth("wool2", "#46505a", "#2d343b", through=.05)))[:0 if deep else 4]:
        d = (b - a) / np.linalg.norm(b - a)
        nu, nv = 28, 40
        T, S = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
        c = a + (b - a) * t0
        o = np.array((-d[1], d[0]))
        fold = .035 * np.sin(T * 9 + t0 * 20) * (.3 + S) + .02 * fbm(T * 3, S * 2, 3, int(t0 * 100))
        P = np.stack([c[0] + d[0] * wide * T + o[0] * fold, c[1] + d[1] * wide * T + o[1] * fold, c[2] + d[2] * wide * T - .40 * t0 * (1 - t0) - high * S * (1 + .06 * np.sin(T * 6))], -1)
        sheet(P, mt, group="washing")
    # a post with a lantern at the near right
    px, py = 6.15, 6.7
    beam((px, py, -.2), (px + .02, py, 2.35), .13, .13, wood("oak", "#1a110a", "#38261a", "#5f4631", along=2))
    beam((px + .02, py, 2.18), (px - .62, py - .05, 2.22), .08, .08, wood("oak", "#1a110a", "#38261a", "#5f4631", along=2))
    beam((px + .02, py, 1.80), (px - .38, py - .03, 2.18), .06, .06, wood("oak", "#1a110a", "#38261a", "#5f4631", along=2))
    lantern((px - .52, py - .05, 1.78), 1.45, "post", hook=.13)


def axe():
    """Left standing in the block: the edge sunk, the haft slanting up."""
    I = plain("axehead", "#5d5d60", .38, .85, vary=.35, scale=30, bump=.2, dist=.002)
    with made() as it:
        prof = [(-.058, -.075), (-.02, -.082), (.02, -.082), (.062, -.072), (.040, -.01), (.030, .035), (.034, .085), (-.034, .085), (-.030, .035), (-.036, -.01)]
        thick = [.0015, .0015, .0015, .0015, .011, .014, .017, .017, .014, .011]
        V = [(x, s * w, z) for s in (-1, 1) for (x, z), w in zip(prof, thick)]
        n = len(prof)
        me = K.bpy.data.meshes.new("axehead")
        me.from_pydata(V, [], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)])
        me.materials.append(I)
        o = K.put(K.bpy.data.objects.new("axehead", me))
        o.modifiers.new("b", "BEVEL").width = .002
        tube([(-.04, 0, .058), (.12, 0, .060), (.36, 0, .052), (.58, 0, .056), (.70, 0, .040)], .0155, wood("haft", "#4a3018", "#85602f", "#b48c50", along=0), 12)
    turn(it, (0, 0, .045), (0, -27, 0))
    return it


def spears(at, n):
    m = wood("haft", "#4a3018", "#85602f", "#b48c50", along=2)
    steel = plain("steel", "#8b8d90", .3, 1.0, vary=.2, scale=30, bump=.1, dist=.002)
    x, y = at
    for s in (-1, 1): beam((x + s * .75, y, 0), (x + s * .75, y, 1.25), .08, .08)
    beam((x - .85, y, 1.12), (x + .85, y, 1.12), .07, .07)
    for i in range(n):
        px = x - .6 + i * 1.2 / (n - 1) + K.R.uniform(-.05, .05)
        a, b = Vector((px + K.R.uniform(-.06, .06), y - .42, 0)), Vector((px, y - .04, 2.02 + K.R.uniform(-.12, .1)))
        tube([a, b], .015, m, 8)
        d = (b - a).normalized()
        with made() as it:
            lathe([(.014, 0), (.018, .02), (.012, .08), (.034, .14), (.024, .24), (.001, .34)], steel, n=4, soft=False)
        q = Vector((0, 0, 1)).rotation_difference(d)
        for o in it: o.matrix_world = K.Matrix.Translation(b) @ q.to_matrix().to_4x4() @ o.matrix_world


def infirmary():
    """The small house on the right, one narrow window lit."""
    p, q, h = (8.9, 12.6), (10.6, 5.6), 2.75
    wall(p, q, h, step=.02, sd=81, dust=.34, holes=((3.0, 3.42, 1.05, 1.95),))
    d = np.array(q) - np.array(p)
    L = np.hypot(*d)
    d = d / L
    n = np.array((d[1], -d[0]))
    at = lambda u, z, o=0.0: (p[0] + d[0] * u + n[0] * o, p[1] + d[1] * u + n[1] * o, z)  # noqa: E731
    oak = wood("oak", "#1a110a", "#38261a", "#5f4631", along=2)
    mesh("pane", [at(3.0, 1.05, -.10), at(3.42, 1.05, -.10), at(3.42, 1.95, -.10), at(3.0, 1.95, -.10)], [(0, 1, 2, 3)], plain("horn", "#8a6b3c", .35, vary=.5, scale=14, bump=.1), uv=np.array(((0, 0), (1, 0), (1, 1), (0, 1))), soft=False, group="window")
    for u in (3.0, 3.42): beam(at(u, 1.0, 0), at(u, 2.0, 0), .08, .14, oak)
    for z in (1.02, 2.0): beam(at(2.88, z, .01), at(3.54, z, .01), .10, .17, oak)
    beam(at(3.21, 1.05, -.07), at(3.21, 1.95, -.07), .03, .03, oak)
    over, rise, run = .55, 2.2, 3.0
    e0, e1 = at(-.4, h - .06, over), at(L + .4, h - .06, over)
    r0, r1 = at(-.4, h + rise, -run), at(L + .4, h + rise, -run)
    T, S = np.meshgrid(np.linspace(0, 1, 70), np.linspace(0, 1, 30))
    P = (1 - S)[..., None] * ((1 - T)[..., None] * np.array(e0) + T[..., None] * np.array(e1)) + S[..., None] * ((1 - T)[..., None] * np.array(r0) + T[..., None] * np.array(r1))
    P[..., 2] += .04 * fbm(T * 6, S * 3, 3, 15)
    mesh("roof", P.reshape(-1, 3), K.grid_faces(70, 30)[:, ::-1], wood("shingle", "#19130e", "#33281f", "#54483b", along=1))
    for k in range(13): beam(at(-.2 + k * (L + .4) / 12, h, -.2), at(-.2 + k * (L + .4) / 12, h - .14, over - .04), .09, .11, oak)
    beam(at(-.4, h - .12, over), at(L + .4, h - .12, over), .05, .13, oak)
    icicles(at(-.4, h - .19, over), at(L + .4, h - .19, over), 60, (.05, .36), 14)


def beyond(near=True):
    """What is outside: the hill falling away, firs, the ridge across the valley with its rows of fires."""
    n, m = 1100, 520
    X, Y = np.meshgrid(np.linspace(-1150, 1150, n), np.linspace(260, 1500, m))
    base = -70 + 300 * smooth(300, 880, Y + 130 * fbm(X * .0022, Y * .001, 3, 3)) * (1 + .30 * fbm(X * .0030 + 4, Y * .0012, 4, 7)) + 95 * smooth(900, 1450, Y) * (1 + .7 * fbm(X * .004, Y * .002, 4, 9))
    Z = base + 14 * fbm(X * .012, Y * .012, 6, 11)
    trees = np.clip(smooth(-.05, .25, fbm(X * .010, Y * .010, 5, 21)) * smooth(900, 700, Y), 0, 1)
    fine = smooth(.30, .75, .5 + .9 * fbm(X * .16, Y * .07, 3, 23))
    k = (trees * .45)[..., None]
    col = K.SNOW * .92 * (1 - k) + np.array(K.hexc("#1d2622")) * k
    mesh("ridge", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(n, m), K.painted("far", grain=.01, bump=0), col.reshape(-1, 3), group="far")
    rg = np.random.default_rng(5)
    N = 90000
    px, py = rg.uniform(-900, 900, N), rg.uniform(430, 1250, N)
    ix, iy = ((px + 1150) / 2300 * (n - 1)).astype(int), ((py - 260) / 1240 * (m - 1)).astype(int)
    ok = rg.random(N) < trees[iy, ix] * .9 + .015
    px, py, pz = px[ok], py[ok], Z[iy, ix][ok]
    N = len(px)
    hh, rr = rg.uniform(7, 15, N), rg.uniform(1.5, 2.6, N)
    a = np.arange(6) / 6 * 2 * np.pi
    V = np.empty((N, 13, 3))
    for q, (rad, zz) in enumerate(((1.0, .08), (.55, .50))):
        V[:, q * 6:q * 6 + 6, 0] = px[:, None] + rr[:, None] * rad * np.cos(a) * rg.uniform(.8, 1.2, (N, 6))
        V[:, q * 6:q * 6 + 6, 1] = py[:, None] + rr[:, None] * rad * np.sin(a)
        V[:, q * 6:q * 6 + 6, 2] = (pz + hh * zz)[:, None]
    V[:, 12] = np.stack([px, py, pz + hh], -1)
    F = np.array([(i, (i + 1) % 6, 6 + (i + 1) % 6) for i in range(6)] + [(i, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [(6 + i, 6 + (i + 1) % 6, 12) for i in range(6)])
    white = rg.uniform(.05, .55, N)
    c0 = np.array(K.hexc("#1b2520"))[None] * rg.uniform(.6, 1.3, (N, 1))
    col = np.repeat((c0 * (1 - white[:, None]) + K.SNOW * white[:, None])[:, None], 13, 1)
    mesh("wood", V.reshape(-1, 3), (F[None] + np.arange(N)[:, None, None] * 13).reshape(-1, 3), K.painted("far", grain=.01, bump=0), col.reshape(-1, 3), group="far")
    K.RIDGE = (X, Y, Z)
    if not near:
        return
    K.seed(31)
    kinds = [(3, 13.0, .34), (4, 15.0, .28), (6, 11.0, .40)]
    for x, y, z in ((-16, 27, -3.5), (-10.0, 25, -3), (-13, 21.5, -2), (-6.4, 23, -2.2), (-8.0, 29, -3), (8.8, 24, -5.0), (11.9, 21.5, -3.4), (14.6, 24, -3.2), (17.8, 21, -2.0), (13.2, 29, -4.0), (3.4, 38, -12), (20.5, 26, -2.5), (-19, 23, -2), (10.4, 33, -6), (17.0, 31, -3)):
        plant(K.R.choice(kinds), (x + K.R.uniform(-.6, .6), y, z), K.R.uniform(0, 6.28), K.R.uniform(.9, 1.15))


def build_shadow():
    """Only what the lamp under the canvas shines on."""
    K.seed(2)
    return stores()


CROPS = {"logs": (.560, .625, .700, .880), "day": (.680, .640, .860, .835), "kit_boots": (.305, .745, .394, .875), "kit_baskets": (.395, .700, .490, .865), "kit_whetstone": (.120, .775, .262, .870), "kit_pot": K.crop_of(CAM, SIZE, FIRE[0] + .80, FIRE[0] + 1.12, FIRE[1] - .60, FIRE[1] - .28, .0, .27, .008), "out": K.crop_of(CAM, SIZE, 3.35, 5.2, 4.45, 6.35, .0, 1.02), "wait": K.crop_of(CAM, SIZE, -.80, -.30, 11.7, 12.3, .0, 1.70)}  # which part of the picture a variant changes


def build(deep=False, variant=""):
    K.seed(2)
    g = ground(deep)
    g.build(lod=[(0, 1), (5.2, 2), (9.5, 3)])
    K.THE_GROUND = g
    hall()
    rampart()
    infirmary()
    big = [o for o in K.SCENE.objects if o.name.split(".")[0] in ("wall", "roof", "cap", "beam", "slab")]
    stores()
    fire(variant)
    seats(deep, variant)
    well()
    foreground(deep, variant)
    near = [o for o in K.SCENE.objects if o.type == "MESH" and o not in big and o.name.split(".")[0] not in ("ground", "wall", "roof", "cap", "cheek", "reveal", "split")]
    settle(big, -12.6, 13.0, 4.4, 20.5, .032, .26 if not deep else .50, .24, ground=g.field, steep=1.5, sd=3, thin=.75, pass_by=.28 if deep else 0)
    snow_on(near, g, deep)
    if variant.startswith("kit_"): bought(variant[4:])
    if variant == "wait":  # by the way in, as long as somebody is out: a light, so that they find the gate
        log((-.42, 12.0, -.2), (-.40, 12.0, 1.50), .036, cut=False)
        tube([(-.40, 11.98, 1.43), (-.50, 11.96, 1.475), (-.60, 11.95, 1.45), (-.61, 11.95, 1.41)], .009, iron(), 6)
        K.lantern((-.61, 11.95, .955), 1.5, "none", hook=.12)
        K.FLAMES.pop()
        K.heaped(-.42, 12.0, .036, K.THE_GROUND.field, h=.10, wide=.22, sd=4)
    beyond()


def snow_on(near, g, deep, box=(-7.2, 9.4, 4.2, 14.8)):
    """What lies on the small things, but for what the fire warms and where people sit."""
    fx, fy = FIRE

    def warm(X, Y, Z):  # nothing lies on what the fire warms, or where someone sits
        d = np.hypot(X - fx, Y - fy)
        a, b = np.array((fx - 2.35, fy - .30)), np.array((fx - 1.02, fy + 1.18))
        u = np.clip(((X - a[0]) * (b - a)[0] + (Y - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1)
        crate_ = smooth(.42, .60, np.hypot(X - fx - 1.72, Y - fy + .35))
        seat = np.hypot(X - a[0] - u * (b - a)[0], Y - a[1] - u * (b - a)[1])
        return smooth(.9, 2.3, d) * (.35 + .65 * smooth(1.8, 3.2, d)) * smooth(.42, .62, seat) * crate_
    skip = {"canvas", "canvasback", "canvasend"}
    cloths = [o for k_ in skip for o in K.GROUPS.get(k_, [])]
    settle([o for o in near if o not in cloths], *box, .0125, .060 if not deep else .20, .055 if not deep else .12, ground=g.field, sd=5, bare=None if deep else warm, **({"steep": .70, "thin": .10, "calm": 5.0} if deep else {}))
    if deep:
        settle(cloths, -8.6, -1.6, 6.0, 11.8, .015, .17, .30, ground=g.field, sd=7, steep=1.5, thin=.45, group="canvassnow")
