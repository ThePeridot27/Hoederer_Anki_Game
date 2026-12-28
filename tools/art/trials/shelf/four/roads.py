"""What lies behind the wagon: sixteen places on the way, four for each quarter. Seen through the opening only, so everything stands within
twelve degrees either side of the road and nothing nearer than fourteen metres. Lit by three white lights (the open sky, a low sun or moon, and whatever burns
there), which the page colours for the hour.      python roads.py burnt [field wood graves | farm bridge marsh tower | forest lake pass mill | village meadow sea feast]"""
import random, sys
from theme import *; from plants import Plant, leafmat, bend, G_, unit
from kit import fbm, smooth, beam, plank, tube, rope, plain, wood, cloth, sheet, lump, log
NAME = sys.argv[1]; r = random.Random(sum(map(ord, NAME)) * 7)
f1 = lambda h: (lambda x, y: float(h(np.array(float(x)), np.array(float(y)))))  # noqa: E731
hx = lambda h: np.array(K.hexc(h))  # noqa: E731
def way(y, a=1.0): y = np.asarray(y, float); return a * (1.7 * np.sin((y - 12) / 15.0) * smooth(12, 34, y) + 1.6 * np.sin(y / 31.0 + 1) * smooth(40, 90, y))
def land(h, dirt="#4a4034", k=None, far=420, a=1.0, road=True, mat=None, base=None, near=5.5, wide=.46, ruts=.62):
    """Ground from the wagon to the far end. k: how much of the ground shows through the snow."""
    T, Y = np.meshgrid(np.linspace(-1, 1, 460), near + far * np.linspace(0, 1, 760) ** 2.2); X = T * wide * (Y + 4); Z = h(X, Y); d = X - way(Y, a); c = np.zeros_like(X) if k is None else np.clip(k(X, Y), 0, 1)
    if road:
        n = smooth(150, 40, Y); rut = np.exp(-((np.abs(d) - .74) / (.12 + .0022 * Y)) ** 2) * n; mid = np.exp(-(d / .36) ** 2) * (fbm(X * 3, Y * 2, 3, 6) > 0) * n; Z = Z - .15 * rut - .05 * mid; c = np.maximum(c, ruts * rut + .38 * mid + .22 * np.exp(-(d / 1.2) ** 2) * n * (fbm(X * 2, Y * .7, 4, 9) > -.1))
    b = K.SNOW if base is None else hx(base); g = (.80 + .45 * fbm(X * .8, Y * .5, 5, 17))[..., None]; C = b * (1 - c[..., None]) + hx(dirt) * g * c[..., None]
    if base is not None: C = C * (.75 + .5 * fbm(X * 2.2, Y * 1.4, 5, 18))[..., None]
    K.mesh("land", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(460, 760), mat or K.snowy("snow"), np.clip(C, .003, 1).reshape(-1, 3))
def ridge(y0, y1, high, low, sd, rock="#2a2e33", kr=.8, trees=.7, wide=.55):
    n, m = 620, 260; X, Y = np.meshgrid(np.linspace(-wide * y1, wide * y1, n), np.linspace(y0, y1, m)); k = smooth(y0, y0 + .8 * (y1 - y0), Y); q = 260 / y1
    rid = 1 - np.abs(fbm(X * .021 * q + 3, Y * .018 * q, 5, sd)) * 2.1; rid2 = 1 - np.abs(fbm(X * .07 * q, Y * .055 * q, 5, sd + 6)) * 2.0; Z = -low + high * k * (.45 + .55 * rid) + .16 * high * k * rid2 + .05 * high * fbm(X * .17 * q, Y * .17 * q, 4, 9) * k
    gx, gy = np.gradient(Z, axis=1) / (2 * wide * y1 / n), np.gradient(Z, axis=0) / ((y1 - y0) / m); st = np.hypot(gx, gy); rk = np.clip(smooth(.34, .75, st + .26 * fbm(X * .15 * q, Y * .15 * q, 5, 12)), 0, 1) * kr; tr = np.clip(smooth(-.06, .16, fbm(X * .075 * q, Y * .075 * q, 5, 14)) * smooth(.36 * high, .08 * high, Z + low - .25 * high * k), 0, 1) * trees; c = np.maximum(rk, tr)[..., None]
    K.mesh("ridge", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(n, m), K.painted("far", grain=.05, bump=0), (K.SNOW * .92 * (1 - c) + hx(rock) * c).reshape(-1, 3))
FIR = ((3, 9.0, .45), (4, 12.0, .45), (5, 14.0, .45), (6, 10.0, .45), (7, 15.0, .45))
def firs(n, h, y0, y1, keep, s=(.7, 1.1), p=1.5):
    g, c, t = f1(h), 0, 0
    while c < n and t < n * 60:
        t += 1; y = y0 + (y1 - y0) * r.random() ** p; x = r.uniform(-1, 1) * (y * .30 + 3)
        if not keep(x, y): continue
        K.plant(FIR[c % 5], (x, y, g(x, y) - .35), r.uniform(0, 6.28), r.uniform(*s)); c += 1
def bare(H, sd, col="bark", thick=.030, crook=.35, depth=4, leaf=None, up=.55):
    """A tree without leaves, bent the way the wind has bent it."""
    q = random.Random(sd); P = Plant(); m = {"bark": wood("deadb", "#0f0c0a", "#241d17", "#40362c", along=2), "birch": plain("birch", "#c9c4b6", .8, vary=.55, scale=9, bump=.3)}[col]
    def grow(p, d, L, w, k):
        X = [np.array(p)]; n = 6
        for i in range(n): d = unit(d + np.array([q.uniform(-1, 1) for _ in range(3)]) * crook * .55 + np.array((0, 0, .10 * up))); X.append(X[-1] + d * L / n)
        P.stalk(X, w, m, .55 if k else .2, 7 if k == depth else 5 if k > 1 else 3)
        if leaf and k <= 1:
            for x in X[1:]: a = q.uniform(0, 6.28); P.leaf(x, (math.cos(a), math.sin(a), -.2), .13, .055, leaf, .3, .2, n=4)
        if k:
            for i in range(q.randint(3, 4) + (k == depth) * 2): j = q.randint(2, n); a = q.uniform(0, 6.28); e = unit(d * up + np.array((math.cos(a), math.sin(a), q.uniform(-.15, .8))) * .9); grow(X[j], e, L * q.uniform(.45, .75), w * (.62 if j < n else .55), k - 1)
    grow((0, 0, -.3), np.array((0, 0, 1.0)), H * .5, H * thick, depth); return P
def box(x, y, z, w, d, h, m, a=0.0, name="box"):
    c, s = math.cos(a), math.sin(a); V = [(x + u * c - v * s, y + u * s + v * c, z + q) for q in (0, h) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    return K.mesh(name, V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], m, soft=False)
def lit(P, col=(1, .50, .17), power=6, name="win"):
    o = K.mesh(name, P, [tuple(range(len(P)))], glow("%s%d" % (name, power), col, power), soft=False); o.lightgroup = "lamps"; return o
WALLS = lambda: [plain("tw%d" % i, c, .95, vary=.35, scale=1.5, bump=.3) for i, c in enumerate(("#4b3a2b", "#5c4a38", "#3a3029", "#6a5a48"))]  # noqa: E731
def worn_roof(q, w, d, h, rise, snow, worn, sd):
    """Nobody has looked after it: boards show where the snow has slid off, laths stick out, ice hangs from the eaves."""
    bd = [wood("oldroof%d" % i, *c, along=1) for i, c in enumerate((("#1c1714", "#3a302a", "#5d5046"), ("#17120f", "#302722", "#4f433a")))]; H = lambda t: h + rise * (1 - abs(t) * (1 + 1.4 / d))  # noqa: E731
    for s in (-1, 1):
        for i in range(int((w + 1) / .34)):
            u = -w / 2 - .5 + .17 + i * .34; a, b = r.uniform(0, .04), 1 + r.uniform(-.05, .03); (r.random() > .04) and plank(q(u, s * a * (d / 2 + .7), H(a) + .05), q(u + r.uniform(-.03, .03), s * b * (d / 2 + .7), H(b) + .05), .32, .05, up=(0, -s * .8, .6), mat=bd[i % 2])
    n, m = 110, 90; U, T = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m)); uu, vv = U * (w / 2 + .5), T * (d / 2 + .7); f = fbm(uu * .55 + sd, vv * .8, 5, 6) + .10 * fbm(uu * 2.8, vv * .5 + sd, 3, 2); th = snow * (1 - np.abs(T) ** 8) * smooth(-.34 + worn, .12 + worn, f + .30 * (1 - np.abs(T))) ; zz = h + rise * (1 - np.abs(T) * (1 + 1.4 / d)) + .06 + th * (1 + .25 * fbm(uu * 3, vv * 3, 3, 4)); P = np.array([[q(a, b, c) for a, b, c in zip(A, B, C)] for A, B, C in zip(uu, vv, zz)]); K.mesh("roof", P.reshape(-1, 3), K.grid_faces(n, m, (th > .035)[:-1, :-1]), K.snowy("snow"), np.ones((n * m, 3)) * K.SNOW)
    ic = K.ice("icicle") if hasattr(K, "ice") else plain("icicle", "#b9c6d4", .2)
    for i in range(int(w * 5)): u, L = r.uniform(-w / 2 - .4, w / 2 + .4), r.uniform(.12, .55) * r.random() + .08; e = H(1) - .02; o = q(u, -(d / 2 + .7), e); K.mesh("icicle", [(o[0] + .025 * math.cos(a), o[1] + .025 * math.sin(a), o[2]) for a in (0, 1.57, 3.14, 4.71)] + [(o[0], o[1], o[2] - L)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], ic)
def house(x, y, an, w, d, h, rise, m, z, light=0.6, door=None, big=False, roof=True, power=6, snow=.34, worn=0):
    """Timber, a steep roof under snow, a chimney. door: "open" is black inside, "lit" isn't. Its front looks towards the wagon when an is 0."""
    q = lambda u, v, zz: (x + math.cos(an) * u - math.sin(an) * v, y + math.sin(an) * u + math.cos(an) * v, z + zz)  # noqa: E731
    K.mesh("house", [q(-w / 2, -d / 2, -2), q(w / 2, -d / 2, -2), q(w / 2, d / 2, -2), q(-w / 2, d / 2, -2), q(-w / 2, -d / 2, h), q(w / 2, -d / 2, h), q(w / 2, d / 2, h), q(-w / 2, d / 2, h)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, soft=False)
    K.mesh("gable", [q(-w / 2, -d / 2, h), q(-w / 2, d / 2, h), q(-w / 2, 0, h + rise), q(w / 2, -d / 2, h), q(w / 2, d / 2, h), q(w / 2, 0, h + rise)], [(0, 1, 2), (3, 5, 4)], m, soft=False); tm = wood("frame", "#140e0a", "#2c2018", "#4a382a", along=2)
    for u in np.linspace(-w / 2, w / 2, 4 if not big else 5): beam(q(u, -d / 2 - .03, -.3), q(u, -d / 2 - .03, h), .16, .10, tm)
    for zz in (.12, h * .5, h - .08): beam(q(-w / 2 - .05, -d / 2 - .04, zz), q(w / 2 + .05, -d / 2 - .04, zz), .14, .10, tm)
    if roof:
        U, T = np.meshgrid(np.linspace(-1, 1, 24), np.linspace(-1, 1, 25)); uu, vv = U * (w / 2 + .5), T * (d / 2 + .7); zz = h + rise * (1 - np.abs(T) * (1 + 1.4 / d)) + snow * (1 - np.abs(T) ** 6) + .10 * fbm(uu + x, vv + y, 3, 4); K.mesh("roof", np.stack([x + math.cos(an) * uu - math.sin(an) * vv, y + math.sin(an) * uu + math.cos(an) * vv, z + zz], -1).reshape(-1, 3), K.grid_faces(24, 25), K.snowy("snow"), np.ones((600, 3)) * K.SNOW) if not worn else worn_roof(q, w, d, h, rise, snow, worn, x + y)
        for s in (-1, 1): beam(q(-w / 2 - .5, s * (d / 2 + .7), h - rise * 1.4 / d + .02), q(w / 2 + .5, s * (d / 2 + .7), h - rise * 1.4 / d + .02), .12, .16, tm)
        cx = r.uniform(.12, .32) * w * r.choice((-1, 1)); st = plain("farstone", "#565049", .95, vary=.4, scale=.8, bump=.3); beam(q(cx, .4, h + rise * .5), q(cx, .4, h + rise + 1.3), .9, .8, st); mark("smoke%d" % sum(k.startswith("smoke") for k in K.LIGHTS.get("marks", {})), q(cx, .4, h + rise + 1.6))
    for e in (-1, 1):  # the gable ends: timber, a window or two, one under the roof
        ue = e * (w / 2 + .04); [beam(q(ue, v, -.3), q(ue, v, h + (rise * (1 - abs(v) / (d / 2))) - .1), .15, .10, tm) for v in (-d / 2 + .05, -d * .17, d * .17, d / 2 - .05)]; [beam(q(ue, -d / 2, zz), q(ue, d / 2, zz), .10, .15, tm) for zz in (.12, h * .5, h)]; [beam(q(ue, sg * d / 2, h - .05), q(ue, 0, h + rise - .1), .10, .17, tm) for sg in (-1, 1)]
        for v, zz, s_ in ((-d * .33, h * .55, .34), (d * .33, h * .55, .34), (0, h + rise * .30, .30)):
            P = [q(ue + e * .03, v - s_ * e, zz - .40), q(ue + e * .03, v + s_ * e, zz - .40), q(ue + e * .03, v + s_ * e, zz + .40), q(ue + e * .03, v - s_ * e, zz + .40)]; lit(P, power=power) if r.random() < light * .85 else K.mesh("pane", P, [(0, 1, 2, 3)], plain("darkpane", "#0a0b0d", .4), soft=False); beam(q(ue + e * .05, v, zz - .4), q(ue + e * .05, v, zz + .4), .05, .04, tm); beam(q(ue + e * .05, v - s_, zz), q(ue + e * .05, v + s_, zz), .05, .04, tm)
    v0 = -d / 2 - .06; n = 3 if big else 2; dark = plain("darkpane", "#0a0b0d", .4)
    for i, u in enumerate(np.linspace(-w / 2 + .17 * w, w / 2 - .17 * w, n)):
        if door and i == n - 1: continue
        P = [q(u - .36, v0, h * .52 - .42), q(u + .36, v0, h * .52 - .42), q(u + .36, v0, h * .52 + .42), q(u - .36, v0, h * .52 + .42)]; lit(P, power=power) if r.random() < light else K.mesh("pane", P, [(0, 1, 2, 3)], dark, soft=False); beam(q(u, v0 - .02, h * .52 - .42), q(u, v0 - .02, h * .52 + .42), .05, .04, tm); beam(q(u - .36, v0 - .02, h * .52), q(u + .36, v0 - .02, h * .52), .05, .04, tm)
    if door:
        u = w / 2 - .20 * w; P = [q(u - .48, v0 - .01, 0), q(u + .48, v0 - .01, 0), q(u + .48, v0 - .01, 1.95), q(u - .48, v0 - .01, 1.95)]; lit(P, power=4) if door == "lit" else K.mesh("door", P, [(0, 1, 2, 3)], plain("hole", "#020202", 1), soft=False); a = 1.9; plank(q(u + .48, v0 - .02, .02), q(u + .48, v0 - .02, 1.95), .02, .02, mat=tm)
        for i in range(4): e = .12 + i * .24; plank(q(u + .48 + e * math.cos(1.15) * .9, v0 - .02 - e * math.sin(1.15), .04), q(u + .48 + e * math.cos(1.15) * .9, v0 - .02 - e * math.sin(1.15), 1.92), .23, .05, up=(math.sin(an + 1.15), -math.cos(an + 1.15), 0), mat=tm); mark("door", q(u, v0, 1.0))
    return q
def ruin(x, y, z, a, s=1.0):
    """What a fire leaves of a house: the chimney, posts, a corner of a wall, beams that fell in."""
    ch = wood("char", "#050404", "#100d0b", "#241d18", along=2); st = plain("sootst", "#3b3632", .95, vary=.5, scale=2.2, bump=.5, dist=.03); c, n = math.cos(a), math.sin(a); q = lambda u, v, zz: (x + s * (u * c - v * n), y + s * (u * n + v * c), z + s * zz)  # noqa: E731
    beam(q(1.2, .6, -.4), q(1.2, .6, 1.7), 1.5 * s, 1.1 * s, st); beam(q(1.2, .6, 1.6), q(1.23, .62, 5.6 + r.uniform(-.8, .6)), .82 * s, .74 * s, st)
    for u in np.linspace(-3, 3, 7):
        for v in (-2.2, 2.2):
            if r.random() < .80: H = r.uniform(.5, 3.0); beam(q(u, v, -.4), q(u + r.uniform(-.25, .25), v + r.uniform(-.2, .2), H), .22 * s, .20 * s, ch)
    for i in range(7): u, v = r.uniform(-3, 3), r.uniform(-2, 2); beam(q(u, v, .05), q(u + r.uniform(-2.2, 2.2), v + r.uniform(-1.6, 1.6), r.uniform(.3, 2.6)), .17 * s, .15 * s, ch)
    for i in range(3): beam(q(-3, -2.25, .3 + .32 * i), q(-3 + r.uniform(1.2, 3.4), -2.25, .3 + .32 * i), .10 * s, .30 * s, ch)
    for i in range(26): lump(q(r.gauss(0, 1.6), r.gauss(0, 1.2), .05), (r.uniform(.15, .5) * s,) * 3, ch if i % 3 else st, .3, sub=2, flat=.3)
    for i in range(4): p = q(r.uniform(-2.2, 2.2), r.uniform(-1.6, 1.2), .30); lamp(p, 30 * s * s, EMBER, .25, "lamps"); lump((p[0], p[1], p[2] - .22), (.35 * s, .3 * s, .12 * s), glow("coal", (1, .22, .04), 3), .3, sub=3).lightgroup = "lamps"
    mark("smoke%d" % sum(k.startswith("smoke") for k in K.LIGHTS.get("marks", {})), q(.2, 0, 1.4))
def snow_at(h): return lambda X, Y: h(X, Y)
SUN = (-.55, .55, .45)
# ------------------------------------------------------------------ first quarter: where nobody should have to be
def burnt():
    h = lambda X, Y: -.95 + .14 * fbm(X * .3, Y * .2, 4, 8) + .0010 * np.clip(Y - 60, 0, 999) ** 1.5  # noqa: E731
    P = [(-6.2, 31, .3, 1.0), (6.4, 37, -.4, 1.0), (-8.6, 52, .1, 1.1), (9.6, 58, .5, 1.05), (-3.6, 74, -.2, 1.1), (13.5, 82, .2, 1.1), (-15, 84, .4, 1.1), (5.0, 98, 0, 1.1)]
    land(h, "#1c1815", lambda X, Y: np.maximum.reduce([.9 * np.exp(-(((X - a) / 6.0) ** 2 + ((Y - b) / 7.5) ** 2)) * (.6 + 1.3 * fbm(X * .9, Y * .7, 4, 31)) for a, b, _, _ in P] + [.35 * smooth(.02, .3, fbm(X * .6, Y * .5, 5, 32))]), ruts=.8); g = f1(h); [ruin(x, y, g(x, y), a, s) for x, y, a, s in P]
    B = [bare(8.5, i, crook=.4) for i in range(3)]; [B[i % 3].put((x, y, g(x, y)), r.uniform(0, 6), s) for i, (x, y, s) in enumerate(((-4.3, 24, .75), (5.0, 27.5, .7), (-11, 42, 1.0), (13.0, 48, 1.0), (2.6, 66, .95), (-9, 98, 1.1), (18, 105, 1.2), (-22, 110, 1.2)))]
    for i in range(26): x, y = r.uniform(-9, 9), r.uniform(17, 60); (abs(x - float(way(y))) > 1.8) and beam((x, y, g(x, y) + .02), (x + r.uniform(-1.4, 1.4), y + r.uniform(-1, 1), g(x, y) + r.uniform(.05, .5)), .14, .12, wood("char", "#050404"))
    firs(130, h, 125, 260, lambda x, y: True, (.8, 1.2)); ridge(260, 900, 60, 8, 41)
def field():
    h = lambda X, Y: -.95 + .20 * fbm(X * .35, Y * .26, 4, 8) + .16 * smooth(.05, .4, fbm(X * .9, Y * .8, 4, 18)) + .0006 * np.clip(Y - 60, 0, 999) ** 1.55  # noqa: E731
    land(h, "#33281f", lambda X, Y: .85 * smooth(-.12, .22, fbm(X * .5, Y * .36, 5, 32)) * smooth(130, 60, Y), ruts=.8); g = f1(h); pole = wood("pike", "#1d140d", "#4a3724", "#776048", along=2); ir = K.iron(); rag = [cloth("rag%d" % i, c, "#1a1512", through=.2) for i, c in enumerate(("#5a2420", "#3a3f46", "#5d5138"))]
    def flag(x, y, H, lean, w, col, sd):
        z = g(x, y); a, b = lean; top = (x + a * H, y + b * H, z + H); tube([(x, y, z - .3), top], .045, pole, 7); n = 34; U, V = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n)); L = w * (.62 + .5 * fbm(V * 5, V * 0 + sd, 3, sd)); D = 1.0 * w * .8
        P = np.stack([top[0] - a * V * D + U * L * .92, top[1] - b * V * D + .16 * np.sin(U * 7 + V * 2) * U, top[2] - V * D - .42 * U ** 1.4 * w - .10 * np.sin(U * 6) * U], -1); keep = (fbm(U * 3.2, V * 3.2, 4, sd + 5) > -.17 + .30 * U - .20)[:-1, :-1]; K.mesh("flag", P.reshape(-1, 3), K.grid_faces(n, n, keep), rag[col])
    flag(-2.9, 19.5, 3.3, (.22, .05), 1.6, 0, 3); flag(4.6, 31, 3.8, (-.16, .1), 1.9, 1, 4); flag(-7.2, 44, 4.4, (.10, 0), 2.2, 2, 5); flag(8.8, 60, 4.4, (-.22, .1), 2.4, 0, 6); flag(1.0, 78, 4.6, (.2, 0), 2.6, 1, 7)
    for i in range(170):
        y = 16 + 85 * r.random() ** 1.3; x = r.gauss(r.choice((-1, 1)) * (2.6 + .10 * y), .9 + .05 * y)
        if abs(x - float(way(y))) < 1.5: continue
        z = g(x, y); a = r.uniform(0, 6.28); l = r.uniform(.05, .75); H = r.uniform(1.6, 2.9) * r.choice((1, 1, .5)); e = (x + H * l * math.cos(a), y + H * l * math.sin(a), z + H * math.sqrt(max(.05, 1 - l * l))); tube([(x, y, z - .1), e], .026, pole, 5); (r.random() < .5) and K.lathe([(0, 0), (.055, .06), (0, .34)], ir, e, n=6)
    for i in range(44):  # shields, broken; helmets are only round stones from here
        y = 15.5 + 60 * r.random() ** 1.3; x = r.gauss(0, .16 * y)
        if abs(x - float(way(y))) < 1.5: continue
        K.lathe([(0, .10), (.10, .10), (.13, .05), (.42, .0), (.44, -.03), (0, -.02)], plain("shd%d" % (i % 3), ("#4a2a20", "#2e343a", "#54452e")[i % 3], .7, vary=.5, scale=5), (x, y, g(x, y) + .10), n=20, tilt=(r.uniform(-50, 50), r.uniform(-50, 50), 0))
    def wheel(x, y, R_, tl):
        with K.made() as it:
            K.lathe([(R_ - .09, -.05), (R_, -.05), (R_, .05), (R_ - .09, .05), (R_ - .09, -.05)], pole, (0, 0, 0), n=36); K.lathe([(0, -.12), (.12, -.12), (.12, .12), (0, .12)], pole, (0, 0, 0), n=14); [tube([(0, 0, 0), ((R_ - .05) * math.cos(q), (R_ - .05) * math.sin(q), 0)], .035, pole, 6) for q in np.linspace(0, 6.28, 9)[:-1] if r.random() < .8]
        K.turn(it, (x, y, g(x, y) + R_ * abs(math.sin(math.radians(tl[0]))) * .8), tl)
    wheel(2.9, 19.0, .72, (72, 0, 25)); wheel(-5.2, 27, .8, (35, 10, 60)); wheel(6.6, 40, .9, (90, 0, 10)); ch = wood("wreck", "#120d09", "#30241a", "#54442f", along=2)
    with K.made() as it:  # a cart on its side
        [plank((-1.5 + .33 * i, 0, 0), (-1.5 + .33 * i, 0, 1.5), .30, .05, up=(0, 1, 0), mat=ch) for i in range(10) if i not in (4, 7)]; beam((-1.8, .1, .2), (2.6, .1, .3), .13, .13, ch); beam((-1.8, .1, 1.3), (1.9, .1, 1.2), .12, .12, ch)
    K.turn(it, (-4.6, 23.5, g(-4.6, 23.5)), (12, 6, 28))
    for i, (p, q) in enumerate((((-9.5, 50, 0), (-9.5, 50, 5.2)), ((-6.8, 50, 0), (-7.4, 50, 4.6)), ((-9.6, 50, 4.9), (-6.6, 50, 4.4)), ((-9.5, 50, 5.0), (-9.2, 56, 0)), ((-8.2, 48.6, 4.7), (-6.0, 55, 1.0)), ((-10.4, 47, .1), (-10.0, 57, .2)), ((-6.0, 47, .1), (-6.4, 57, .1)))): beam((p[0], p[1], p[2] - .9), (q[0], q[1], q[2] - .9), .34, .32, ch)
    bird = plain("crowb", "#08080a", .5)
    for x, y, z in ((2.88, 19.0, .55), (-2.2, 19.6, 2.38), (3.9, 31.2, 2.90), (-.9, 17.6, -.72), (-1.6, 18.3, -.74), (4.4, 22, -.70)): lump((x, y, z + .02), (.20, .10, .09), bird, .12, sub=3, rot=(0, 25, r.uniform(0, 360))); lump((x + .13, y, z + .13), (.065,) * 3, bird, .1, sub=2)
    for i in range(9): lump((r.uniform(-7, 7), r.uniform(28, 60), -.95), (r.uniform(.9, 1.6), .7, .42), K.snowy("snow"), .12, sub=4)
    B = [bare(7, 20 + i) for i in range(2)]; [B[i % 2].put((x, y, g(x, y)), r.uniform(0, 6), s) for i, (x, y, s) in enumerate(((11, 66, 1.1), (-13, 70, 1.2), (4, 100, 1.2), (-20, 105, 1.3)))]; firs(120, h, 125, 260, lambda x, y: True, (.7, 1.1)); ridge(240, 900, 66, 10, 43); mark("crows", (0, 46, 9))
def wood_():
    h = lambda X, Y: -.95 + .16 * fbm(X * .4, Y * .3, 4, 8) + .55 * smooth(2.0, 7, np.abs(X - way(Y)))  # noqa: E731
    land(h, "#1f1a15", lambda X, Y: .95 * smooth(-.30, .10, fbm(X * .7, Y * .5, 5, 32)), far=160, ruts=.9); g = f1(h); bk = wood("blackbark", "#060505", "#14110e", "#2a241e", along=2, bump=.9); B = [bare(11, 40 + i, thick=.026, crook=.62, depth=4, up=.35) for i in range(5)]; c = 0
    while c < 150:
        y = 13.5 + 105 * r.random() ** 1.25; x = r.uniform(-1, 1) * (y * .27 + 2.5); d = abs(x - float(way(y)))
        if d < 1.9 + .012 * y: continue
        s = r.uniform(.8, 1.35); B[c % 5].put((x, y, g(x, y) - .1), r.uniform(0, 6), s, (r.uniform(-.10, .10), r.uniform(-.10, .10)))
        if c % 2 == 0: H = 13; w = r.uniform(.16, .38); b = r.uniform(-.09, .09); tube([(x + .8, y + .6, g(x, y) - .3), (x + .8 + b * 3, y + .6, 3), (x + .8 + b * 5 + r.uniform(-.3, .3), y + .6, 7), (x + .8 + b * 6, y + .6, H)], w, bk, 9, taper=.5)
        for i in range(4): a = r.uniform(0, 6.28); tube([(x, y, g(x, y) + .5), (x + .5 * math.cos(a), y + .5 * math.sin(a), g(x, y) + .16), (x + 1.4 * math.cos(a), y + 1.4 * math.sin(a), g(x, y) - .12)], .11 * s, bk, 6, taper=.3)
        c += 1
    bone, tw = plain("bone", "#a89c80", .7, vary=.3), wood("twig", "#1d1712", "#362c23", "#57493a", along=2)  # what somebody hung over the road
    for x, y, z, s in ((-1.7, 16.5, 2.35, 1.0), (1.5, 19.5, 2.75, 1.1), (-.3, 24, 3.6, 1.2), (2.9, 27, 3.2, 1.2), (-3.0, 30, 3.4, 1.2), (.9, 36, 4.3, 1.4)):
        rope((x, y, z + 3.2), (x, y, z + .34 * s), .012, 0); q = [(x + .34 * s * math.cos(a), y + .1 * math.sin(a * 2), z + .34 * s * math.sin(a)) for a in np.linspace(0, 6.283, 26)]; tube(q, .016, tw, 5)
        for i in range(6): a = i * 1.047 + .2; tube([(x + .34 * s * math.cos(a), y, z + .34 * s * math.sin(a)), (x + .34 * s * math.cos(a + 2.3), y, z + .34 * s * math.sin(a + 2.3))], .005, plain("gut", "#8a7a5a", .8), 4)
        for u in (-.2, 0, .2): L = r.uniform(.25, .6) * s; rope((x + u * s, y, z - .30 * s), (x + u * s, y, z - .30 * s - L), .005, 0); K.lathe([(0, 0), (.022, .01), (.012, .04), (.010, .14), (.022, .18), (0, .19)], bone, (x + u * s, y, z - .30 * s - L - .17), n=8)
    for i, (x, y) in enumerate(((-6.4, 34), (7.0, 43), (-4.6, 52))): mark("pace%d" % i, (x, y, g(x, y)))
def graves():
    h = lambda X, Y: -1.12 + .34 * fbm(X * .32, Y * .26, 4, 8) + .30 * np.exp(-((X - way(Y)) / 1.8) ** 2) + .8 * smooth(75, 130, Y)  # noqa: E731
    land(h, "#26231c", lambda X, Y: .9 * smooth(-.16, .12, fbm(X * .6, Y * .5, 5, 32)), far=260, ruts=.85); g = f1(h); K.mesh("water", [(-90, 8, -1.10), (90, 8, -1.10), (90, 130, -1.10), (-90, 130, -1.10)], [(0, 1, 2, 3)], plain("blackw", "#050607", .05, vary=.3, scale=.6, bump=.05, dist=.01), soft=False)
    st = [plain("gs%d" % i, c, .95, vary=.5, scale=3, bump=.6, dist=.03) for i, c in enumerate(("#5b5a54", "#474843", "#6a675d"))]; dk = wood("deadb", "#0f0c0a"); c = 0
    while c < 120:
        y = 15 + 62 * r.random() ** 1.15; x = r.uniform(-1, 1) * (y * .24 + 1.5)
        if abs(x - float(way(y))) < 1.9: continue
        w, H, t = r.uniform(.45, .85), r.uniform(.7, 1.45), .14; a, l, l2 = r.uniform(-.5, .5), r.uniform(-.30, .30), r.uniform(-.25, .25); z = max(g(x, y), -1.35) - .12; k = r.random()
        if k < .78:
            prof = [(-w / 2, 0), (w / 2, 0), (w / 2, H * .75)] + [(w / 2 * math.cos(q), H * .75 + H * .25 * math.sin(q)) for q in np.linspace(.3, 2.84, 7)] + [(-w / 2, H * .75)]; n = len(prof); V = []
            for v in (-t / 2, t / 2):
                for u, zz in prof: X_ = u * math.cos(l) + zz * math.sin(l); Z_ = -u * math.sin(l) + zz * math.cos(l); Yv = v + zz * l2; V.append((x + X_ * math.cos(a) - Yv * math.sin(a), y + X_ * math.sin(a) + Yv * math.cos(a), z + Z_))
            import bpy as b; me = b.data.meshes.new("stone"); me.from_pydata(V, [], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]); me.materials.append(st[c % 3]); K.put(b.data.objects.new("stone", me)); (c % 3 == 0) and lump((x + H * math.sin(l) * .95, y, z + H * math.cos(l) + .01), (w * .42, .13, .06), K.snowy("snow"), .1, sub=3)
        else: e = (x + l * 1.6, y, z + 1.6); beam((x, y, z), e, .10, .08, dk); beam((x + l * 1.15 - .42, y, z + 1.12), (x + l * 1.15 + .42, y + .05, z + 1.20), .09, .07, dk)
        c += 1
    B = bare(12, 61, crook=.6, up=.4); B.put((-5.4, 36, g(-5.4, 36) - .1), 1.0, 1.0); B.put((8.6, 52, g(8.6, 52) - .1), 3.0, 1.05); B.put((-13, 66, -1), 5.0, 1.2)
    n = 40; U, V = np.meshgrid(np.linspace(-4.2, 4.2, n * 2), np.linspace(0, 8.6, n * 2)); keep = (V < 8.4 - 1.55 * np.abs(U) + .5 * fbm(U * 2, V * 2, 3, 9)) & ~((np.abs(U) < .95) & (V > 1.6) & (V < 5.4 - 1.6 * np.abs(U) ** 1.4)) & ~((U > 1.7 + .5 * np.sin(V * 2)) & (V > 3.6)); F = K.grid_faces(n * 2, n * 2, keep[:-1, :-1])  # the end wall of a chapel
    for d in (0, .7): K.mesh("chapel", np.stack([4.0 + U, 62 + d + .05 * fbm(U * 3, V * 3, 3, 4), -1.2 + V], -1).reshape(-1, 3), F, st[1])
    ir = K.iron()
    for s in (-1, 1): x0 = float(way(20.0)) + s * 1.75; beam((x0, 20, -1.2), (x0 + s * .12, 20, 1.35), .34, .34, st[1]); lump((x0 + s * .13, 20, 1.45), (.22,) * 3, st[1], .1); [tube([(x0 + s * (.3 + .17 * i), 20 + .05 * i, -1.1), (x0 + s * (.32 + .17 * i) + .04 * math.sin(i), 20 + .05 * i, .35 + .10 * math.sin(i * 1.9))], .016, ir, 5) for i in range(16)]; tube([(x0 + s * .2, 20, .05), (x0 + s * 3.0, 20.8, .02)], .018, ir, 5)
    firs(110, h, 100, 220, lambda x, y: True, (.7, 1.1)); mark("fog", (0, 30, -1))
# ------------------------------------------------------------------ second quarter: empty, but it lets one pass
def farm():
    h = lambda X, Y: -.95 + .15 * fbm(X * .2, Y * .15, 4, 8) + .0011 * np.clip(Y - 50, 0, 999) ** 1.5  # noqa: E731
    land(h, "#4a4034", lambda X, Y: .45 * smooth(.10, .34, fbm(X * .5, Y * .4, 5, 32))); g = f1(h); W = WALLS(); house(-4.9, 33, .16, 6.4, 5.0, 2.6, 3.0, W[3], g(-4.9, 33), light=1, door="open", power=3, worn=.10); house(8.2, 47, -.35, 8.5, 6.0, 2.5, 3.4, W[2], g(8.2, 47), light=0, door="open", big=True, worn=.16)
    p = wood("fence", "#221a13", "#4a3b2c", "#75624a", along=2)
    for i in range(26):
        x, y = -1.9 - .24 * i, 24 + .35 * i; z = g(x, y); (i % 7 != 5) and beam((x, y, z - .2), (x + r.uniform(-.1, .1), y, z + r.uniform(.7, 1.05)), .10, .09, p)
        if i % 7 not in (3, 5): beam((x, y, z + .75), (x - .24, y + .35, z + .75 + r.uniform(-.08, .08)), .08, .05, p); beam((x, y, z + .38), (x - .24, y + .35, z + .38 + r.uniform(-.05, .05)), .08, .05, p)
    K.round_wall(2.9, 26, .72, .70, z0=g(2.9, 26), step=.03, sd=5, inner=.5); [beam((2.9 + s * .7, 26, g(2.9, 26)), (2.9 + s * .7, 26, g(2.9, 26) + 1.9), .11, .11, p) for s in (-1, 1)]; log((2.05, 26, g(2.9, 26) + 1.6), (3.75, 26, g(2.9, 26) + 1.6), .09); rope((2.9, 26, g(2.9, 26) + 1.55), (2.95, 26, g(2.9, 26) + .8), .014, 0)
    T_ = bare(9, 71, crook=.45); T_.put((3.6, 37, g(3.6, 37)), 1, .95); T_.put((-11.5, 48, g(-11.5, 48)), 3, 1.1); T_.put((1.5, 66, g(1.5, 66)), 5, .9); firs(90, h, 85, 220, lambda x, y: fbm(np.array([x * .03]), np.array([y * .03]), 3, 21)[0] > -.02, (.7, 1.1)); ridge(220, 900, 62, 8, 45)
def bridge():
    a0, a1 = 25.0, 41.0; rim = lambda X: 1.6 * fbm(X * .16, X * 0 + 1, 3, 4)  # noqa: E731
    h = lambda X, Y: np.where((Y > a0 + rim(X)) & (Y < a1 + rim(X + 9)), -15 + 3 * fbm(X * .2, Y * .2, 3, 5) - 6 * np.exp(-((Y - 33) / 3.0) ** 2), -.95 + .13 * fbm(X * .25, Y * .2, 4, 8) + .9 * smooth(a1, 70, Y) + .16 * smooth(5, 14, np.abs(X)) * 6)  # noqa: E731
    land(h, "#3e3a36", lambda X, Y: np.where((Y > a0 - .5 + rim(X)) & (Y < a1 + .5 + rim(X + 9)), .80 + .3 * fbm(X * .8, Y * 2.2, 4, 7), .10), far=420, a=.35); g = f1(h); st = plain("brst", "#5d5850", .95, vary=.5, scale=1.6, bump=.6, dist=.04); W_ = 1.75
    def arch(y0, y1, cut, x):  # a stone arch with its road, broken where it ends
        n, m = 90, 26; Y, V = np.meshgrid(np.linspace(y0, y1, n), np.linspace(0, 1, m)); t = (Y - y0) / (y1 - y0); under = -7.2 + 6.0 * np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1)); top = -.80 + .22 * np.sin(t * math.pi); keep = (t < cut + .07 * fbm(V * 6, V * 0, 3, 3)) if cut < 1 else np.ones_like(t, bool)
        if cut < 0: keep = t > -cut + .07 * fbm(V * 6, V * 0, 3, 8)
        F = K.grid_faces(n, m, keep[:-1, :-1])
        for s in (-1, 1): K.mesh("arch", np.stack([x + s * W_ + .04 * fbm(Y * 2, V * 6, 3, 5), Y, under + (top + .75 - under) * V], -1).reshape(-1, 3), F, st)
        X2, Y2 = np.meshgrid(np.linspace(-W_, W_, 12), np.linspace(y0, y1, n)); t2 = (Y2 - y0) / (y1 - y0); k2 = (t2 < cut) if 0 < cut < 1 else (t2 > -cut) if cut < 0 else np.ones_like(t2, bool); K.mesh("deck", np.stack([x + X2, Y2, -.80 + .22 * np.sin(t2 * math.pi)], -1).reshape(-1, 3), K.grid_faces(12, n, k2[:-1, :-1]), K.snowy("snow"), np.ones((12 * n, 3)) * K.SNOW * .95); K.mesh("belly", np.stack([x + X2, Y2, -7.2 + 6.0 * np.sqrt(np.clip(1 - (2 * t2 - 1) ** 2, 0, 1))], -1).reshape(-1, 3), K.grid_faces(12, n, k2[:-1, :-1]), st)
    arch(20.5, 33.0, .60, .25); arch(33.2, 45.5, -.42, .25); beam((.25, 33.1, -16), (.25, 33.1, -2.6), 2.9, 1.5, st); [lump((.25 + r.uniform(-1.5, 1.5), 33.1 + r.uniform(-.6, .6), -2.5), (r.uniform(.2, .5),) * 3, st, .3, flat=.5) for _ in range(9)]
    p = wood("fence", "#221a13"); [beam((x, y, -1.1), (x + .25, y, .2), .12, .12, p) for x, y in ((-1.7, 17), (2.2, 18.5))]; plank((-1.8, 17.5, -.2), (2.4, 17.9, -.35), .20, .05, up=(0, 1, 0), mat=p); T_ = bare(8, 81, crook=.5); T_.put((-6.2, 23.5, -.9), 1, .8); T_.put((7.2, 48, -.4), 2, 1.0); T_.put((-9.5, 52, -.2), 4, 1.1)
    firs(170, h, 47, 230, lambda x, y: abs(x) > 2.6 + .05 * y and y > 46, (.7, 1.1)); ridge(230, 900, 74, 6, 47); mark("mist", (0, 33, -5))
def marsh():
    lv = -1.04; h = lambda X, Y: -.99 + .13 * fbm(X * .45, Y * .32, 4, 8) + .16 * np.exp(-((X - way(Y)) / 1.5) ** 2) + .6 * smooth(120, 190, Y)  # noqa: E731
    land(h, "#5a4c34", lambda X, Y: .75 * smooth(-.10, .16, fbm(X * .7, Y * .5, 5, 32)) * smooth(-.92, -1.0, h(X, Y)) + .30 * smooth(0, .3, fbm(X * .4, Y * .3, 4, 12)), far=300, ruts=.6); g = f1(h); K.mesh("ice", [(-120, 8, lv), (120, 8, lv), (120, 190, lv), (-120, 190, lv)], [(0, 1, 2, 3)], plain("icew", "#1b2329", .10, vary=.5, scale=.35, bump=.08, dist=.02), soft=False)
    reed, head = [], wood("rhead", "#2a1b10")
    for q in range(4):
        P = Plant()
        for i in range(34): a = r.uniform(0, 6.28); H = r.uniform(.8, 1.7); X = bend(a, r.uniform(.05, .45), H, 5); X = [x + np.array((r.uniform(-.01, .01) + .30 * math.cos(i * 2.4) * math.sqrt(i / 34), .30 * math.sin(i * 2.4) * math.sqrt(i / 34), 0)) for x in X]; P.stalk(X, .009, leafmat("reed", "#8c7346", 0, .2, .9, light=1.0), .5, 3); (i % 3 == 0) and P.stalk([X[-1] - np.array((0, 0, .02)), X[-1] + np.array((0, 0, .16))], .020, head, .9, 5)
        reed.append(P)
    c = 0
    while c < 420:
        y = 14 + 110 * r.random() ** 1.35; x = r.uniform(-1, 1) * (y * .27 + 2)
        if abs(x - float(way(y))) < 1.5 or fbm(np.array([x * .3]), np.array([y * .2]), 3, 71)[0] < -.05: continue
        reed[c % 4].put((x, y, g(x, y) - .05), r.uniform(0, 6), r.uniform(.8, 1.5)); c += 1
    p = wood("fence", "#1b1510", "#3c3026", "#64543f", along=2); last = None
    for i in range(13): y = 15 + i * 5.2; x = float(way(y)) + 1.75 + .1 * math.sin(i); l = r.uniform(-.22, .22); z = g(x, y); e = (x + l, y, z + 1.55); beam((x, y, z - .4), e, .11, .10, p); last and rope(last, (e[0], e[1], e[2] - .12), .014, .22); last = (e[0], e[1], e[2] - .12); (i % 3 == 0) and sheet(np.stack([e[0] + np.linspace(0, .10, 6)[None] * np.ones((9, 1)) + .05 * np.sin(np.linspace(0, 6, 9))[:, None], e[1] * np.ones((9, 6)), e[2] - .1 - np.linspace(0, .75, 9)[:, None] * np.ones((1, 6))], -1), cloth("rag0", "#6a2a24", "#1a1512", through=.2))
    T_ = [bare(6.5, 90 + i, crook=.55, depth=3) for i in range(3)]; [T_[i % 3].put((x, y, g(x, y) - .2), r.uniform(0, 6), s, (r.uniform(-.2, .2), r.uniform(-.2, .2))) for i, (x, y, s) in enumerate(((-4.6, 24, .8), (6.0, 34, .9), (-8.4, 46, 1.0), (3.2, 60, .95), (-3.5, 82, 1.1), (15, 80, 1.1)))]
    n = 24; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)); wd = wood("boatw", "#1d1610", "#46382a", "#6f5c45", along=0); X = 1.9 * U; Yb = .62 * V * (1 - np.abs(U) ** 2.4) ** .7; Zb = .52 * np.abs(V) ** 2.2 + .28 * U ** 4; c_, s_ = math.cos(.5), math.sin(.5); K.sheet(np.stack([-3.7 + X * c_ - Yb * s_, 19.6 + X * s_ + Yb * c_, -1.16 + Zb + .18 * V], -1), wd, thick=.05)
    firs(130, h, 135, 280, lambda x, y: True, (.8, 1.2)); [mark("wisp%d" % i, (x, y, -.35)) for i, (x, y) in enumerate(((-5.0, 30), (6.6, 42), (-8.0, 58), (2.8, 74)))]
def tower():
    h = lambda X, Y: -.95 + .13 * fbm(X * .2, Y * .15, 4, 8) + 7.0 * np.exp(-(((X + 5) / 19) ** 2 + ((Y - 112) / 24) ** 2)) + 1.6 * np.exp(-(((X - 14) / 12) ** 2 + ((Y - 80) / 16) ** 2)) + .0006 * np.clip(Y - 130, 0, 999) ** 1.5  # noqa: E731
    land(h, "#4a453c", lambda X, Y: .55 * smooth(.06, .3, fbm(X * .35, Y * .3, 5, 32))); g = f1(h); st = plain("twst", "#5a554d", .95, vary=.5, scale=1.1, bump=.7, dist=.06); x0, y0 = -5.0, 112.0; z0 = g(x0, y0); n, m = 160, 90; A, V = np.meshgrid(np.linspace(0, 2 * math.pi, n), np.linspace(0, 1, m)); top = 11.5 - 3.8 * (.5 + .5 * np.sin(A - 1.2)) + 1.4 * fbm(np.cos(A) * 2, np.sin(A) * 2, 4, 5); Z = V * top
    keep = ~((np.abs(((A - 4.55 + math.pi) % (2 * math.pi)) - math.pi) < .10) & (((Z > 3) & (Z < 4.6)) | ((Z > 6.4) & (Z < 8)))); [K.mesh("tower", np.stack([x0 + q * (1 - .05 * V) * np.cos(A), y0 + q * (1 - .05 * V) * np.sin(A), z0 - .5 + Z + .05 * fbm(A * 12, Z * 3, 3, 6)], -1).reshape(-1, 3), K.grid_faces(n, m, keep[:-1, :-1]), st) for q in (3.7, 3.0)]
    [lump((x0 + r.gauss(1, 5), y0 - abs(r.gauss(3, 3)), z0 - .1), (r.uniform(.25, .9),) * 3, st, .3, sub=3, flat=.5) for _ in range(34)]; W = WALLS(); p = wood("fence", "#221a13")
    for i in range(24): a = -.4 + i * .17; x, y = x0 + 10 * math.cos(a) - 2, y0 - 9 * abs(math.sin(a)) - 2; (i % 5 != 2) and beam((x, y, g(x, y) - .4), (x + r.uniform(-.3, .3), y, g(x, y) + r.uniform(.7, 2.0)), .24, .22, p)
    for i in range(12): y = 17 + i * 6.5; x = float(way(y)) + 2.0; beam((x, y, g(x, y) - .3), (x + r.uniform(-.1, .15), y, g(x, y) + 1.4), .12, .11, p)
    T_ = [bare(8, 100 + i) for i in range(2)]; [T_[i % 2].put((x, y, g(x, y)), r.uniform(0, 6), s) for i, (x, y, s) in enumerate(((5.4, 36, .8), (-7.5, 50, .9), (11, 78, 1.0), (-19, 100, 1.1)))]; firs(120, h, 60, 260, lambda x, y: abs(x + 5) > 12 and abs(x - float(way(y))) > 5 and (x > 6 or y > 130), (.6, 1.0)); ridge(260, 900, 66, 6, 49); mark("crows", (x0, y0 - 2, z0 + 12))
# ------------------------------------------------------------------ third quarter: quiet
def forest():
    h = lambda X, Y: -.95 + .010 * Y + .13 * fbm(X * .4, Y * .3, 4, 8) + .8 * smooth(2.6, 10, np.abs(X - way(Y)))  # noqa: E731
    land(h, "#5a4c3c", far=230, ruts=.42); g = f1(h); firs(210, h, 15, 200, lambda x, y: abs(x - float(way(y))) > 3.0 + .03 * y, (.65, 1.1), 1.4)
    for i in range(30): x, y = r.uniform(-8, 8), r.uniform(16, 60); (2.0 < abs(x - float(way(y)))) and K.plant(FIR[i % 5], (x, y, g(x, y) - .2), r.uniform(0, 6), r.uniform(.10, .22))
    for i in range(4): x, y = r.uniform(-6, 6), r.uniform(20, 45); (2.4 < abs(x - float(way(y)))) and log((x, y, g(x, y) + .1), (x + 2.6, y + .8, g(x + 2.6, y + .8) + .15), .2)
def lake():
    h = lambda X, Y: np.where(Y < 26, -.95, -1.45) * 0 - .95 - .55 * smooth(20, 29, Y) + .10 * fbm(X * .25, Y * .2, 4, 8) * smooth(30, 22, Y) + 3.0 * smooth(170, 260, Y) + 3.4 * smooth(.16, .30, np.abs(X) / (Y + 1)) * smooth(26, 50, Y)  # noqa: E731
    land(h, "#5a4c3c", far=420, a=.4, ruts=.45); g = f1(h); n = 300; X, Y = np.meshgrid(np.linspace(-70, 70, n), np.linspace(24, 230, n)); s = np.clip(smooth(-.02, .26, fbm(X * .10 + .02 * Y, Y * .035, 5, 61)), 0, 1)[..., None]; K.mesh("lake", np.stack([X, Y, np.full_like(X, -1.40) + .03 * s[..., 0]], -1).reshape(-1, 3), K.grid_faces(n, n), K.painted("icep", .16, 6, .05), (hx("#31495a") * (1 - s) + K.SNOW * .95 * s).reshape(-1, 3))
    p = wood("fence", "#221a13"); [plank((3.0 + .02 * i, 25.0 + .42 * i, -.98), (4.7 + .02 * i, 25.0 + .42 * i, -.98), .38, .06, mat=p) for i in range(15)]; [beam((x, 25 + 2.0 * i, -1.8), (x, 25 + 2.0 * i, -.45), .13, .13, p) for i in range(4) for x in (3.0, 4.8)]
    firs(120, h, 24, 240, lambda x, y: abs(x) > .17 * y + 2.0, (.6, 1.05), 1.2); firs(20, h, 17, 27, lambda x, y: abs(x) > 4.4, (.4, .7)); ridge(240, 900, 92, 4, 51); mark("gust", (0, 60, -1.2))
def pass_():
    h = lambda X, Y: -.95 + .16 * fbm(X * .3, Y * .25, 4, 8) - 26 * smooth(23, 60, Y) - 60 * smooth(55, 150, Y) + 3.2 * smooth(3.6, 9, -X - .04 * Y) * smooth(12, 26, Y) * smooth(40, 24, Y)  # noqa: E731
    land(h, "#4a443c", lambda X, Y: .8 * smooth(.05, .3, fbm(X * .5, Y * .5, 5, 32) + .25 * smooth(23, 30, Y)), far=260, a=.6, ruts=.45); g = f1(h); st = plain("cairn", "#66625a", .95, vary=.5, scale=3, bump=.5)
    for x, y, s in ((-2.7, 18.8, 1.0), (3.6, 23.0, 1.1)):
        z = g(x, y); [lump((x + r.uniform(-.06, .06), y, z + .16 * s + i * .23 * s), (.52 * s * (1 - i * .13), .48 * s * (1 - i * .13), .17 * s), st, .2, flat=.5, sub=3) for i in range(6)]; tube([(x, y, z), (x + .1, y, z + 3.0 * s)], .035, wood("pike", "#1d140d"), 6)
        tops = (tops if x > 0 else []) + [(x + .1, y, z + 2.95 * s)]
    for i in range(11):  # scraps of cloth on a line, one for everybody who came over
        t = (i + .7) / 12; p = [a + (b - a) * t for a, b in zip(*tops)]; p[2] -= .85 * math.sin(t * math.pi); L, w = r.uniform(.30, .62), r.uniform(.14, .22); U, V = np.meshgrid(np.linspace(-1, 1, 8), np.linspace(0, 1, 10)); sheet(np.stack([p[0] + U * w * (1 - .15 * V) + .10 * V ** 2 + .03 * np.sin(V * 5 + i), p[1] + .05 * np.sin(U * 3 + i + V * 4), p[2] - L * V], -1), cloth("pf%d" % (i % 4), ("#8d8470", "#6b7078", "#76604a", "#a39a84")[i % 4], "#2a2620", through=.3))
    rope(*tops, .012, .85)
    X, Y = np.meshgrid(np.linspace(-700, 700, 300), np.linspace(110, 1500, 300)); K.mesh("cloudsea", np.stack([X, Y, -58 + 13 * fbm(X * .010, Y * .007, 5, 5) + 5 * fbm(X * .04, Y * .03, 4, 6)], -1).reshape(-1, 3), K.grid_faces(300, 300), K.snowy("snow"), np.ones((90000, 3)) * K.SNOW); ridge(300, 900, 150, 110, 53); ridge(700, 1700, 330, 150, 57)
def mill():
    h = lambda X, Y: -.95 + .13 * fbm(X * .2, Y * .15, 4, 8) + 2.6 * np.exp(-(((X + 6) / 11) ** 2 + ((Y - 64) / 14) ** 2)) - .9 * np.exp(-((X - 5.6 - 2.4 * np.sin(Y / 17)) / 2.3) ** 2) * smooth(14, 20, Y) + .0008 * np.clip(Y - 110, 0, 999) ** 1.5  # noqa: E731
    land(h, "#5a4c3c", lambda X, Y: .35 * smooth(.10, .34, fbm(X * .4, Y * .35, 5, 32)), a=.8, ruts=.5); g = f1(h); K.mesh("river", [(-60, 10, -1.52), (80, 10, -1.52), (80, 160, -1.52), (-60, 160, -1.52)], [(0, 1, 2, 3)], plain("riverw", "#24414c", .07, vary=.4, scale=.5, bump=.18, dist=.03), soft=False)
    x0, y0 = -6.0, 62.0; z0 = g(x0, y0); wd = wood("millw", "#2a2119", "#5f4d3a", "#8f7a5e", along=2); st = plain("farstone", "#565049", .95, vary=.4, scale=.8, bump=.3); K.lathe([(0, 0), (2.9, 0), (2.6, 2.0), (0, 2.0)], st, (x0, y0, z0 - .4), n=10, soft=False); K.lathe([(0, 1.6), (2.5, 1.6), (1.65, 7.2), (0, 7.2)], wd, (x0, y0, z0 - .4), n=10, soft=False); K.lathe([(0, 7.2), (2.0, 7.1), (1.6, 8.3), (.7, 9.2), (0, 9.4)], K.snowy("snow"), (x0, y0, z0 - .4), n=20)
    log((x0, y0 - 1.2, z0 + 7.2), (x0 + .15, y0 - 3.0, z0 + 7.3), .16); mark("sails", (x0 + .15, y0 - 3.0, z0 + 7.3)); lit([(x0 - .35, y0 - 2.32, z0 + 3.1), (x0 + .35, y0 - 2.32, z0 + 3.1), (x0 + .35, y0 - 2.18, z0 + 4.0), (x0 - .35, y0 - 2.18, z0 + 4.0)]); W = WALLS(); house(-12.6, 66, .2, 6, 5, 2.4, 3.2, W[1], g(-12.6, 66) - .2, light=1); house(13.0, 84, -.2, 6, 5, 2.4, 3.2, W[0], g(13, 84) - .1, light=.8)
    p = wood("fence", "#221a13"); yb = 31.0; xb = 5.6 + 2.4 * math.sin(yb / 17); [plank((xb - 3.4 + .3 * i, yb - 1.0, -.72 + .22 * math.sin(i / 22 * math.pi)), (xb - 3.4 + .3 * i, yb + 1.0, -.72 + .22 * math.sin(i / 22 * math.pi)), .28, .06, mat=p) for i in range(23)]; [beam((xb - 3.3 + 1.1 * i, yb + s, -1.8), (xb - 3.3 + 1.1 * i, yb + s, .25), .11, .11, p) for i in range(7) for s in (-1, 1)]; [beam((xb - 3.4, yb + s, .2), (xb + 3.4, yb + s, .2), .09, .07, p) for s in (-1, 1)]
    T_ = [bare(8.5, 110 + i, "birch", thick=.018, crook=.28, up=.8) for i in range(2)]; [T_[i % 2].put((x, y, g(x, y)), r.uniform(0, 6), s) for i, (x, y, s) in enumerate(((-3.4, 27, .75), (-4.6, 29, .8), (10.4, 44, .9), (3.2, 72, .9), (1.6, 75, .8)))]; firs(110, h, 88, 240, lambda x, y: fbm(np.array([x * .03]), np.array([y * .03]), 3, 25)[0] > 0, (.7, 1.0)); ridge(240, 900, 64, 6, 55)
# ------------------------------------------------------------------ last quarter: where it was all going
def village():
    h = lambda X, Y: -.95 - 4.2 * smooth(14, 80, Y) + .6 * fbm(X * .03, Y * .025, 4, 5) * smooth(20, 60, Y) + .11 * fbm(X * .4, Y * .3, 4, 8) + .020 * np.clip(Y - 150, 0, 900)  # noqa: E731
    land(h, "#5a4c3c", far=520, ruts=.45); g = f1(h); W = WALLS(); done = []; t = 0
    while len(done) < 34 and t < 4000:
        t += 1; x, y = r.gauss(1, 10), r.uniform(56, 128)
        if abs(x - float(way(y))) < 4.6 or any(math.hypot(x - a, (y - b) * .8) < 7.4 for a, b in done) or math.hypot(x - 8, y - 98) < 8: continue
        done.append((x, y)); house(x, y, r.choice((0, 0, 1.57)) + r.uniform(-.3, .3), r.uniform(5, 7), r.uniform(4.8, 6), r.uniform(2.1, 2.9), r.uniform(3, 4.2), r.choice(W), g(x, y), light=.75)
    st = plain("farstone", "#565049"); x, y = 8.0, 98.0; z = g(x, y); beam((x, y, z - 2), (x, y, z + 9), 4.0, 4.0, st); K.lathe([(0, 11), (.25, 9.4), (.9, 5.2), (2.0, 1.9), (3.3, 0), (3.0, -.3)], plain("spire", "#39404a", .8, vary=.4, scale=1.2), (x, y, z + 9), n=8); K.mesh("bell", [(x - .6, y - 2.05, z + 6.4), (x + .6, y - 2.05, z + 6.4), (x + .6, y - 2.05, z + 8), (x - .6, y - 2.05, z + 8)], [(0, 1, 2, 3)], plain("dark", "#0c0a09"), soft=False)
    p = wood("fence", "#221a13")
    for i in range(46): x = -9.5 + i * .42; y = 46 + 1.5 * math.sin(x * .2); (abs(x - float(way(y))) > 1.9) and beam((x, y, g(x, y) - .3), (x, y, g(x, y) + 1.0), .10, .09, p); (abs(x - float(way(y))) > 2.2) and beam((x, y, g(x, y) + .8), (x + .42, y, g(x + .42, y) + .8), .08, .06, p)
    firs(110, h, 60, 300, lambda x, y: abs(x) > .20 * y + 3 or y > 150, (.6, 1.0)); ridge(300, 1100, 98, 10, 59, "#575866", .6, .5)
def meadow():
    LC = lambda c: leafmat("lilac", "#8f7fb0", 0, .4, .6, light=1.1) if c == "lilac" else G_(c)  # noqa: E731
    h = lambda X, Y: -.95 + .15 * fbm(X * .3, Y * .22, 4, 8) + .9 * np.exp(-(((X - 9) / 9) ** 2 + ((Y - 52) / 15) ** 2)) + 1.5 * np.exp(-(((X + 13) / 11) ** 2 + ((Y - 74) / 18) ** 2)) - .55 * np.exp(-((X + 4.2 + 1.8 * np.sin(Y / 11)) / 1.0) ** 2) + .0010 * np.clip(Y - 90, 0, 999) ** 1.5  # noqa: E731
    sn = lambda X, Y: smooth(.10, .24, fbm(X * .32, Y * .24, 5, 32) + .0016 * (Y - 40))  # noqa: E731
    T, Y = np.meshgrid(np.linspace(-1, 1, 460), 5.5 + 420 * np.linspace(0, 1, 760) ** 2.2); X = T * .46 * (Y + 4); Z = h(X, Y); d = X - way(Y, .8); c = np.clip(sn(X, Y), 0, 1)[..., None]; g_ = (.55 + .9 * fbm(X * 1.1, Y * .7, 5, 17))[..., None]; G = (hx("#4c6a24") * (1 - .5 * g_) + hx("#8a8f3e") * .5 * g_) * (.8 + .5 * fbm(X * 4, Y * 2.4, 4, 18))[..., None]; rd = (np.exp(-((np.abs(d) - .74) / (.20 + .002 * Y)) ** 2) * .85 + .35 * np.exp(-(d / 1.0) ** 2))[..., None] * smooth(130, 60, Y)[..., None]; G = G * (1 - rd) + hx("#6b5238") * rd; K.mesh("land", np.stack([X, Y, Z + .06 * c[..., 0]], -1).reshape(-1, 3), K.grid_faces(460, 760), K.painted("grass", .95, 30, .5), np.clip(G * (1 - c) + K.SNOW * c, .003, 1).reshape(-1, 3))
    K.mesh("brook", [(-60, 10, -1.22), (40, 10, -1.22), (40, 90, -1.22), (-60, 90, -1.22)], [(0, 1, 2, 3)], plain("brookw", "#3a5a62", .05, vary=.4, scale=.7, bump=.25, dist=.03), soft=False); g = f1(h); kinds = []
    for col, n in (("white", 6), ("lilac", 6), ("cream", 5), ("lilac", 4)):
        P = Plant()
        for i in range(n):
            a = i * 2.4; q = .26 * math.sqrt(i / n); X_ = [np.array((q * math.cos(a), q * math.sin(a), 0)), np.array((q * 1.1 * math.cos(a), q * 1.1 * math.sin(a), .10)), np.array((q * 1.2 * math.cos(a), q * 1.2 * math.sin(a), r.uniform(.13, .20)))]; P.stalk(X_, .006, G_("stem"), .6, 3)
            for j in range(6): b = j * 1.047; P.leaf(X_[-1], (math.cos(b), math.sin(b), 1.0), .075, .026, LC(col), .1, .25, n=4, shape="petal")
            for j in range(3): b = r.uniform(0, 6.28); P.leaf(X_[0], (math.cos(b), math.sin(b), 1.1), .17, .012, G_("fern"), .3, .2, n=4, shape="lance")
        kinds.append(P)
    GR = Plant()
    for i in range(60): a = r.uniform(0, 6.28); q = .35 * math.sqrt(r.random()); GR.leaf((q * math.cos(a), q * math.sin(a), 0), (math.cos(a) * .4, math.sin(a) * .4, 1), r.uniform(.12, .28), .008, G_("lime" if i % 3 else "fern"), .3, .2, n=4, shape="lance")
    c = 0
    while c < 3400:
        y = 13 + 70 * r.random() ** 1.7; x = r.uniform(-1, 1) * (y * .27 + 2)
        if abs(x - float(way(y, .8))) < 1.3 or float(sn(np.array(x), np.array(y))) > .3: continue
        (kinds[int(abs(fbm(np.array([x * .2]), np.array([y * .16]), 2, 81)[0]) * 14) % 4] if c % 5 < 2 else GR).put((x, y, g(x, y)), r.uniform(0, 6), r.uniform(1.0, 1.9)); c += 1
    T_ = [bare(9, 120 + i, "birch", thick=.017, crook=.26, up=.85, leaf=leafmat("birchl", "#9ab544", 0, .5, light=1.4)) for i in range(3)]; [T_[i % 3].put((x, y, g(x, y)), r.uniform(0, 6), s) for i, (x, y, s) in enumerate(((5.2, 25, .85), (6.4, 28, .95), (-6.2, 34, .95), (9.6, 47, 1.0), (11.2, 50, 1.05), (8.6, 53, .95), (-14, 70, 1.1), (-12, 73, 1.0), (2.8, 82, 1.0)))]
    W = WALLS(); house(-9.0, 88, .2, 6, 5, 2.4, 3.4, W[3], g(-9, 88), light=0, door="lit", snow=.10); firs(70, h, 95, 260, lambda x, y: fbm(np.array([x * .03]), np.array([y * .03]), 3, 25)[0] > 0, (.7, 1.0)); ridge(260, 1000, 90, 6, 61, "#5d6570", .6, .4)
def sea():
    h = lambda X, Y: -.95 + .13 * fbm(X * .3, Y * .22, 4, 8) - 2.9 * smooth(15, 44, Y) - 3.6 * smooth(62, 78, Y) + 7.5 * np.exp(-(((X - 27) / 12) ** 2 + ((Y - 116) / 26) ** 2)) + 9 * np.exp(-(((X + 38) / 15) ** 2 + ((Y - 170) / 40) ** 2))  # noqa: E731
    T, Y = np.meshgrid(np.linspace(-1, 1, 460), 5.5 + 330 * np.linspace(0, 1, 760) ** 1.9); X = T * .46 * (Y + 4); Z = h(X, Y); d = X - way(Y); c = np.clip(smooth(.10, .3, fbm(X * .3, Y * .22, 5, 32)) * smooth(60, 25, Y), 0, 1)[..., None]; s = np.clip(np.hypot(*np.gradient(Z)) * 3 - .5, 0, 1)[..., None] * smooth(60, 80, Y)[..., None]; G = hx("#66753a") * (.6 + .8 * fbm(X * .9, Y * .6, 5, 17))[..., None]; rd = (np.exp(-((np.abs(d) - .74) / (.2 + .002 * Y)) ** 2) * .8 + .3 * np.exp(-(d / 1.0) ** 2))[..., None] * smooth(80, 50, Y)[..., None]; G = G * (1 - rd) + hx("#7a6448") * rd; G = G * (1 - s) + hx("#6a645a") * s
    K.mesh("land", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(460, 760), K.painted("grass", .95, 30, .5), np.clip(G * (1 - c) + K.SNOW * c, .003, 1).reshape(-1, 3)); g = f1(h); lv = -5.6; K.mesh("sea", [(-3000, 40, lv), (3000, 40, lv), (3000, 6000, lv), (-3000, 6000, lv)], [(0, 1, 2, 3)], plain("seaw", "#1f5262", .12, vary=.35, scale=.03, bump=.5, dist=.25), soft=False)
    W = WALLS(); wd = wood("boatw", "#1d1610", "#5a4630", "#8a7252", along=0); sail = [cloth("sail%d" % i, c_, "#9a8f78", through=.5) for i, c_ in enumerate(("#d9cfb4", "#b98a5a", "#cfc4a6"))]
    for i, (x, y) in enumerate(((-10.2, 50), (11.2, 53), (-13.5, 60), (16.0, 63), (-9.6, 67))): house(x, y, r.uniform(-.3, .3), 5.4, 4.6, 2.3, 3.0, W[i % 4], g(x, y) + .1, light=.6, snow=.10)
    def ship(x, y, s, a, k):
        n = 26; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)); X_ = 3.4 * s * U; Y_ = .95 * s * V * (1 - np.abs(U) ** 2.4) ** .7; Z_ = 1.15 * s * np.abs(V) ** 2.0 + .7 * s * U ** 4; c_, s_ = math.cos(a), math.sin(a); K.sheet(np.stack([x + X_ * c_ - Y_ * s_, y + X_ * s_ + Y_ * c_, lv - .45 * s + Z_], -1), wd, thick=.08); tube([(x, y, lv), (x, y, lv + 6.6 * s)], .09 * s, wd, 7); tube([(x - 2.0 * s * c_, y - 2.0 * s * s_, lv + 5.9 * s), (x + 2.0 * s * c_, y + 2.0 * s * s_, lv + 5.9 * s)], .06 * s, wd, 6); U, V = np.meshgrid(np.linspace(-1, 1, 22), np.linspace(0, 1, 22)); w = 1.95 * s * (1 + .12 * V); b = .55 * s * np.sin(V * math.pi * .9) * (1 - U ** 2); sheet(np.stack([x + w * U * c_ + b * s_, y + w * U * s_ - b * c_, lv + 5.85 * s - 4.0 * s * V], -1), sail[k])
    ship(-9, 112, 1.25, .3, 0); ship(6.5, 150, 1.3, -.2, 1); ship(-18, 220, 1.5, .1, 2); ship(16, 330, 1.7, .3, 0); p = wood("fence", "#221a13"); [plank((-1.0 + .02 * i, 82 + i * .9, lv + 1.0), (1.4 + .02 * i, 82 + i * .9, lv + 1.0), .85, .1, mat=p) for i in range(24)]; [beam((x, 82 + 3.4 * i, lv - 2), (x, 82 + 3.4 * i, lv + 1.7), .22, .22, p) for i in range(7) for x in (-1.0, 1.7)]
    st = plain("farstone", "#565049"); x, y = 25, 118; z = g(x, y); K.lathe([(0, 0), (1.9, 0), (1.45, 7.5), (1.9, 7.6), (1.9, 8.1), (0, 8.1)], plain("beacon", "#a39c8c", .9, vary=.4, scale=1), (x, y, z - .4), n=18); lump((x, y, z + 8.4), (.8, .8, .9), glow("beaconf", (1, .45, .12), 9), .2).lightgroup = "lamps"; lamp((x, y, z + 9.4), 900, EMBER, .5, "lamps"); T_ = bare(6, 131, "bark", crook=.4, depth=3, leaf=leafmat("birchl", "#9ab544", 0, .5, light=1.4)); T_.put((-4.6, 22, g(-4.6, 22)), 1, .8); T_.put((6.0, 34, g(6, 34)), 2, .9); mark("glitter", (-14, 160, lv)); mark("gulls", (0, 90, 2))
def feast():
    h = lambda X, Y: -.95 + .08 * fbm(X * .4, Y * .3, 4, 8) + .012 * Y  # noqa: E731
    land(h, "#5a4838", lambda X, Y: .55 * np.exp(-((X - way(Y, .5)) / 2.6) ** 2) * smooth(-.2, .3, fbm(X, Y * .7, 4, 3)), a=.5, far=260, ruts=.5); g = f1(h); W = WALLS(); wd = wood("frame", "#140e0a")
    for s in (-1, 1):
        y = 20.0 if s < 0 else 22.5
        while y < 96: w = r.uniform(6, 8); x = float(way(y + w / 2, .5)) + s * (5.9 + r.uniform(0, .7)); house(x, y + w / 2, s * 1.45, w - .5, 6.0, r.uniform(2.9, 3.8), r.uniform(3.2, 4.4), W[int(y * 7) % 4], g(x, y), light=.96, big=True, door="lit" if r.random() < .5 else None, power=5); y += w + r.uniform(.1, 1.0)
    cols = ((1, .55, .20), (1, .40, .12), (1, .72, .34)); n = 0
    for i, y in enumerate((17.5, 21.5, 26, 31, 37, 44, 52, 62, 74)):
        xc = float(way(y, .5)); z = g(xc, y) + 4.4 + .25 * math.sin(i * 2); P = [(xc - 3.3 + 6.6 * t, y + .3 * math.sin(i + t * 3), z - 1.15 * math.sin(t * math.pi) + .1 * math.sin(i * 3) * t) for t in np.linspace(0, 1, 15)]; tube(P, .010, wood("rop", "#2a2118"), 4)
        for j in range(1, 14, 2 if i < 5 else 3): x, yy, zz = P[j]; o = K.lathe([(0, 0), (.09, .02), (.125, .12), (.115, .22), (.06, .27), (0, .27)], glow("lan%d" % (n % 3), cols[n % 3], 5), (x, yy, zz - .30), n=12); [setattr(q, "lightgroup", "lamps") for q in (o if isinstance(o, (list, tuple)) else [o]) if q is not None]; n += 1
        lamp((xc, y, z - .9), 95, WARM, .5, "lamps")
    for s in (-1, 1): x = float(way(15.4, .5)) + s * 2.6; beam((x, 15.4, -1.2), (x, 15.4, 3.75), .30, .30, wd); lamp((x - s * .3, 15.0, 1.3), 24, WARM, .1, "lamps")
    xg = float(way(15.4, .5)); beam((xg - 3.2, 15.4, 3.72), (xg + 3.2, 15.4, 3.72), .24, .28, wd); [K.plant((3, 9.0, .45), (xg - 3 + i * .5, 15.35, 3.40 + .1 * math.sin(i * 2)), i, .055) for i in range(13)]
    fir = (float(way(104, .5)), 104.0); K.plant((5, 14.0, .45), (*fir, g(*fir)), 0, 1.0); [setattr(lump((fir[0] + 3.6 * (1 - t) * math.cos(t * 40), fir[1] - 3.6 * (1 - t) * abs(math.sin(t * 40)) - .3, g(*fir) + 1.4 + 11 * t), (.17,) * 3, glow("lan0", cols[0], 5), .05, sub=2), "lightgroup", "lamps") for t in np.linspace(.02, .98, 40)]; lamp((fir[0], fir[1] - 5, g(*fir) + 4), 900, WARM, 1, "lamps"); st = plain("farstone", "#565049"); beam((fir[0] + 9, 122, 0), (fir[0] + 9, 122, 15), 5, 5, st); firs(60, h, 130, 240, lambda x, y: True, (.8, 1.1)); ridge(260, 900, 74, 0, 63, "#575866", .6, .5)
ALL = dict(burnt=burnt, field=field, wood=wood_, graves=graves, farm=farm, bridge=bridge, marsh=marsh, tower=tower, forest=forest, lake=lake, mill=mill, village=village, meadow=meadow, sea=sea, feast=feast); ALL["pass"] = pass_
SUNS = dict(burnt=(.62, .55, .32), field=(-.55, .62, .28), wood=(.35, .75, .50), graves=(-.42, .75, .42), farm=(.70, .20, .34), bridge=(-.62, .30, .42), marsh=(.40, .80, .22), tower=(-.80, .35, .30), forest=(-.5, .5, .62), lake=(.75, .25, .38), mill=(.68, .10, .36), village=(-.80, .30, .24), meadow=(-.62, -.05, .55), sea=(-.10, .93, .28), feast=(.6, .5, .5)); SUNS["pass"] = (-.82, .20, .32)
if __name__ == "__main__":
    start(); K.seed(17); ALL[NAME](); sun(SUNS[NAME], 3.0, (1, 1, 1), 1.4, "sun"); os.environ["CROP"] = ".29,.06,.71,.66"; K.LIGHTS.setdefault("marks", {})
    shoot("road_" + NAME, (.0, -1.05, 1.42), (0, 3.4, .88), 74, ["amb", "sun", "lamps"], size=(1600, 850), samples=36, world=(1, 1, 1), world_group="amb", clear=True)
