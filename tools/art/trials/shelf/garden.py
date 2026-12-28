"""The winter garden: a lean-to of old windows against the infirmary wall, and what she grows there."""
import sys, random
import rig as G
from rig import *
LATE = "late" in sys.argv
def leafmat(name, col):
    if name in K.MATS: return K.MATS[name]
    q = K.Nodes(name); v = q.coords(); g = q.noise(v, 30, 4, .6); c = K.hexc(col)
    q.link(q.ramp(g, [(.3, tuple(x * .6 for x in c)), (.7, tuple(min(1, x * 1.35) for x in c))]), q.b.inputs["Base Color"]); q.b.inputs["Roughness"].default_value = .5
    tr = q.n("BsdfTranslucent"); tr.inputs["Color"].default_value = (*[min(1, x * 1.6) for x in c], 1); mx = q.n("MixShader"); mx.inputs[0].default_value = .38
    out = next(x for x in q.t.nodes if x.type == "OUTPUT_MATERIAL"); q.link(q.b.outputs[0], mx.inputs[1]); q.link(tr.outputs[0], mx.inputs[2]); q.link(mx.outputs[0], out.inputs[0])
    K.MATS[name] = q.m; return q.m
def leaf(p, d, up, L, w, m, droop=.4, fold=.25):
    n = 7; d, up = np.array(d, float), np.array(up, float); d /= np.linalg.norm(d); s = np.cross(d, up); s /= np.linalg.norm(s) + 1e-9; up = np.cross(s, d)
    V = []
    for i in range(n):
        t = i / (n - 1); wd = w * math.sin(math.pi * min(1, t * .92 + .06)) ** .8 * (1 - .25 * t); c = np.array(p) + d * L * t - np.array((0, 0, 1)) * L * droop * t * t
        V += [c - s * wd + up * wd * fold, c, c + s * wd + up * wd * fold]
    B = BATCH.setdefault(m.name, (m, [], [])); o = len(B[1]); B[1].extend(tuple(q) for q in V)
    B[2].extend((o + 3 * i + a, o + 3 * i + a + 1, o + 3 * i + a + 4, o + 3 * i + a + 3) for i in range(n - 1) for a in (0, 1))
BATCH = {}
def herb(at, h, r, kind, grown):
    x, y, z = at; stem = leafmat("stem", "#5d6a36")
    if grown < .12:  # only soil, or a first pair of leaves
        if grown > .05:
            K.tube([(x, y, z), (x + .004, y, z + .02)], .0016, stem, 5); a = r.uniform(0, 6)
            for s in (0, math.pi): leaf((x, y, z + .02), (math.cos(a + s), math.sin(a + s), .5), (0, 0, 1), .018, .006, leafmat("young", "#7d9a45"), .1)
        return
    H = h * grown; m = leafmat(("sage", "mint", "wort", "bell")[kind], ("#8a9a78", "#4f7a38", "#5b7d2e", "#3f6640")[kind])
    for k in range((5, 4, 3, 3)[kind]):
        a = r.uniform(0, 6.28); lean = r.uniform(.05, .32); top = (x + H * lean * math.cos(a), y + H * lean * math.sin(a), z + H * r.uniform(.75, 1.05))
        mid = (x + H * lean * .35 * math.cos(a), y + H * lean * .35 * math.sin(a), z + H * .5); K.tube([(x, y, z - .01), mid, top], .0032, stem, 6, taper=.5)
        pts = np.linspace(.18, 1, int(4 + 7 * grown))
        for i, t in enumerate(pts):
            p = [(1 - t) ** 2 * u + 2 * t * (1 - t) * v + t * t * w for u, v, w in zip((x, y, z), mid, top)]
            for s in (0, math.pi):
                b = i * 1.57 + s + a; L = h * (.26, .22, .15, .30)[kind] * (1.15 - .6 * t) * (.5 + .5 * grown)
                leaf(p, (math.cos(b), math.sin(b), .45), (0, 0, 1), L, L * (.20, .30, .16, .24)[kind], m, .45)
        if grown > .8 and kind in (2, 3):
            f = leafmat("bloom%d" % kind, ("#d9b84a", "#8d7fc0")[kind - 2])
            for i in range(7 if kind == 2 else 5):
                b = r.uniform(0, 6.28); q = (top[0] + .014 * math.cos(b), top[1] + .014 * math.sin(b), top[2] + .010 * r.random())
                for j in range(5): leaf(q, (math.cos(j * 1.257), math.sin(j * 1.257), .55), (0, 0, 1), .013, .0045, f, .1)
def main():
    G.start(); K.seed(33); r = random.Random(3)
    iron = K.iron(); Wd = K.wood("sash", "#2a2119", "#5a4a39", "#8d7d66", along=0, rough=.8); Wv = K.wood("sashv", "#2a2119", "#5a4a39", "#8d7d66", along=2, rough=.8)
    # glass: old, wavy, frosted from the corners
    q = K.Nodes("pane"); b = q.b; b.inputs["Base Color"].default_value = (.80, .90, .95, 1); b.inputs["Transmission Weight"].default_value = 1; b.inputs["IOR"].default_value = 1.05
    v = q.coords((1, 1, 1), "UV"); fr = q.noise(q.coords((1, 1, 1), "Object"), 3.4, 9, .72); q.link(q.ramp(fr, [(.42, (.04,) * 3), (.60, (.75,) * 3)]), b.inputs["Roughness"]); q.bump(q.noise(q.coords(), 14, 5, .7), .12, .01)
    K.MATS["pane"] = q.m
    x0, x1, yb, zt, ye = -2.6, 2.6, 3.15, 2.55, 1.95
    # the front of glass, standing; then the slope of glass over it
    nx, nz = 9, 3
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx; K.beam((x, yb, .78), (x, yb, 2.02), .05, .05, Wv); K.beam((x, yb, 2.02), (x, -.6, 3.15), .045, .06, Wd)
    for j in range(nz + 1): K.beam((x0, yb, .80 + j * .405), (x1, yb, .80 + j * .405), .05, .04, Wd)
    for j in range(5): K.beam((x0, yb - j * .85, 2.02 + j * .85 * .3013), (x1, yb - j * .85, 2.02 + j * .85 * .3013), .035, .035, Wd)
    K.mesh("glass", [(x0, yb + .005, .78), (x1, yb + .005, .78), (x1, yb + .005, 2.02), (x0, yb + .005, 2.02)], [(0, 1, 2, 3)], q.m, uv=[(0, 0), (1, 0), (1, 1), (0, 1)], soft=False)
    K.mesh("glass", [(x0, yb, 2.03), (x1, yb, 2.03), (x1, -.6, 3.16), (x0, -.6, 3.16)], [(0, 1, 2, 3)], q.m, uv=[(0, 0), (1, 0), (1, 1), (0, 1)], soft=False)
    K.wall((x0 - .2, yb + .02), (x1 + .2, yb + .02), .80, step=.02, sd=60, dust=.2)
    for s in (-1, 1): K.wall((s * (x1 + .05), -.6 if s < 0 else yb), (s * (x1 + .05), yb if s < 0 else -.6), 3.2, step=.025, sd=62 + s, dust=0, tones=("#3a352c", "#5d564a", "#7b7262"))
    # snow lying on the slope and against the panes
    U, T = np.meshgrid(np.linspace(x0, x1, 260), np.linspace(0, 1, 150)); hgt = .13 * K.smooth(-.10, .35, K.fbm(U * 1.1, T * 3.0, 5, 12) + .55 - T * 1.15)
    Y = yb - T * 3.75; Z = 2.05 + T * 3.75 * .3013 + hgt; keep = hgt[:-1, :-1] > .012
    K.mesh("snow", np.stack([U, Y, Z], -1).reshape(-1, 3), K.grid_faces(260, 150, keep), K.snowy("snow"), np.ones((260 * 150, 3)) * K.SNOW)
    U, T = np.meshgrid(np.linspace(-9, 9, 300), np.linspace(3.4, 40, 200)); Zs = .74 + .30 * K.fbm(U * .5, T * .4, 4, 14) + .03 * (T - 3) + .32 * K.smooth(4.4, 3.4, T)
    K.mesh("field", np.stack([U, T, Zs], -1).reshape(-1, 3), K.grid_faces(300, 200), K.snowy("snow"), np.ones((60000, 3)) * K.SNOW)
    for i in range(26): K.plant((3 + i % 3, 11.0, .5), (r.uniform(-16, 16), r.uniform(14, 34), .9), r.uniform(0, 6), r.uniform(.6, 1.1))
    # benches: beds of soil in boards along the glass, pots in front
    P = K.wood("bench", "#1d140d", "#46311f", "#73563a", along=0, rough=.75); soil = K.plain("soil", "#1d140d", .98, vary=.6, scale=60, bump=.9, dist=.01)
    clay = [K.plain("clay%d" % i, c, .85, vary=.3, scale=18, bump=.2) for i, c in enumerate(("#8a4a2c", "#7a4329", "#96583a"))]
    for y, z, d in ((2.72, .92, .62), (1.72, .66, .56)):
        K.plank((x0, y - d / 2, z), (x1, y - d / 2, z), .22, .03, up=(0, 1, 0), mat=P); K.plank((x0, y, z - .10), (x1, y, z - .10), d, .03, mat=P)
        U, T = np.meshgrid(np.linspace(x0, x1, 260), np.linspace(-d / 2 + .02, d / 2, 40)); K.mesh("soil", np.stack([U, y + T, z + .055 + .022 * K.fbm(U * 9, T * 9, 4, 5)], -1).reshape(-1, 3), K.grid_faces(260, 40), soil)
        for x in (-1.3, 0, 1.3): K.beam((x, y - d / 2 - .02, 0), (x, y - d / 2 - .02, z + .1), .07, .05, Wv)
    grow = (lambda t: r.uniform(.55, 1.0)) if LATE else (lambda t: r.choice((.08, .10, .11, .22, .36, .52, .55 + .4 * t)))
    for row, (y, z, h) in enumerate(((2.88, .97, .46), (2.62, .97, .36), (1.88, .71, .30), (1.62, .71, .24))):
        for i in range(17):
            x = x0 + .18 + i * .305 + r.uniform(-.03, .03); bed = int((x - x0) / 1.31)
            if row >= 2 and abs(x) < .0: continue
            herb((x, y + r.uniform(-.03, .03), z), h * r.uniform(.8, 1.1), r, (bed + row) % 4, grow(.5 if bed in (0, 3) else 0))
    lab = K.plain("labl", "#d5c8a4", .9, vary=.1); rd = K.plain("labr", "#c42a18", .7)
    for i in range(9):  # wooden slips stuck in the soil; the red-tipped ones are three stars
        x = x0 + .35 + i * .58; K.mesh("peg", R._box(x, 1.47, .80, .030, .004, .16), R.BOXF, lab, soft=False)
        if i % 3 == 0: K.mesh("peg", R._box(x, 1.4695, .865, .031, .006, .035), R.BOXF, rd, soft=False)
    for x, y, s, g in ((-1.75, 1.12, 1.25, .9), (-1.42, 1.02, .9, .5), (1.52, 1.08, 1.1, .7), (1.86, 1.16, 1.4, 1.0), (1.22, 1.00, .8, .3)):
        K.plank((x - .17, y, .56), (x + .17, y, .56), .3, .03, mat=P)
        K.lathe([(0, 0), (.058 * s, 0), (.078 * s, .11 * s), (.086 * s, .11 * s), (.088 * s, .135 * s), (.076 * s, .135 * s), (.072 * s, .115 * s), (0, .112 * s)], clay[int(s * 10) % 3], (x, y, .576), n=36)
        herb((x, y, .576 + .11 * s), .34 * s, r, int(s * 7) % 4, g if not LATE else 1.0)
    for x, y, z, s, g, k in ((-1.18, .98, 1.02, 1.5, .95, 0), (-.92, 1.02, 1.02, 1.0, .5, 2), (1.20, .98, 1.02, 1.6, 1.0, 1), (.94, 1.0, 1.02, .9, .35, 3)):  # close by, on the sill one stands at
        K.lathe([(0, 0), (.058 * s, 0), (.078 * s, .11 * s), (.086 * s, .11 * s), (.088 * s, .135 * s), (.076 * s, .135 * s), (.072 * s, .115 * s), (0, .112 * s)], clay[k % 3], (x, y, z), n=36); herb((x, y, z + .11 * s), .36 * s, r, k, 1.0 if LATE else g)
    K.plank((x0, 1.0, 1.0), (x1, 1.0, 1.0), .30, .035, mat=P)
    for m, V, F in BATCH.values(): K.mesh("leaves", V, F, m)
    if False: pass
    if LATE:
        for i in range(9): R.herbs((-2.0 + i * .52, 1.35 + .12 * (i % 2), 2.28), 13, .26, 50 + i, ("#5c5a34", "#6b6a3e", "#4b5236")[i % 3])
        K.tube([(x0, 1.4, 2.56), (x1, 1.4, 2.56)], .012, Wd, 8)
    K.lantern((-1.42, 2.18, 1.40), 1.1, "tent", hook=.75); K.lantern((1.42, 2.22, 1.44), 1.0, "tent", hook=.7)
    G.flames(4.2)
    G.sun((.35, .9, .55), 1.6 if not LATE else 3.6, MOON if not LATE else (1, .80, .60), 2); G.hide(G.lamp((0, .9, 1.9), 9, WARM, .3)); G.hide(G.area((0, 1.6, 2.3), (0, 2.3, .8), 16, (1, .70, .42), 4.4, .5))
    G.shoot("garden" + ("_late" if LATE else ""), (0, -.30, 1.74), (0, 2.75, 1.12), 72, exposure=.95, world=(.045, .075, .16) if not LATE else (.30, .36, .50))
main()
