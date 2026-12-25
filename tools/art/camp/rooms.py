"""What stands indoors: furniture, books, cloaks, the brazier, windows in thick walls. Used by every place with a roof."""
import math

import numpy as np

import kit as K
from kit import beam, cloth, fbm, iron, lathe, lump, made, mesh, plain, plank, rope, sheet, slab, smooth, tube, turn, wall, wood

OAK = lambda: wood("oak", "#1a110a", "#38261a", "#5f4631", along=2)  # noqa: E731
BOARD = lambda: wood("board", "#22170e", "#493320", "#775839", along=2)  # noqa: E731
WARM_STONE = ("#3b352d", "#6b6255", "#8f8574")


def shell(x0, x1, y0, y1, h, sd=1, left=(), right=(), back=(), step=.02, soot=((), (), ()), floor="flags", dust=0.0, tones=None, **lay):
    """Four walls less the one behind the reader, and a floor. left, right, back: holes (from the left as one faces the wall)."""
    kw = dict(step=step, dust=dust, damp=.55, **lay)
    if tones: kw["tones"] = tones
    wall((x0, y0), (x0, y1), h, sd=sd, holes=left, soot=soot[0], **kw)
    wall((x0, y1), (x1, y1), h, sd=sd + 1, holes=back, soot=soot[2], **kw)
    wall((x1, y1), (x1, y0), h, sd=sd + 2, holes=right, soot=soot[1], **kw)
    if floor == "flags":
        slab(x0 - .1, x1 + .1, y0, y1 + .1, 0, sd + 5, step=max(.018, step), course=(.34, .55), wide=(.4, .85), damp=.25, **({"tones": tones} if tones else {}))
    else:
        n = int((x1 - x0) / .21)
        for i in range(n):
            x = x0 + (i + .5) * (x1 - x0) / n
            plank((x, y0, -.018 + K.R.uniform(-.004, .004)), (x, y1, -.018 + K.R.uniform(-.004, .004)), (x1 - x0) / n - .008, .035, mat=BOARD())
    # nothing outside may shine in but through the openings: neither between the boards nor under the walls
    dark = plain("inside", "#0a0807", vary=.1, bump=0)
    mesh("under", [(x0 - .7, y0 - 3, -.075), (x1 + .7, y0 - 3, -.075), (x1 + .7, y1 + .35, -.075), (x0 - .7, y1 + .35, -.075)], [(0, 1, 2, 3)], dark, soft=False)
    for a, b in (((x0 - .06, y0 - 1), (x0 - .06, y1 + .06)), ((x0 - .06, y1 + .06), (x1 + .06, y1 + .06)), ((x1 + .06, y1 + .06), (x1 + .06, y0 - 1))):
        mesh("under", [(*a, -.08), (*b, -.08), (*b, .012), (*a, .012)], [(0, 1, 2, 3)], dark, soft=False)
    mesh("lid", [(x0 - .6, y0 - 3, h + 3.4), (x1 + .6, y0 - 3, h + 3.4), (x1 + .6, y1 + .6, h + 3.4), (x0 - .6, y1 + .6, h + 3.4)], [(0, 1, 2, 3)], plain("inside", "#0a0807", vary=.1, bump=0))
    for a, b in (((x0 - .55, y0 - 3), (x0 - .55, y1 + .55)), ((x1 + .55, y1 + .55), (x1 + .55, y0 - 3)), ((x1 + .6, y0 - 3), (x0 - .6, y0 - 3))):
        mesh("outer", [(*a, h - .4), (*b, h - .4), (*b, h + 3.4), (*a, h + 3.4)], [(0, 1, 2, 3)], plain("inside", "#0a0807", vary=.1, bump=0))


def behind(x0, x1, y, h):
    """The wall at the reader's back: only there so that no light comes from it."""
    mesh("rear", [(x0 - .6, y, -.2), (x1 + .6, y, -.2), (x1 + .6, y, h + 3.5), (x0 - .6, y, h + 3.5)], [(0, 1, 2, 3)], plain("rearwall", "#4a4138", .95, vary=.2))


def window(side, c, z0, z1, w, thick=.5, bars=2, shutter=0.0, x=0.0, splay=.12):
    """An opening through a thick wall. side: l, r, b; c: where along the wall; x: the wall's own place. shutter: degrees it stands open."""
    S = plain("reveal", "#7d7466", .95, vary=.35, scale=5, bump=.5, dist=.02)
    to = {"l": lambda u, o, z: (x - o, c + u, z), "r": lambda u, o, z: (x + o, c - u, z), "b": lambda u, o, z: (c + u, x + o, z)}[side]
    a, b = w / 2, w / 2 - splay
    F = [[(-a, 0, z0), (a, 0, z0), (b, thick, z0 + splay * .8), (-b, thick, z0 + splay * .8)], [(-a, 0, z1), (a, 0, z1), (b, thick, z1 - splay * .3), (-b, thick, z1 - splay * .3)],
         [(-a, 0, z0), (-a, 0, z1), (-b, thick, z1 - splay * .3), (-b, thick, z0 + splay * .8)], [(a, 0, z0), (a, 0, z1), (b, thick, z1 - splay * .3), (b, thick, z0 + splay * .8)]]
    for f in F: mesh("reveal", [to(*p) for p in f], [(0, 1, 2, 3)], S, soft=False)
    # stone all round the outer mouth, so that light has no other way in
    B = 2.2
    zz0, zz1 = z0 + splay * .8, z1 - splay * .3
    for r in ([(-B, zz1), (B, zz1), (B, zz1 + B), (-B, zz1 + B)], [(-B, zz0 - B), (B, zz0 - B), (B, zz0), (-B, zz0)], [(-B, zz0), (-b, zz0), (-b, zz1), (-B, zz1)], [(b, zz0), (B, zz0), (B, zz1), (b, zz1)]):
        mesh("outer", [to(u, thick, z) for u, z in r], [(0, 1, 2, 3)], plain("inside", "#0a0807", vary=.1, bump=0), soft=False)
    for i in range(bars):
        u = -b + 2 * b * (i + 1) / (bars + 1)
        tube([to(u, thick * .6, z0 - .02), to(u, thick * .6, z1 + .02)], .011, iron(), 8)
    beam(to(-a - .10, -.02, z0 - .03), to(a + .10, -.02, z0 - .03), .22, .055, OAK())
    beam(to(-a - .14, -.01, z1 + .08), to(a + .14, -.01, z1 + .08), .16, .17, OAK())
    if shutter is not None:
        r = math.radians(shutter)
        for k in range(3):
            v = (k + .5) * w / 3
            p = lambda z: to(-a + v * math.cos(r), -.05 - v * math.sin(r), z)  # noqa: E731
            plank(p(z0), p(z1), w / 3 - .008, .024, up=(1, .01, 0) if side in "lr" else (math.sin(r), math.cos(r) + .01, 0), mat=wood("shutter", "#1f1510", "#3b2a1e", "#6b5641", along=2))
    K.OPENINGS.append({"at": to(0, thick * .92, (z0 + z1) / 2), "into": tuple(np.array(to(0, 0, 0)) - np.array(to(0, 1, 0))), "w": 2 * b, "h": zz1 - zz0})


def rafters(x0, x1, y0, y1, h, n, rise=2.4, w=.17, purlin=2):
    """Tie beams across, a king post on each, rafters and boards up into the dark."""
    m, cx = OAK(), (x0 + x1) / 2
    for i in range(n):
        y = y0 + (i + .5) * (y1 - y0) / n
        beam((x0 - .2, y, h), (x1 + .2, y, h + .02), w, w * 1.15, m, bow=.02)
        beam((cx, y, h + .05), (cx, y, h + rise), w * .8, w * .8, m)
        for s in (-1, 1):
            beam((cx + s * (x1 - x0) / 2, y, h + .05), (cx, y, h + rise), w * .75, w * .8, m)
            beam((cx, y, h + rise * .28), (cx + s * (x1 - x0) * .22, y, h + rise * .52), .10, .10, m)
    for s in (-1, 1):
        for k in range(1, purlin + 1):
            t = k / (purlin + 1)
            beam((cx + s * (x1 - x0) / 2 * (1 - t), y0, h + rise * t + .10), (cx + s * (x1 - x0) / 2 * (1 - t), y1, h + rise * t + .10), .11, .11, m)
        N = int((y1 - y0) / .26)
        for i in range(N):
            y = y0 + (i + .5) * (y1 - y0) / N
            plank((cx + s * ((x1 - x0) / 2 + .15), y, h + .10), (cx, y, h + rise + .18), (y1 - y0) / N - .01, .03, up=(s * .5, 0, 1), mat=BOARD())


def joists(x0, x1, y0, y1, h, n, w=.15):
    """A low ceiling: beams across, boards above."""
    for i in range(n): beam((x0 - .1, y0 + (i + .5) * (y1 - y0) / n, h - w * .5), (x1 + .1, y0 + (i + .5) * (y1 - y0) / n, h - w * .5 + K.R.uniform(-.02, .02)), w, w * 1.2, OAK(), bow=.015)
    N = int((x1 - x0) / .24)
    for i in range(N):
        x = x0 + (i + .5) * (x1 - x0) / N
        plank((x, y0, h + .03), (x, y1, h + .03), (x1 - x0) / N - .006, .03, mat=BOARD())


def table(at, L, W, h=.74, rot=0.0, boards=4, trestle=True, top=None):
    """Long boards on trestles. Its length runs along x."""
    with made() as it:
        for k in range(boards):
            y = -W / 2 + (k + .5) * W / boards
            plank((-L / 2 + K.R.uniform(-.02, .02), y, h - .022), (L / 2 + K.R.uniform(-.02, .02), y, h - .022), W / boards - .005, .044, mat=top or BOARD())
        for x in (-L / 2 + .32, L / 2 - .32):
            if trestle:
                for s in (-1, 1): beam((x, s * W * .42, 0), (x, s * W * .16, h - .05), .07, .07, OAK())
                beam((x, -W * .44, h - .08), (x, W * .44, h - .08), .08, .07, OAK())
            else:
                for s in (-1, 1): beam((x, s * W * .40, 0), (x, s * W * .40, h - .05), .08, .08, OAK())
        beam((-L / 2 + .32, 0, .26), (L / 2 - .32, 0, .26), .06, .05, OAK())
    return turn(it, at, (0, 0, rot))


def bench(at, L, rot=0.0, h=.44):
    with made() as it:
        plank((-L / 2, 0, h - .02), (L / 2, 0, h - .02), .27, .042, mat=BOARD())
        for x in (-L / 2 + .22, L / 2 - .22): plank((x, 0, 0), (x, 0, h - .04), .24, .04, up=(1, 0, 0), mat=OAK())
    return turn(it, at, (0, 0, rot))


def stool(at, h=.46, rot=0.0):
    with made() as it:
        lathe([(0, h - .045), (.165, h - .045), (.172, h - .03), (.168, h), (0, h)], wood("seat", "#22170e", "#493320", "#775839", along=0), n=34)
        for k in range(3):
            a = k / 3 * 2 * math.pi + .4
            tube([(.10 * math.cos(a), .10 * math.sin(a), h - .03), (.17 * math.cos(a), .17 * math.sin(a), 0)], .017, OAK(), 8)
    return turn(it, at, (0, 0, rot))


def door(side, c, w, h, x, ajar=0.0, bars=(), planks=5, out=.02):
    """A door of boards in its frame. side as in window(); ajar in degrees, hinged on its left."""
    to = {"l": lambda u, o: (x - o, c + u), "r": lambda u, o: (x + o, c - u), "b": lambda u, o: (c + u, x + o)}[side]
    m, I = OAK(), iron()
    for s in (-1, 1): beam((*to(s * (w / 2 + .06), out - .03), 0), (*to(s * (w / 2 + .06), out - .03), h + .06), .14, .20, m)
    beam((*to(-w / 2 - .16, out - .03), h + .10), (*to(w / 2 + .16, out - .03), h + .10), .16, .22, m)
    r = math.radians(ajar)
    up = {"l": (1, .01, 0), "r": (1, .01, 0), "b": (0, 1, 0)}[side]
    q = lambda v, d=0.0: to(-w / 2 + v * math.cos(r) + d * math.sin(r), out + .06 - v * math.sin(r) - d * math.cos(r))  # noqa: E731
    uv = np.array(q(0, 1)) - np.array(q(0, 0))
    up = (float(uv[0]), float(uv[1]), 0)
    for k in range(planks): plank((*q((k + .5) * w / planks), .02), (*q((k + .5) * w / planks), h), w / planks - .008, .045, up=up, mat=m)
    for z in (h * .20, h * .80):
        plank((*q(.02, .03), z), (*q(w - .10, .03), z), .07, .012, up=up, mat=I)
        for v in (.12, w * .5, w - .16): lathe([(0, 0), (.016, 0), (.010, .010), (0, .012)], I, (*q(v, .036), z), n=8, tilt=(90, 0, 0))
    ring = q(w - .13, .05)
    lathe([(0, 0), (.03, 0), (.03, .012), (0, .016)], I, (*ring, h * .5), n=16, tilt=(90, 0, 0))
    tube([(ring[0] + .032 * math.cos(t), ring[1] - .012, h * .5 - .03 + .032 * math.sin(t)) for t in np.linspace(0, 6.28, 12)], .005, I, 6)
    for z in bars: beam((*q(-.1, .10), z), (*q(w + .1, .10), z), .12, .10, m)


def shelf(at, L, zs, depth=.26, side="b", posts=True, h=None):
    """Boards on a wall. at: the middle of its foot at the wall; side: which wall. Returns to(u, o, z): along, out from the wall, up."""
    ax, ay, az = at
    to = {"l": lambda u, o, z: (ax + o, ay + u, az + z), "r": lambda u, o, z: (ax - o, ay - u, az + z), "b": lambda u, o, z: (ax + u, ay - o, az + z)}[side]
    m = BOARD()
    for z in zs: plank(to(-L / 2, depth / 2, z - .014), to(L / 2, depth / 2, z - .014), depth, .028, mat=m)
    if posts:
        for u in (-L / 2 + .02, L / 2 - .02):
            plank(to(u, depth / 2, 0), to(u, depth / 2, h or zs[-1] + .30), depth, .028, up=tuple(np.array(to(1, 0, 0)) - np.array(to(0, 0, 0))), mat=m)
    return to


LEATHER = ("#3d2519", "#2f271d", "#4a3120", "#2a302c", "#43201b", "#262b31", "#564430", "#33252d", "#483e30")


def book(at, w, d, h, col, rot=0.0, lean=0.0, flat=False):
    """Boards, a rounded back with bands, the block of leaves between. It stands with its back towards the reader (-y)."""
    C = plain("hide" + col, col, .62, vary=.45, scale=14, bump=.3, dist=.003)
    G = plain("leaves", "#b7a57f", .9, vary=.25, scale=40, bump=.15)
    with made() as it:
        t = .0045
        for s in (-1, 1): mesh("cover", _box(s * (w / 2 - t / 2), 0, h / 2, t, d, h), BOXF, C, soft=False)
        mesh("block", _box(0, .004, h / 2, w - 2 * t, d - .012, h - .008), BOXF, G, soft=False)
        n = 9
        V = [(w / 2 * math.sin(a), -d / 2 - w * .16 * math.cos(a), z) for z in (0, h) for a in np.linspace(-math.pi / 2, math.pi / 2, n)]
        mesh("back", V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], C)
        for z in (.16, .34, .62, .82):
            V = [((w / 2 + .0015) * math.sin(a), -d / 2 - (w * .16 + .002) * math.cos(a), h * z + e) for e in (-.003, .003) for a in np.linspace(-math.pi / 2, math.pi / 2, n)]
            mesh("band", V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], C)
    if flat: turn(it, (0, 0, w / 2), (0, 90, 0)); turn(it, (h / 2 * -1, 0, 0))
    return turn(it, at, (0, lean, rot))


BOXF = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def _box(x, y, z, a, b, c):
    return [(x + sx * a / 2, y + sy * b / 2, z + sz * c / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]


def books(to, u0, u1, z, sd, tall=(.17, .27), gaps=.12, face=0.0):
    """A row along a shelf, some leaning, some lying. face: which way their backs look (degrees, 0 = towards -y)."""
    r = np.random.default_rng(sd)
    u = u0
    while u < u1:
        w, h, d = r.uniform(.020, .052), r.uniform(*tall), r.uniform(.12, .17)
        if r.random() < gaps:
            u += r.uniform(.05, .16)
            continue
        lean = r.choice((0, 0, 0, 0, r.uniform(5, 12)))
        book(to(u + w / 2, .20 - .02 * r.random() - d * .0 - .06, z), w, d, h, LEATHER[r.integers(len(LEATHER))], rot=face, lean=float(lean))
        u += w + .002 + (h * math.sin(math.radians(lean)) if lean else 0)


def tome(at, rot=0.0, s=1.0, ink=True, sd=1, cover="#4a2a1c"):
    """An open book: two swelling pages of close lines."""
    r = np.random.default_rng(sd)
    n, m = 90, 70
    U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m))
    a = np.abs(U)
    Z = .010 + .030 * np.sqrt(np.clip(a * 6, 0, 1)) * (1 - .62 * a) + .0012 * fbm(U * 3, V * 3, 3, sd)
    col = np.ones((m, n, 3)) * np.array(K.hexc("#c9b78f")) * (1 + .10 * fbm(U * 4, V * 4, 4, sd)[..., None]) * (1 - .30 * smooth(.10, 0, a))[..., None]
    if ink:
        k = np.zeros((m, n))
        for j in range(6, m - 6, 4):
            for s_ in (-1, 1):
                x0, x1 = (.12, .88) if s_ > 0 else (-.88, -.12)
                end = x1 if r.random() < .85 else x0 + (x1 - x0) * r.uniform(.2, .7)
                on = (U[j] > x0) & (U[j] < end)
                k[j] = np.maximum(k[j], on * r.uniform(.3, .8, n))
        col = col * (1 - .62 * k[..., None])
    with made() as it:
        mesh("pages", np.stack([U * .155 * s, V * .115 * s, Z * s], -1).reshape(-1, 3), K.grid_faces(n, m), K.painted("paper", .85, grain=80, bump=.08), np.clip(col, 0, 1).reshape(-1, 3))
        C = plain("hide" + cover, cover, .62, vary=.45, scale=14, bump=.3, dist=.003)
        mesh("cover", _box(0, 0, .004 * s, .33 * s, .245 * s, .008 * s), BOXF, C, soft=False)
        mesh("block", _box(0, 0, .012 * s, .30 * s, .228 * s, .010 * s), BOXF, plain("leaves", "#b7a57f", .9, vary=.25, scale=40, bump=.15), soft=False)
    return turn(it, at, (0, 0, rot))


def paper(at, w, h, rot=0.0, sd=1, curl=.012, draw=None, col="#c2ae84", n=110):
    """A sheet that has been rolled up. draw(U, V): how dark the ink is, U and V from -1 to 1."""
    m = max(20, int(n * h / w))
    U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m))
    Z = curl * (np.abs(U) ** 3 + .5 * np.abs(V) ** 4 * (V > 0)) + .004 * fbm(U * 1.6, V * 1.6, 3, sd) + .004
    c = np.ones((m, n, 3)) * np.array(K.hexc(col)) * (1 + .16 * fbm(U * 2, V * 2, 5, sd)[..., None]) * (1 - .35 * smooth(.80, 1.0, np.maximum(np.abs(U), np.abs(V)) + .1 * fbm(U * 5, V * 5, 3, sd + 1)))[..., None]
    if draw is not None: c = c * (1 - np.clip(draw(U, V), 0, 1)[..., None] * np.array((.72, .78, .84)))
    o = mesh("sheet", np.stack([U * w / 2, V * h / 2, Z], -1).reshape(-1, 3), K.grid_faces(n, m), K.painted("paper", .85, grain=80, bump=.08), np.clip(c, 0, 1).reshape(-1, 3))
    return turn([o], at, (0, 0, rot))


def chart(U, V):
    """Somebody's map of a valley, drawn from memory: a ridge in strokes, a river, a road, a square for the fort."""
    k = np.zeros_like(U)
    river = np.abs(V - .15 * np.sin(U * 4) - .25 * U - .05) / .022
    k = np.maximum(k, .8 * smooth(1.3, .6, np.abs(river - 1.6)))
    road = np.abs(U + .25 - .3 * np.sin(V * 2.2))
    k = np.maximum(k, .8 * smooth(.012, .006, road) * (np.sin(V * 40) > -.2))
    for i in range(13):
        x, y = -.85 + i * .13, .62 + .12 * math.sin(i * 1.7)
        k = np.maximum(k, .85 * smooth(.010, .004, np.abs(V - y + np.abs(U - x) * 1.6)) * (np.abs(U - x) < .055))
        k = np.maximum(k, .5 * smooth(.008, .003, np.abs(V - y + .05 + (U - x) * 1.6)) * (U > x) * (U < x + .045))
    b = np.maximum(np.abs(U - .12) / .10, np.abs(V + .28) / .15)
    k = np.maximum(k, .95 * smooth(.10, .03, np.abs(b - 1)))
    k = np.maximum(k, .5 * smooth(.6, .3, np.hypot((U - .55) / .3, (V + .6) / .12)) * (np.sin(U * 90 + V * 30) > .3))
    return k


def crock(at, r=.06, h=.13, col="#6b5a48", lid=False):
    with made() as it:
        lathe([(0, 0), (r * .72, 0), (r * .98, h * .28), (r, h * .55), (r * .70, h * .88), (r * .74, h), (r * .62, h), (r * .58, h * .86), (0, h * .80)], plain("crock" + col, col, .42, vary=.4), n=30)
        if lid: lathe([(0, h * 1.10), (.012, h * 1.10), (.014, h * 1.05), (r * .78, h * 1.02), (r * .80, h * .99), (0, h * .99)], plain("crock" + col, col, .42, vary=.4), n=30)
    return turn(it, at)


def bottle(at, r=.032, h=.17, col="#1f3a34", stop=True):
    G = plain("glass" + col, col, .10, vary=.2, bump=.05)
    with made() as it:
        lathe([(0, 0), (r * .95, 0), (r, .01), (r, h * .55), (r * .45, h * .74), (r * .36, h * .80), (r * .36, h * .94), (r * .46, h * .96), (r * .44, h), (0, h)], G, n=26)
        if stop: lathe([(0, h * 1.07), (r * .30, h * 1.07), (r * .34, h), (0, h)], plain("cork", "#7d6040", .9), n=14)
    return turn(it, at)


def quill(at, rot=0.0, lean=58):
    F = plain("feather", "#a89f8e", .8, vary=.35, scale=40, bump=.3)
    with made() as it:
        tube([(0, 0, 0), (0, 0, .10), (.008, 0, .22)], .0022, F, 6)
        n = 24
        V = []
        for z in np.linspace(.06, .23, n):
            w = .018 * math.sin((z - .06) / .17 * math.pi) ** .6
            V += [(-w * .6 + .0002, 0, z), (.03 * max(0, z - .14), .002, z), (w + .03 * max(0, z - .14), 0, z + .006)]
        mesh("vane", V, [(3 * i + k, 3 * i + k + 1, 3 * i + k + 4, 3 * i + k + 3) for i in range(n - 1) for k in range(2)], F)
    return turn(it, at, (0, lean, rot))


def candle(at, h=.10, r=.016, group="tent", dish=True, size=.036):
    T = plain("tallow", "#cbbb93", .5, vary=.1)
    with made() as it:
        if dish: lathe([(0, 0), (.045, 0), (.056, .014), (.052, .014), (.042, .005), (0, .005)], iron("tin", "#5b5a56", "#6b5138", .45), n=30)
        lathe([(r * 1.4, .004), (r * 1.06, .016), (r, h * .7), (r * 1.08, h * .74), (r * .98, h * .82), (r, h), (r * .7, h * .98), (0, h * .96)], T, n=20, wob=.10)
        tube([(0, 0, h * .95), (.001, 0, h + .010)], .0014, plain("wick", "#120d0a", .9), 5)
    turn(it, at)
    K.FLAMES.append({"group": group, "at": (at[0], at[1], at[2] + h + .020), "size": size, "kind": "candle"})
    return it


def coals(x, y, z, r, group="embers", n=70):
    U, V = np.meshgrid(np.linspace(-r, r, n), np.linspace(-r, r, n))
    d = np.hypot(U, V)
    Z = z + .05 * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)) + .016 * fbm(U * 34, V * 34, 4, 77)
    keep = (d < r)[:-1, :-1]
    col = np.ones((n, n, 3)) * np.array(K.hexc("#231c18")) * (1 + .7 * fbm(U * 40, V * 40, 4, 78)[..., None])
    ash = smooth(.05, .5, fbm(U * 18, V * 18, 4, 79))[..., None] * .5
    col = col * (1 - ash) + np.array(K.hexc("#8b857c")) * ash
    v, f, c = K.compact(np.stack([x + U, y + V, Z], -1).reshape(-1, 3), K.grid_faces(n, n, keep), np.clip(col, 0, 1).reshape(-1, 3))
    return mesh("coals", v, f, K.painted("coal", .9), c, group=group)


def brazier(at, r=.24, h=.62, group="post"):
    """A pan of coals on three legs. Its light is one of the lamps."""
    I = iron()
    x, y, z = at
    lathe([(r * .55, h - .16), (r * .92, h - .09), (r, h), (r + .012, h + .002), (r + .006, h - .012), (r * .90, h - .10), (r * .52, h - .175), (0, h - .18)], I, (x, y, z), n=46)
    for k in range(3):
        a = k / 3 * 2 * math.pi + .5
        tube([(x + r * .98 * math.cos(a), y + r * .98 * math.sin(a), z + h - .01), (x + r * .86 * math.cos(a), y + r * .86 * math.sin(a), z + h * .5), (x + r * 1.12 * math.cos(a), y + r * 1.12 * math.sin(a), z)], .012, I, 8)
    tube([(x + r * .90 * math.cos(t), y + r * .90 * math.sin(t), z + h * .40) for t in np.linspace(0, 6.283, 20)], .007, I, 6)
    coals(x, y, z + h - .075, r * .93)
    K.FLAMES.append({"group": group, "at": (x, y, z + h + .10), "size": .10, "kind": "coals"})


def cloak(at, wide=.50, long=1.15, col="#3a3230", side="b", sd=1, stain="#1c1614", group=None):
    """Hung on a peg: gathered at the top, falling in folds."""
    ax, ay, az = at
    to = {"l": lambda u, o, z: (ax + o, ay + u, az + z), "r": lambda u, o, z: (ax - o, ay - u, az + z), "b": lambda u, o, z: (ax + u, ay - o, az + z)}[side]
    n, m = 70, 80
    U, S = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m))
    r = np.random.default_rng(sd)
    # a collar, sloping shoulders, then nearly straight down; the folds start at the shoulders and are never even
    w = wide / 2 * (.20 + .56 * smooth(0, .13, S) + .24 * smooth(.10, .8, S)) * (1 + .05 * fbm(S * 3, U * .5, 3, sd))
    bend = U + .10 * fbm(U * 1.3, S * 1.1, 3, sd + 2) + .05 * np.sin(3 * U + sd)
    fold = sum(g * np.sin(math.pi * k * bend + p + q * S) for g, k, p, q in ((.020, 1.7, r.uniform(0, 6), .8), (.013, 3.1, r.uniform(0, 6), -.9), (.007, 5.3, r.uniform(0, 6), 1.3)))
    o = .045 + .045 * smooth(0, .22, S) * (1 - .7 * U ** 2) + fold * smooth(.03, .35, S) + .008 * fbm(U * 4, S * 6, 4, sd + 3)
    o = np.maximum(o, .012)
    z = -long * S * (1 - .05 * U ** 2) - .085 * smooth(0, .25, S) * np.abs(U) ** 1.6 + .02 * smooth(.9, 1, S) * fbm(U * 5, S * 0, 3, sd + 4)
    P = np.array([to(U * w, o, z)[i] * np.ones_like(U) for i in range(3)]).transpose(1, 2, 0)
    s = sheet(P, cloth("wool" + col, col, stain, through=.02, frost=0), group=group)
    p, q = to(0, 0, .02), to(0, .10, .05)
    tube([p, q], .012, OAK(), 8)
    return s


def cot(at, L=1.95, W=.78, h=.42, rot=0.0, slept=True):
    """A low bed: a frame, a straw mattress, a pillow, blankets thrown back."""
    with made() as it:
        m = OAK()
        for s in (-1, 1): beam((-L / 2, s * W / 2, h - .08), (L / 2, s * W / 2, h - .08), .05, .12, m)
        for s in (-1, 1): beam((s * L / 2, -W / 2, h - .08), (s * L / 2, W / 2, h - .08), .05, .12, m)
        for a in (-1, 1):
            for b in (-1, 1): beam((a * L / 2, b * W / 2, 0), (a * L / 2, b * W / 2, h + (.28 if a < 0 else .06)), .065, .065, m)
        plank((-L / 2, 0, h + .16), (-L / 2, .001, h + .16), .16, .02, up=(1, 0, 0), mat=m) if False else beam((-L / 2, -W / 2, h + .20), (-L / 2, W / 2, h + .20), .03, .12, m)
        n, k = 130, 60
        U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, k))
        e = np.clip((1 - np.maximum(np.abs(U) ** 6, np.abs(V) ** 4)), 0, 1) ** .35
        Z = h - .10 + .17 * e + .012 * fbm(U * 4, V * 3, 4, 3) - .03 * np.exp(-((U + .1) ** 2 * 3 + V ** 2 * 5))
        ln = cloth("linen", "#a49a86", "#6f6450", through=.02, frost=0)
        mesh("mattress", np.stack([U * (L / 2 - .03), V * (W / 2 - .02), Z], -1).reshape(-1, 3), K.grid_faces(n, k), ln, uv=np.stack([U * .5 + .5, V * .5 + .5], -1).reshape(-1, 2))
        lump((-L / 2 + .26, 0, h + .13), (.17, .30, .075), ln, .10, freq=2.4, sub=5)
        # the blanket: over the foot end, thrown back at the top
        n, k = 120, 90
        U, V = np.meshgrid(np.linspace(-.30 if slept else -.55, 1.06, n), np.linspace(-1.34, 1.34, k))
        over = np.clip(np.abs(V) - 1, 0, 1)
        body = .06 * np.exp(-(V * 1.7) ** 2) * smooth(1.0, .5, U) if not slept else .045 * np.exp(-((V - .25) * 1.6) ** 2) * smooth(.9, .1, U)
        roll = .07 * np.exp(-((U + .22) / .07) ** 2) if slept else 0
        Z = h + .085 + body + roll + .022 * fbm(U * 5, V * 4, 4, 9) * (1 - over * .5) + .012 * np.sin(U * 16 + V * 5 + 2 * fbm(U * 2, V * 2, 3, 4)) - over * .95 * .42
        Y = np.clip(V, -1, 1) * (W / 2 + .02) + np.sign(V) * over * (.05 + .05 * np.sin(U * 13))
        mesh("blanket", np.stack([U * L / 2, Y, Z], -1).reshape(-1, 3), K.grid_faces(n, k), cloth("woolred", "#6d2a20", "#3a1510", through=.02, frost=0, stripe="#b79a62"), uv=np.stack([(U + .3) / 1.36, V * .5 + .5], -1).reshape(-1, 2))
    return turn(it, at, (0, 0, rot))


def herbs(at, n=14, long=.30, sd=1, col="#4b5236"):
    """A bunch hung head down to dry."""
    r = np.random.default_rng(sd)
    x, y, z = at
    G, S = plain("leaf" + col, col, .9, vary=.6, scale=30, bump=.2), plain("stalk", "#6b5a3c", .9)
    rope((x, y, z + .16), (x, y, z), .003, 0)
    lathe([(.0, -.02), (.018, -.02), (.020, .0), (.014, .02), (0, .03)], S, (x, y, z), n=12)
    for i in range(n):
        a, k = r.uniform(0, 6.28), r.uniform(.25, 1)
        end = np.array((x + .11 * k * math.cos(a), y + .11 * k * math.sin(a), z - long * r.uniform(.8, 1)))
        tube([(x, y, z), tuple((np.array((x, y, z)) + end) / 2 + (.02 * math.cos(a), .02 * math.sin(a), 0)), tuple(end)], .0022, S, 5)
        for j in range(9):
            t = .30 + .7 * j / 9
            c = np.array((x, y, z)) * (1 - t) + end * t + r.normal(0, .008, 3)
            b, L = r.uniform(0, 6.28), r.uniform(.018, .040)
            d = np.array((math.cos(b), math.sin(b), -r.uniform(.4, 1.4))) * L
            s = np.array((-math.sin(b), math.cos(b), 0)) * L * .32
            mesh("leaf", [tuple(c), tuple(c + d * .5 + s), tuple(c + d), tuple(c + d * .5 - s)], [(0, 1, 2, 3)], G, soft=False)


def straw(x0, x1, y0, y1, n, z=.004, sd=1):
    """Loose straw on a floor."""
    r = np.random.default_rng(sd)
    V, F = [], []
    for i in range(n):
        x, y, a, L = r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(0, 6.28), r.uniform(.05, .17)
        c, s = math.cos(a), math.sin(a)
        for e, w, zz in ((0, -1, 0), (0, 1, 0), (1, 1, r.uniform(0, .012)), (1, -1, r.uniform(0, .012))):
            V.append((x + c * L * e - s * .0016 * w, y + s * L * e + c * .0016 * w, z + .003 + zz + r.uniform(0, .004)))
        F.append((4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3))
    return mesh("straw", V, F, plain("straw", "#9a7f48", .9, vary=.4), soft=False)
