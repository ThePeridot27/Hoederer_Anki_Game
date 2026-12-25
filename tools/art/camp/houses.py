"""Stone cottages under slate and snow, a street of them, and what stands over a mining town."""
import math

import numpy as np

import kit as K
from kit import beam, block, fbm, icicles, iron, lathe, mesh, plain, plank, slab, smooth, tube, wall, wood

GRANITE = ("#3d3a36", "#5b5650", "#77716a")


def cottage(p, q, z0=0.0, deep=4.6, h=2.45, rise=2.0, sd=1, door=None, wins=(), lit=(), boarded=(), stacks=(.25,), step=.024, over=.26, left=True, right=True, colour="#2f4a4c"):
    """Front from p to q (q on the right as one looks at it). door: along the front; wins: (along, wide, low, high). Returns at(along, up, out)."""
    p, q = np.array(p, float), np.array(q, float)
    L = float(np.hypot(*(q - p)))
    d = (q - p) / L
    n = np.array((d[1], -d[0]))
    at = lambda u, z, o=0.0: (p[0] + d[0] * u + n[0] * o, p[1] + d[1] * u + n[1] * o, z0 + z)  # noqa: E731
    oak, up = wood("oak", "#1a110a", "#38261a", "#5f4631", along=2), (n[0], n[1], 0)
    holes = [(w[0], w[0] + w[1], w[2], w[3]) for w in wins] + ([(door, door + .92, 0, 1.92)] if door is not None else [])
    wall(tuple(p), tuple(q), h, z0, step=step, sd=sd, dust=.34, holes=tuple(holes), tones=GRANITE, course=(.16, .30), wide=(.26, .70), rough=.02)
    glass = plain("horn", "#8a6b3c", .35, vary=.5, scale=14, bump=.1)
    for i, (u, w, a, b) in enumerate(wins):
        beam(at(u - .12, a - .05, .02), at(u + w + .12, a - .05, .02), .09, .20, plain("sill", "#5b5650", .9, vary=.4, scale=6, bump=.5))
        beam(at(u - .14, b + .07, .01), at(u + w + .14, b + .07, .01), .15, .16, oak)
        for x in (u + .02, u + w - .02): beam(at(x, a, -.06), at(x, b, -.06), .05, .07, oak)
        if i in boarded:
            for k in range(3): plank(at(u - .06, a + (k + .5) * (b - a) / 3, .03), at(u + w + .06, a + (k + .5) * (b - a) / 3 + K.R.uniform(-.05, .05), .03), (b - a) / 3 - .02, .026, up=up, mat=wood("board", "#22170e", "#493320", "#775839", along=2))
            continue
        c = [at(u, a, -.10), at(u + w, a, -.10), at(u + w, b, -.10), at(u, b, -.10)]
        mesh("pane", c, [(0, 1, 2, 3)], glass if i in lit else plain("darkpane", "#0c1013", .12, vary=.3, scale=5, bump=.05), uv=np.array(((0, 0), (1, 0), (1, 1), (0, 1))), soft=False, group="window" if i in lit else None)
        beam(at(u + w / 2, a, -.075), at(u + w / 2, b, -.075), .035, .03, oak)
        for t in (.5,) if b - a < .8 else (.33, .66): beam(at(u, a + (b - a) * t, -.075), at(u + w, a + (b - a) * t, -.075), .03, .03, oak)
    if door is not None:
        m = wood("door" + colour, *[K.R.choice((colour,)) for _ in range(1)], colour, "#6d6a5c", along=2, wear=.7)
        for k in range(5): plank(at(door + (k + .5) * .184, .02, -.10), at(door + (k + .5) * .184, 1.90, -.10), .176, .04, up=up, mat=m)
        for z in (.36, 1.56): plank(at(door + .04, z, -.07), at(door + .74, z, -.07), .06, .014, up=up, mat=iron())
        for u in (door - .01, door + .93): beam(at(u, 0, -.05), at(u, 1.98, -.05), .08, .13, oak)
        beam(at(door - .16, 2.00, .01), at(door + 1.08, 2.00, .01), .17, .18, oak)
        a, b = at(door - .12, 0, .0), at(door + 1.04, 0, .42)
        block(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]), z0 - .1, z0 + .12, sd + 5, .03, "flrt")
        lathe([(0, 0), (.022, 0), (.016, .02), (.024, .04), (0, .055)], iron(), at(door + .80, .98, -.075), n=12)
    gable = lambda u: h + rise * (1 - np.abs(u - deep / 2) / (deep / 2)) + .02  # noqa: E731
    if left: wall(at(0, 0, -deep)[:2], tuple(p), h + rise, z0, step=max(.03, step), sd=sd + 1, dust=.3, top=gable, tones=GRANITE)
    if right: wall(tuple(q), at(L, 0, -deep)[:2], h + rise, z0, step=max(.03, step), sd=sd + 2, dust=.3, top=gable, tones=GRANITE)
    slate = wood("slate", "#1c1e21", "#33363a", "#4c5054", along=1, rough=.7)
    nu, nv = 70, 26
    T, S = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
    run = deep / 2
    for side in (1, -1):
        o = (over + run) * (1 - S) - run if side > 0 else -deep - over + (over + run) * S
        z = h + .04 - over * rise / run * (1 - S) + rise * S if side > 0 else h + .04 - over * rise / run * (1 - S) + rise * S
        o = o if side > 0 else -deep - over + (over + run) * S
        u = -.10 + (L + .20) * T
        P = np.stack([p[0] + d[0] * u + n[0] * o, p[1] + d[1] * u + n[1] * o, z0 + z + .035 * fbm(T * 6, S * 3, 3, sd + 9) - .06 * np.sin(np.pi * T) * S], -1)
        f = K.grid_faces(nu, nv)
        mesh("roof", P.reshape(-1, 3), f if side > 0 else f[:, ::-1], slate)
    icicles(at(0, h - .14, over), at(L, h - .14, over), int(L * 9), (.04, .30), sd + 3)
    beam(at(-.05, h - .06, over - .03), at(L + .05, h - .06, over - .03), .045, .12, oak)
    for t in stacks:
        c = at(t * L, 0, -run)
        block(c[0] - .36, c[0] + .36, c[1] - .30, c[1] + .30, z0 + h + rise - .5, z0 + h + rise + .85, sd + 21, .035, soot=((.36, 1.3, .6),))
        for s_ in (-.15, .15): lathe([(.10, 0), (.12, .02), (.095, .30), (.115, .33), (.085, .33), (.07, .05)], plain("pot", "#5a3a2a", .9, vary=.4), (c[0] + s_, c[1], z0 + h + rise + .84), n=20)
    return at


def stack(x, y, z0, high=24.0, r=1.9):
    """The great chimney of the works: black with a hundred years of ore."""
    n, m = 90, 150
    A, S = np.meshgrid(np.linspace(0, 2 * np.pi, n), np.linspace(0, 1, m))
    R_ = r * (1 - .42 * S) + .16 * r * smooth(.955, .97, S) + .10 * r * smooth(.10, .02, S)
    course = .012 * (np.sin(S * high * 24) > -.7)
    P = np.stack([x + (R_ + course) * np.cos(A), y + (R_ + course) * np.sin(A), z0 + high * S], -1)
    soot = np.clip(.25 + .75 * S ** .7 + .35 * fbm(np.cos(A) * 2, S * 5, 4, 8), 0, 1)[..., None]
    lie = (smooth(.10, .5, fbm(A * 3, S * 16, 4, 9)) * .35 * (1 - S))[..., None]
    c = np.array(K.hexc("#4a3d34")) * (1 - soot) + np.array(K.hexc("#0f0d0c")) * soot
    mesh("stack", P.reshape(-1, 3), K.grid_faces(n, m), K.painted("brick", .95, grain=6, bump=.4), (c * (1 - lie) + K.SNOW * lie).reshape(-1, 3), group="works")


def headframe(x, y, z0, s=1.0, rot=0.0):
    """Over the shaft: four legs, a wheel that doesn't turn, a shed."""
    m = wood("tar", "#0f0b08", "#1f1711", "#3a2d22", along=2)
    with K.made() as it:
        for a, b in ((-1.6, -1.6), (1.6, -1.6), (-1.6, 1.6), (1.6, 1.6)): beam((a, b, 0), (a * .42, b * .42, 8.4), .26, .26, m)
        beam((0, 1.2, 8.0), (0, 6.4, 0), .28, .28, m)
        for z in (2.6, 5.2):
            k = 1.6 * (1 - .58 * z / 8.4)
            for a, b in (((-k, -k), (k, -k)), ((k, -k), (k, k)), ((k, k), (-k, k)), ((-k, k), (-k, -k))): beam((*a, z), (*b, z), .16, .18, m)
        for s_ in (-1, 1): beam((-1.7, -1.7 * 1, .2), (1.0, -1.0, 5.2), .12, .14, m) if s_ > 0 else beam((1.7, -1.7, .2), (-1.0, -1.0, 5.2), .12, .14, m)
        I = iron("rust", "#2a2320", "#5a3420", .8)
        for r_ in (1.15,): tube([(r_ * math.cos(t), 0, 8.9 + r_ * math.sin(t)) for t in np.linspace(0, 6.283, 40)], .055, I, 8)
        for k in range(8): tube([(0, 0, 8.9), (1.15 * math.cos(k * .785), 0, 8.9 + 1.15 * math.sin(k * .785))], .025, I, 6)
        tube([(1.1, 0, 8.6), (2.0, 0, 4.0), (2.4, 0, .5)], .02, I, 5)
    K.turn(it, (x, y, z0), (0, 0, rot), s)


def mountain(sd=7, x0=-900, x1=900, y0=120, y1=1300, high=420, lean=0.0, group="far"):
    """Straight up behind the last roofs."""
    n, m = 900, 420
    X, Y = np.meshgrid(np.linspace(x0, x1, n), np.linspace(y0, y1, m))
    w = X + 160 * fbm(X * .002, Y * .002, 3, sd)
    Z = -8 + high * smooth(60, 900, Y - 100 + lean * w) * (1 + .42 * fbm(X * .0032, Y * .0024, 5, sd + 1)) + 26 * fbm(X * .011, Y * .011, 6, sd + 2) * smooth(130, 320, Y)
    g = np.gradient(Z, axis=1) / ((x1 - x0) / n)
    rock = np.clip(smooth(.55, 1.3, np.abs(g) + .5 * fbm(X * .02, Y * .02, 4, sd + 3)), 0, 1) * .62
    trees = np.clip(smooth(.0, .3, fbm(X * .012, Y * .012, 5, sd + 4)) * smooth(150, 40, Z), 0, 1) * .6
    k = np.maximum(rock, trees)[..., None]
    col = K.SNOW * .92 * (1 - k) + np.array(K.hexc("#23282b")) * k
    mesh("ridge", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(n, m), K.painted("far", grain=.01, bump=0), col.reshape(-1, 3), group=group)


assert slab
