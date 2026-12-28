"""What grows in the winter garden. Every plant is modelled once and then set down many times, turned and sized."""
import math, random
import numpy as np
from theme import *
UP = np.array((0, 0, 1.0))
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-9)
def leafmat(name, col, vein=.0, thin=.42, rough=.45, spot=None, light=1.55):
    if name in K.MATS: return K.MATS[name]
    q = K.Nodes(name); g = q.noise(q.coords(), 24, 3, .6); c = np.array(K.hexc(col))
    base = q.ramp(g, [(.28, tuple(c * .55)), (.72, tuple(np.minimum(1, c * 1.35)))])
    oi = q.n("ObjectInfo"); hue = q.n("HueSaturation"); q.link(base, hue.inputs["Color"]); q.link(q.math("ADD", q.math("MULTIPLY", oi.outputs["Random"], .05), .475), hue.inputs["Hue"]); q.link(q.math("ADD", q.math("MULTIPLY", oi.outputs["Random"], .55), .72), hue.inputs["Value"]); base = hue.outputs[0]
    if vein:
        sx = q.n("SeparateXYZ"); q.link(q.coords((1, 1, 1), "UV"), sx.inputs[0]); a = q.math("ABSOLUTE", sx.outputs[0]); s = q.math("SINE", q.math("MULTIPLY", q.math("SUBTRACT", sx.outputs[1], q.math("MULTIPLY", a, .30)), 46)); rib = q.math("MAXIMUM", q.math("GREATER_THAN", s, .93), q.math("LESS_THAN", a, .06))
        base = q.mix(base, tuple(np.minimum(1, c * 2.1 + .03)), q.math("MULTIPLY", rib, vein)); q.bump(q.math("MULTIPLY", rib, -1), .35, .004)
    q.link(base, q.b.inputs["Base Color"]); q.b.inputs["Roughness"].default_value = rough
    tr = q.n("BsdfTranslucent"); m2 = q.mix(base, tuple(np.minimum(1, c * light * 1.5)), .5); q.link(m2, tr.inputs["Color"]); mx = q.n("MixShader"); mx.inputs[0].default_value = thin
    out = next(x for x in q.t.nodes if x.type == "OUTPUT_MATERIAL"); q.link(q.b.outputs[0], mx.inputs[1]); q.link(tr.outputs[0], mx.inputs[2]); q.link(mx.outputs[0], out.inputs[0])
    K.MATS[name] = q.m; return q.m
class Plant:
    """Collects the parts of one plant, then sets it down as often as one likes."""
    young = 0  # early in the year: everything smaller, and a third of it not there yet
    def __init__(self): self.B, self.made = {}, None
    def add(self, m, V, F, uv=None):
        q = self.B.setdefault(m.name, (m, [], [], [])); o = len(q[1]); q[1].extend(V); q[2].extend(tuple(o + i for i in f) for f in F); q[3].extend(uv or [(0, 0)] * len(V))
    def leaf(self, p, d, L, w, m, droop=.4, fold=.25, up=UP, n=7, shape="oval", wave=0.0):
        d = unit(d); s = np.cross(d, up); s = unit(s); u = unit(np.cross(s, d)); V, T = [], []; p = np.asarray(p, float)
        for i in range(n):
            t = i / (n - 1)
            wd = w * {"oval": math.sin(math.pi * min(1, t * .92 + .06)) ** .8 * (1 - .25 * t), "lance": math.sin(math.pi * (t * .95 + .03)) ** .75 * (1 - .45 * t), "heart": (math.sin(math.pi * min(1, t * .86 + .14)) ** .55) * (1 - .55 * t ** 2), "round": math.sqrt(max(0, 1 - (2 * t - 1) ** 2)) + .02, "petal": (t * 1.02 + .12) ** .6 * math.sqrt(max(0, 1 - t ** 5)) + .01}[shape]
            c = p + d * L * t - UP * L * droop * t * t; wv = wave * w * math.sin(t * 17 + p[0] * 40)
            V += [tuple(c - s * wd + u * (wd * fold + wv)), tuple(c), tuple(c + s * wd + u * (wd * fold - wv))]; T += [(-1, t), (0, t), (1, t)]
        self.add(m, V, [(3 * i + a, 3 * i + a + 1, 3 * i + a + 4, 3 * i + a + 3) for i in range(n - 1) for a in (0, 1)], T)
    def stalk(self, pts, r, m, taper=.5, k=5):
        P = np.asarray(pts, float); n = len(P); V = []
        for i in range(n):
            d = unit(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]); a = unit(np.cross(d, (.3, .9, .2))); b = np.cross(d, a); q = r * (1 - (1 - taper) * i / (n - 1))
            V += [tuple(P[i] + q * (a * math.cos(j * 2 * math.pi / k) + b * math.sin(j * 2 * math.pi / k))) for j in range(k)]
        self.add(m, V, [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)])
    def ball(self, p, r, m, sq=1.0, k=7, h=4, axis=UP):
        a = unit(axis); b = unit(np.cross(a, (.31, .87, .2))); c = np.cross(a, b); V = []
        for i in range(h + 1):
            t = math.pi * i / h; V += [tuple(np.asarray(p) + a * r * sq * math.cos(t) + r * math.sin(t) * (b * math.cos(j * 2 * math.pi / k) + c * math.sin(j * 2 * math.pi / k))) for j in range(k)]
        self.add(m, V, [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(h) for j in range(k)])
    def bell(self, p, d, L, r, m, k=8):
        d = unit(d); a = unit(np.cross(d, (.3, .2, .9))); b = np.cross(d, a); V = []; prof = ((0, .25), (.18, .62), (.6, .82), (.9, 1.05), (1.0, 1.32))
        for t, q in prof: V += [tuple(np.asarray(p) + d * L * t + r * q * (a * math.cos(j * 2 * math.pi / k) + b * math.sin(j * 2 * math.pi / k))) for j in range(k)]
        self.add(m, V, [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(prof) - 1) for j in range(k)])
    def daisy(self, p, d, r, petals, eye, n=13, cup=.12):
        d = unit(d); a = unit(np.cross(d, (.3, .9, .2))); b = np.cross(d, a)
        for i in range(n): q = i * 2 * math.pi / n; self.leaf(np.asarray(p) + d * .001, a * math.cos(q) + b * math.sin(q) + d * cup, r, r * 1.9 / n, petals, .10, .1, up=d, n=4, shape="petal")
        self.ball(np.asarray(p) + d * r * .06, r * .30, eye, .7, 8, 4, d)
    def put(self, at, rot=0.0, s=1.0, tilt=(0, 0), group="plant", keep=False):
        if Plant.young and any(at) and not keep:
            if (int(abs(at[0] * 977 + at[1] * 613)) % 10) < 3: return
            s = s * Plant.young * (.75 + .5 * ((int(abs(at[1] * 1511)) % 100) / 100))
        if self.made is None:
            self.made = []
            for m, V, F, T in self.B.values():
                o = K.mesh("plant", V, F, m, uv=T); self.made.append(o.data); K.SCENE.collection.objects.unlink(o); bpy.data.objects.remove(o)
            self.B = {}
        for me in self.made:
            o = bpy.data.objects.new("plant", me); o.location, o.rotation_euler, o.scale = at, (tilt[0], tilt[1], rot), (s,) * 3 if np.isscalar(s) else s; K.put(o, group)
def bend(a, lean, H, n=6, curl=1.6):
    """A stem that leaves the ground upright and leans out."""
    return [np.array((H * lean * (i / n) ** curl * math.cos(a), H * lean * (i / n) ** curl * math.sin(a), H * (i / n) * (1 - .12 * lean * (i / n)))) for i in range(n + 1)]
def G_(k): return {"stem": leafmat("stem", "#5f7436", thin=.1), "dark": leafmat("dark", "#2f5a2c", 0, .34), "fern": leafmat("fern", "#4c7d2e", 0, .45), "sage": leafmat("sage", "#8b9d78", .25, .25, .7), "mint": leafmat("mint", "#4d8a34", .35), "big": leafmat("big", "#38692f", .55, .40, .38), "lime": leafmat("lime", "#86a83c", .3, .5), "vine": leafmat("vine", "#3f7431", .4, .45), "ivy": leafmat("ivy", "#2e5433", .6, .25, .35),
              "lemonleaf": leafmat("lemonleaf", "#35662a", .35, .3, .30), "lavleaf": leafmat("lavleaf", "#76896a", 0, .25, .7), "white": leafmat("white", "#e9e4d6", 0, .4, .6, light=1.0), "yolk": leafmat("yolk", "#d99a1e", 0, .1, .8), "orange": leafmat("orange", "#e07a1c", 0, .45, .5, light=1.2), "purple": leafmat("purple", "#7d5bb0", 0, .35, .6), "fox": leafmat("fox", "#b0568c", 0, .45, .5, light=1.3), "cream": leafmat("cream", "#efe2b8", 0, .5, .5, light=1.0),
              "red": leafmat("red", "#a92c26", 0, .35, .5, light=1.2), "blue": leafmat("blue", "#4f6fc0", 0, .4, .5, light=1.3), "lemon": K.plain("lemonskin", "#e3b926", .42, vary=.12, scale=60, bump=.25, dist=.002), "bark": K.wood("twigb", "#2a2016", "#54442f", "#7a684a", along=2)}[k]
def fern(r, n=13, L=.62):
    P = Plant()
    for i in range(n):
        a = i * 2.4 + r.uniform(-.3, .3); l = L * r.uniform(.7, 1.1); up = r.uniform(.55, 1.15); m = 17; X = []
        for j in range(m + 1): t = j / m; X.append(np.array((l * t * math.cos(a) * (1.15 - .25 * up), l * t * math.sin(a) * (1.15 - .25 * up), l * (up * t - .92 * t ** 2.2))))
        P.stalk(X, .0028, G_("stem"), .3, 4)
        for j in range(2, m + 1):
            d = unit(X[j] - X[j - 1]); s = unit(np.cross(d, UP)); t = j / m; w = l * .30 * math.sin(math.pi * min(1, t * .80 + .20)) ** .9 + .006
            for q in (-1, 1): P.leaf(X[j], s * q + d * .45, w, w * .17, G_("fern"), .28, .1, n=4, shape="lance")
    return P
def bush(r, leaf, H=.34, stems=9, L=.07, W=.45, pairs=8, lean=.55, shape="oval", flower=None, top=1):
    """Upright stems with leaves in pairs; flower(P, tip, direction) sets what blooms on each."""
    P = Plant()
    for i in range(stems):
        a = i * 2.4 + r.uniform(-.4, .4); h = H * r.uniform(.7, 1.1); X = bend(a, r.uniform(.12, lean), h); P.stalk(X, .0032, G_("stem"), .45, 4)
        for j in range(pairs):
            t = .16 + .84 * j / (pairs - 1); k = min(int(t * (len(X) - 1)), len(X) - 2); p = X[k] + (X[k + 1] - X[k]) * (t * (len(X) - 1) - k); l = L * (1.2 - .65 * t) * r.uniform(.8, 1.15)
            for q in (0, math.pi): b = j * 1.57 + q + a + r.uniform(-.25, .25); P.leaf(p, (math.cos(b), math.sin(b), .55 - .3 * (1 - t)), l, l * W, leaf, .45, .28, n=6, shape=shape)
        if flower and r.random() < top: flower(P, X[-1], unit(X[-1] - X[-2]), r)
    return P
def rosette(r, leaf, n=16, L=.22, W=.26, up=.75, shape="lance", droop=.7, wave=0.0):
    P = Plant()
    for i in range(n): a = i * 2.4; k = 1 - i / n * .55; P.leaf((.01 * math.cos(a), .01 * math.sin(a), .01), (math.cos(a), math.sin(a), up * (1.4 - k)), L * k * r.uniform(.85, 1.15) * 1.1, L * k * W, leaf, droop * k, .30, n=8, shape=shape, wave=wave)
    return P
def foxglove(r, H=.95, bloom=1.0, col="fox"):
    P = rosette(r, G_("mint"), 15, .30, .24, .8, "oval", .8); X = bend(r.uniform(0, 6), .10, H, 9); P.stalk(X, .006, G_("stem"), .4, 6)
    for j in range(8): a = j * 2.4; p = X[1 + j // 3]; P.leaf(p + UP * .02 * j, (math.cos(a), math.sin(a), .5), .16 - .012 * j, .036, G_("mint"), .6, .25)
    n = int(34 * bloom)
    for j in range(34):
        t = .40 + .58 * j / 34; f = t * 9; k = min(int(f), 8); p = X[k] + (X[k + 1] - X[k]) * (f - k); a = j * 2.1 + r.uniform(-.3, .3); s = 1 - .72 * (j / 34)
        if j < n and s > .3: P.bell(p, (math.cos(a), math.sin(a), -.55), .052 * s + .008, .0135 * s + .003, G_(col), 7)
        else: P.ball(p + np.array((math.cos(a), math.sin(a), .1)) * .012, .006, G_("lime"), 1.4, 5, 3)
    return P
def daisy_(size=.022, petals="white", n=13):
    def f(P, p, d, r): P.daisy(p, d + np.array((r.uniform(-.35, .35), r.uniform(-.55, .1), .2)), size * r.uniform(.85, 1.15), G_(petals), G_("yolk"), n)
    return f
def marigold(P, p, d, r):
    for k, (n, s) in enumerate(((14, 1), (12, .78), (9, .5))): P.daisy(p + d * .003 * k, d + np.array((r.uniform(-.1, .1), -.35, .2)), .030 * s, G_("orange"), G_("yolk"), n, .12 + .3 * k)
def spike(P, p, d, r):
    for j in range(16):
        a = j * 2.4; q = p + d * (.004 * j) + np.array((math.cos(a), math.sin(a), 0)) * .0048 * (1 - j / 20); P.ball(q, .0042 * (1 - j / 26), G_("purple"), 1.5, 5, 3, d)
def lavender(r, bloom=1): return bush(r, G_("lavleaf"), .36, 26, .042, .11, 7, .55, "lance", spike if bloom else None, bloom)
def clover(P, p, d, r):
    for j in range(7): a = j * .9; P.leaf(p, (math.cos(a), math.sin(a), 1.0), .014, .005, G_("blue"), .1, .2, n=4, shape="petal")
def nasturtium(r, arms=11, L=.75, bloom=.35, hang=1.0):
    """Round leaves on long arms that spill over the edge of whatever holds them."""
    P = Plant()
    for i in range(arms):
        a = i * 2.4 + r.uniform(-.3, .3); l = L * r.uniform(.45, 1.1); n = 14; X = []
        for j in range(n + 1): t = j / n; o = .16 * (1 - math.exp(-4 * t)) + .05 * t; X.append(np.array((o * math.cos(a + .5 * t), o * math.sin(a + .5 * t), .07 * math.sin(math.pi * min(1, t * 2.2)) - hang * l * t ** 1.35)))
        P.stalk(X, .0024, G_("stem"), .4, 4)
        for j in range(1, n + 1):
            b = r.uniform(0, 6.28); out = unit((math.cos(b), math.sin(b), .9)); q = X[j] + out * r.uniform(.018, .045); s = .034 * r.uniform(.7, 1.25) * (1.1 - .35 * j / n); P.stalk([X[j], q], .0011, G_("stem"), .8, 3)
            h = unit((math.cos(b) * .8, math.sin(b) * .8, .55)); e = unit(np.cross(h, (.2, .9, .3))); P.leaf(q - e * s, e, 2 * s, s, G_("lime" if (i + j) % 3 else "mint"), .05, .12, up=h, n=7, shape="round")
            if r.random() < bloom * .5: P.daisy(q + out * .02, out + np.array((0, -.7, 0)), .024, G_("orange" if r.random() < .7 else "red"), G_("yolk"), 5, .5)
    return P
def lemon_tree(r, H=1.25, crown=.42, fruit=0, full=1.0):
    P = Plant(); T = [np.array((.02 * math.sin(i * 1.3), .015 * math.cos(i * 1.7), H * .62 * i / 5)) for i in range(6)]; P.stalk(T, .020, G_("bark"), .7, 7); c = np.array((0, 0, H * .62 + crown * .72))
    for i in range(46):
        a, z = i * 2.4, -.75 + 1.65 * (i + .5) / 46; q = math.sqrt(max(0, 1 - z * z)); e = c + crown * np.array((q * math.cos(a), q * math.sin(a), z * .88)) * r.uniform(.72, 1.05); m = T[-1] + (e - T[-1]) * .5 + np.array((0, 0, .05)); P.stalk([T[-1], m, e], .0045, G_("bark"), .3, 4)
        for j in range(21):
            if full < 1 and r.random() > full: continue
            t = .34 + .66 * j / 20; p = (1 - t) ** 2 * T[-1] + 2 * t * (1 - t) * m + t * t * e; b = j * 2.4 + a; o = unit(p - c + 1e-3); P.leaf(p, o * .6 + np.array((math.cos(b), math.sin(b), .3)), .092 * r.uniform(.7, 1.2), .024, G_("lemonleaf"), .45, .30, n=6, shape="lance")
        if i < fruit * 2 and i % 2 == 0: f = e * .86 + c * .14 - UP * .05; P.stalk([f + UP * .06, f], .0016, G_("stem"), 1, 3); P.ball(f, .026, G_("lemon"), 1.28, 12, 9)
        elif i % 5 == 0 and fruit: P.daisy(e, e - c, .014, G_("white"), G_("yolk"), 5, .3)
    return P
def vine(r, path, leaf="vine", step=.040, size=.052, flower=None, bloom=.0, hang=0.0, shape="heart", spread=.05):
    """Leaves along a path; now and then a runner hangs down from it."""
    P = Plant(); X = np.asarray(path, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; at = lambda s: np.array([np.interp(s, d, X[:, i]) for i in range(3)])  # noqa: E731
    twist = [at(s) + .012 * np.array((math.sin(s * 9), math.cos(s * 8), math.sin(s * 11))) for s in np.linspace(0, d[-1], max(4, int(d[-1] / .06)))]; P.stalk(twist, .0045, G_("bark"), .5, 5); s = 0
    while s < d[-1]:
        p = at(s); b = r.uniform(0, 6.28); o = np.array((math.cos(b), math.sin(b), r.uniform(-.5, .5))) * r.uniform(.3, 1) * spread; l = size * r.uniform(.6, 1.25); q = p + o; P.stalk([p, q], .0011, G_("stem"), 1, 3); P.leaf(q, unit(o) + np.array((0, -.35, -.75)), l, l * .55, G_(leaf), .25, .22, up=unit((0, -1, .6)), n=6, shape=shape)
        if flower and r.random() < bloom: P.daisy(q + np.array((0, -.02, .01)), (r.uniform(-.5, .5), -1, .1), .019, G_(flower), G_("yolk"), 5, .25)
        if hang and r.random() < .085:
            L = hang * r.uniform(.3, 1.0); m = max(1, int(L / .032)); Y = [p + np.array((.03 * math.sin(i * .5 + b), .03 * math.cos(i * .4 + b), -L * i / m)) for i in range(m + 1)]; P.stalk(Y, .0022, G_("stem"), .3, 4)
            for i in range(1, m + 1): c = i * 2.4; w = size * .85 * (1.05 - .5 * i / m) * r.uniform(.7, 1.15); P.leaf(Y[i], (math.cos(c), math.sin(c), -.35), w, w * .55, G_(leaf), .5, .22, n=6, shape=shape)
        s += step * r.uniform(.6, 1.3)
    return P
def moss(r, L=.5, n=420, col="lime", W=.10):
    P = Plant()
    for _ in range(n): x, y = r.uniform(-L / 2, L / 2), r.uniform(-W, W); a = r.uniform(0, 6.28); P.leaf((x, y, .012 * r.random()), (math.cos(a), math.sin(a), r.uniform(.4, 1.4)), r.uniform(.014, .030), .006, G_(col), .3, .2, n=4)
    return P
if __name__ == "__main__":  # a row of each, to look at
    start(); r = random.Random(4); K.mesh("f", [(-4, -2, 0), (4, -2, 0), (4, 3, 0), (-4, 3, 0)], [(0, 1, 2, 3)], K.plain("soil", "#3a2c20", .9))
    row = [fern(r), foxglove(r), bush(r, G_("mint"), .30, 10, .075, .5), bush(r, G_("sage"), .30, 9, .09, .34), lavender(r), bush(r, G_("fern"), .32, 16, .05, .10, 9, .7, "lance", daisy_()), bush(r, G_("mint"), .26, 9, .10, .30, 7, .7, "lance", marigold), rosette(r, G_("big"), 11, .42, .42, .9, "oval", .7, .08)]
    for i, p in enumerate(row): p.put((-1.95 + i * .56, .6, 0), r.uniform(0, 6))
    nasturtium(r).put((-1.3, 1.6, 1.25)); lemon_tree(r, fruit=9).put((.1, 1.5, .25)); vine(r, [(-2.4, 1.9, 1.75), (0, 1.9, 1.62), (2.4, 1.9, 1.75)], hang=.7, flower="white", bloom=.12).put((0, 0, 0)); vine(r, [(1.6, 1.8, 0), (1.5, 1.8, .7), (1.65, 1.8, 1.5)], "ivy", .03, .06).put((0, 0, 0)); moss(r).put((1.2, .0, 0))
    area((-1.5, -1.5, 2.8), (0, .8, .5), 90, (1, .85, .66), 1.5, 1.5, "warm"); area((2, 3.2, 2.2), (0, .8, .6), 60, (.6, .75, 1), 2, 2, "cold")
    shoot("plants", (0, -1.75, 1.15), (0, 1.0, .78), 74, ["warm", "cold"], samples=40, world=(.05, .06, .09))
