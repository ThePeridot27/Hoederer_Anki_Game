"""The war table as one sees it leaning over it: the door on two barrels that stands in the hall (hall.py), from above.

    python wartable.py shoot OUT [--what table,things,open,report,...] [--size 1.0] [--samples 120]
    python wartable.py pack OUT        writes addon/web/img/table/w_*.webp and web/js/wartable_art.js
    python wartable.py look OUT        one picture of it all, to judge by

A point of the page is two millimetres here; the page's table is 1280 x 620, x to the right, y down. What always lies there
is one picture; what may be missing (a letter, the map, the bowl) is taken with everything on the table and cut out of that,
so its shadow and the light on it are right. Everything is taken twice: by day, and by lantern, candle and the hearth at the
right; the page lays one over the other as the hour wants it. Text is never in the picture.
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
WEB = os.path.join(HERE, "..", "..", "..", "addon", "web")
import numpy as np  # noqa: E402

MM = .002  # metres to a point of the page
VIEW = (-260, -190, 1800, 1000)  # what the picture covers on the page: left, top, width, height
DOT = 1.5  # points of the picture to a point of the page
EYE = 3.6  # metres above the table
LIGHTS = ("day", "lamp", "candle", "soft", "fire")

SHEET, SLIP, ROLL = (384, 8, 408, 400), (848, 164, 420, 80), (484, 424, 784, 188)
LETTER, MAP = (848, 8, 202, 140), (1066, 8, 202, 140)
REPORT, LETTER_R = (384, 14, 652, 484), (1058, 14, 202, 140)
BOOK, PURSE, WATER = (918, 306), (1058, 306), (1198, 306)
# what the page cuts out, a little wider than the thing, for its shadow (left, top, width, height)
CUTS = {"letter": (828, -10, 236, 172), "map": (1052, -10, 240, 172), "book": (850, 250, 138, 108), "purse": (990, 250, 138, 108), "water": (1130, 250, 138, 108), "letter_r": (1038, -4, 240, 172)}


PARTS = {"things": (820, -20, 480, 390), "open": (820, -20, 250, 190), "report_things": (1030, -14, 260, 190), "report_open": (1030, -14, 260, 190)}  # what is missing now and then needs no whole picture


def place(x, y, z=0.0):
    return (x * MM, -y * MM, z)


def middle(r):
    return place(r[0] + r[2] / 2, r[1] + r[3] / 2)


def build(what):
    import kit as K
    import rooms as R
    from kit import fbm, smooth

    def leaf(r, rot=0.0, sd=1, col="#cfc4a8", z=.0075, curl=.010, folds=(), stains=(), draw=None, corner=None, deckle=1.0):
        """A sheet of rag paper: no straight edge, no even tone. r: its place on the page. folds: (across?, where -1..1). corner: which one curls up, and how much."""
        w, h = r[2] * MM, r[3] * MM
        n = int(np.clip(r[2] * 1.15, 200, 900)); m = int(np.clip(r[3] * 1.15, 110, 640))
        U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m))
        X, Y = U * w / 2, V * h / 2
        rag = (.0030 * fbm(X * 22 + sd, Y * 22, 4, sd) + .0016 * fbm(X * 90, Y * 90, 3, sd + 1)) * deckle
        X = X + rag * np.sign(U) * smooth(.90, 1, np.abs(U)) - .0035 * smooth(.2, .6, fbm(Y * 9 + sd, U * .1, 3, sd + 2)) * np.sign(U) * smooth(.93, 1, np.abs(U))
        Y = Y + rag * np.sign(V) * smooth(.90, 1, np.abs(V))
        Z = z + curl * (.35 * np.abs(U) ** 6 + .30 * np.abs(V) ** 6) + .0018 * (fbm(X * 5, Y * 5, 3, sd + 3) + .6) + .0006 * fbm(X * 40, Y * 40, 3, sd + 5)
        c = np.ones((m, n, 3)) * np.array(K.hexc(col))
        c = c * (1 + .09 * fbm(X * 2.6, Y * 2.6, 3, sd + 4)[..., None] + .035 * fbm(X * 260, Y * 60, 3, sd + 6)[..., None] + .02 * fbm(X * 50, Y * 260, 2, sd + 8)[..., None])
        edge = np.minimum(np.minimum(w / 2 - np.abs(U * w / 2), h / 2 - np.abs(V * h / 2)), .05)
        c = c * (1 - .30 * np.exp(-edge / .006) * (.6 + .8 * np.clip(fbm(X * 14, Y * 14, 4, sd + 7) + .3, 0, 1)))[..., None] * np.array((1, .985, .95)) ** (np.exp(-edge / .03)[..., None] * 2)
        for across, at in folds:
            d = np.abs((V if across else U) - at) * (h if across else w) / 2
            Z = Z + .0022 * np.exp(-d / .010); c = c * (1 - .22 * np.exp(-(d / .0011) ** 2) + .06 * np.exp(-(d / .006) ** 2))[..., None]
        for x, y, rr, k in stains:  # a cup stood there
            d = np.hypot(X - x, Y - y) + .0012 * fbm(X * 60, Y * 60, 3, sd + 9)
            c = c * (1 - k * (np.exp(-((d - rr) / .0016) ** 2) * (.55 + .45 * np.clip(np.sin(np.arctan2(Y - y, X - x) * 1.0 + sd) + .4, 0, 1)) + .16 * (d < rr)))[..., None] ** np.array((.8, 1.0, 1.25))
        if corner:
            su, sv, k = corner
            d = np.maximum(0, (su * U + sv * V) / 2 - .72) / .28
            Z = Z + k * d ** 1.6
        if draw is not None: c = c * (1 - np.clip(draw(U, V), 0, 1)[..., None] * np.array((.70, .76, .82)))
        o = K.mesh("sheet", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(n, m), K.painted("rag", .92, grain=420, bump=.03), np.clip(c, 0, 1).reshape(-1, 3))
        return K.turn([o], middle(r), (0, 0, rot))

    def table():
        oak = K.wood("door", "#1a120c", "#38281c", "#5d4531", along=0, scale=1.0, rough=.72, wear=.7, bump=.7)
        for k in range(9):
            y = .206 * 2 - k * .206
            K.plank((.672 + K.R.uniform(-.014, .014), y, -.025 + K.R.uniform(-.0015, .0015)), (2.80 + K.R.uniform(-.02, .02), y + K.R.uniform(-.003, .003), -.025 + K.R.uniform(-.0015, .0015)), .2025, .050, mat=oak)
        for x in (.713, 2.72):
            K.plank((x, .55, .004), (x, -1.40, .004), .058, .010, mat=K.iron("strap", "#25221f", "#3f2618", .55))
            for k in range(9):
                for s in (-.055, .055): K.lathe([(0, 0), (.012, 0), (.009, .006), (0, .0075)], K.iron(), (x, .412 - k * .206 + s, .008), n=10)
        K.slab(-.9, 4.2, -2.4, 1.2, -.87, 21, .03, damp=.5)
        # wax that ran, and what fell off a loaf
        T = K.plain("tallow", "#cbbb93", .5, vary=.1)
        for x, y, r in ((452, 412, .010), (462, 420, .006), (834, 330, .007), (806, 336, .005)): K.lathe([(0, .0035), (r * .7, .003), (r, 0), (0, 0)], T, place(x, y), n=18, wob=.25)
        # the lantern everybody carries in, and the candle in the middle
        K.lantern(place(420, 546), 1.22, "lamp", (0, 0, 14))
        R.candle(place(*((820, 258) if not what.startswith("report") else (1112, 268))), .070, .019, "candle", True, .034)
        K.cup(place(372, 442), r=.038, h=.074, rot=2.6)

    def feather():
        """A goose quill lying flat: a bare stem for the hand, the vane splitting towards the end."""
        F = K.plain("feather", "#b4ab99", .8, vary=.35, scale=40, bump=.3)
        P = lambda t: (t * .215, .016 * math.sin(t * 2.6), .003 + .004 * math.sin(t * 3.1))
        K.tube([P(t) for t in np.linspace(0, 1, 16)], .0019, K.plain("stem", "#c9bd9f", .5), 6)
        n = 60
        for s in (-1, 1):
            V = []
            for i, t in enumerate(np.linspace(.30, 1, n)):
                x, y, z = P(t); w = (.013 if s > 0 else .019) * math.sin(min(1, (t - .30) / .60) * math.pi / 2) ** .7 * (1 - max(0, (t - .86) / .14) ** 2) * (1 - (.45 if i % 13 in (5, 6) else 0) * (s < 0))
                V += [(x, y, z), (x + w * .75, y + s * w, z + .0015)]
            K.mesh("vane", V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)], F)

    def purse(at):
        """A leather bag, drawn shut, on its side a little: seen from above its folds run to the string."""
        H = K.plain("purse", "#4a3524", .6, vary=.5, scale=30, bump=.35, dist=.002)
        n, m = 120, 60
        a, t = np.meshgrid(np.linspace(0, 2 * math.pi, n), np.linspace(0, 1, m))
        prof = np.interp(t, (0, .10, .32, .55, .74, .84, .90, .96, 1), (.0, .040, .060, .058, .034, .015, .0135, .024, .027))
        hi = np.interp(t, (0, .10, .32, .55, .74, .84, .90, .96, 1), (0, .001, .018, .042, .062, .071, .076, .084, .086))
        fold = np.interp(t, (0, .35, .84, 1), (0, .06, .24, .28))
        rr = prof * (1 + fold * (.6 * np.sin(a * 11 + 1.5 * np.sin(a * 2)) + .4 * np.sin(a * 7 + 2)) + .06 * np.sin(a * 2 + 1) + .03 * np.sin(a * 3 + 2.4))
        V = np.stack([rr * np.cos(a) + .010 * t, rr * np.sin(a) - .012 * t, hi], -1).reshape(-1, 3)
        with K.made() as it:
            K.mesh("bag", V, K.grid_faces(n, m), H)
            K.tube([((.0165 + .001 * k) * math.cos(u) + .0088, (.0165 + .001 * k) * math.sin(u) - .0106, .0735 + k * .0022) for k in range(2) for u in np.linspace(0, 6.283, 26)], .0016, K.plain("hemp", "#8a7450", .95, vary=.35, scale=90, bump=.8), 6)
            K.tube([(.024, -.014, .074), (.040, -.020, .058), (.058, -.032, .030), (.060, -.052, .004), (.074, -.060, .003)], .0014, K.plain("hemp", "#8a7450", .95, vary=.35, scale=90, bump=.8), 6)
        K.turn(it, at, (0, 0, 25))

    def knife(at, rot):
        import hall
        K.turn(hall.lathe_knife(), (*at[:2], .016), (0, 0, rot))

    def seal(at, r=.017, broken=False):
        wax = K.plain("wax", "#6e1a12", .34, vary=.25, scale=60, bump=.25, dist=.002)
        n = 44
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        rr = r * (1 + .09 * np.sin(a * 3 + 1) + .06 * np.sin(a * 5 + 2.2) + .03 * np.sin(a * 9))
        rings = [(1.0, 0), (1.02, .0024), (.94, .0042), (.80, .0044), (.72, .0026), (.0, .0026)]
        V = np.array([[(q * rr[i] * math.cos(a[i]), q * rr[i] * math.sin(a[i]), z + .0004 * math.sin(a[i] * 4)) for i in range(n)] for q, z in rings]).reshape(-1, 3)
        F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n)]
        it = [K.mesh("seal", V, F, wax)]
        with K.made() as mark:  # the flame that is pressed into it
            K.tube([(0, -.006, .0028), (-.0042, -.001, .0032), (-.0012, .0030, .0032), (.0004, .0078, .0030)], .0009, wax, 6)
            K.tube([(0, -.006, .0028), (.0044, -.0014, .0032), (.0026, .0022, .0032), (.0004, .0078, .0030)], .0009, wax, 6)
        return K.turn(it + list(mark), at, (0, 0, 12))

    def letter(r, broken=False):
        if broken: leaf(r, .8, 31, "#d4c9ae", .008, .012, folds=((True, .30), (True, -.36)), corner=(1, 1, .030)); return
        def flaps(U, V):  # the fold of the flap, and the ones underneath showing through
            f = lambda d: .55 * smooth(.012, .004, np.abs(d))
            return np.maximum(np.maximum(f(V - (1 - 1.02 * (1 - np.abs(U)))) * (V > -.03), .5 * f(V + 1 - .92 * (1 - np.abs(U))) * (V < -.03)), .10 * (V < 1 - 1.02 * (1 - np.abs(U))) * smooth(.14, 0, (1 - 1.02 * (1 - np.abs(U))) - V))
        leaf(r, -.9, 30, "#ccc0a2", .008, .004, draw=flaps, deckle=.5)
        seal((middle(r)[0], middle(r)[1] + .012, .0125))

    def map_(r):
        leaf(r, 1.4, 41, "#c2b189", .008, .010, folds=((False, -.34), (False, .32), (True, .02)), draw=valley(), corner=(-1, 1, .022))
        K.lump((middle(r)[0] + .165, middle(r)[1] + .095, .006), (.024, .019, .014), K.plain("pebble", "#5d5850", .8, vary=.4, scale=9), .12)

    def valley():
        """Drawn from memory with a bad pen: a ridge, a wood, a river, the road along it, and a cross."""
        import cv2
        r, (W, H) = np.random.default_rng(7), (1616, 1120)
        im = np.zeros((H, W), np.uint8)

        def pen(P, w=5, k=235):
            P = np.array(P, float); t = np.linspace(0, 1, len(P)); q = np.linspace(0, 1, max(12, int(np.abs(np.diff(P, axis=0)).sum() / 9)))
            X = np.stack([np.interp(q, t, P[:, i]) for i in (0, 1)], -1) + np.cumsum(r.normal(0, .55, (len(q), 2)), 0) * .8
            for i in range(len(q) - 1): cv2.line(im, tuple(int(v * 16) for v in X[i]), tuple(int(v * 16) for v in X[i + 1]), int(k * r.uniform(.72, 1)), max(1, int(round(w * (.75 + .4 * math.sin(i * .37 + P[0, 0]))))), cv2.LINE_AA, 4)
        for i in range(17):  # the ridge, shaded away from the light
            x, y, h = 110 + i * 84 + r.uniform(-16, 16), 250 + 60 * math.sin(i * 1.1) + r.uniform(-18, 18), r.uniform(62, 128)
            pen([(x - h * .62, y), (x - h * .2, y - h * .62), (x, y - h), (x + h * .24, y - h * .5), (x + h * .66, y + 4)], 6)
            for k in range(5): pen([(x + h * .05 + k * h * .10, y - h * (.80 - k * .15)), (x + h * .02 + k * h * .12, y - h * (.40 - k * .08))], 3, 170)
        X = np.linspace(-20, W + 20, 60); Y = 640 + 95 * np.sin(X / 260 + .6) - (X - 800) * .13
        pen(np.stack([X, Y], -1), 6); pen(np.stack([X, Y + 26 + 8 * np.sin(X / 90)], -1), 5)
        for i in range(0, 58, 5): pen([(X[i], Y[i] + 12), (X[i] + 34, Y[i + 1] + 13)], 2, 130)
        Q = np.stack([X, Y - 78 + 22 * np.sin(X / 170)], -1)
        for i in range(2, 58, 2): pen(Q[i:i + 2], 5, 220)
        for i in range(34):  # the wood
            x, y = 210 + r.uniform(0, 420), 800 + r.uniform(0, 170); pen([(x, y), (x, y - 34)], 3, 190); pen([(x - 15, y - 12), (x, y - 40), (x + 15, y - 12)], 4, 210)
        for a, b in (((1016, 808), (1064, 862)), ((1064, 806), (1014, 864))): pen([a, b], 9)
        pen([(1180, 830), (1250, 822), (1330, 838), (1300, 850)], 3, 170); pen([(1190, 868), (1290, 862)], 3, 150)
        im = cv2.GaussianBlur(im, (0, 0), 1.6).astype(np.float32) / 255
        return lambda U, V: .92 * cv2.remap(im, ((U * .5 + .5) * (W - 1)).astype(np.float32), ((.5 - V * .5) * (H - 1)).astype(np.float32), cv2.INTER_AREA if False else cv2.INTER_LINEAR)

    def things():
        m = place(*BOOK)
        with K.made() as it:
            R.book((0, 0, 0), .046, .165, .235, "#2b3532", flat=True)
            hide = K.plain("strap", "#4a3222", .6, vary=.4, scale=40, bump=.3)
            for x in (-.060, .062): K.mesh("strap", R._box(x, .002, .0245, .017, .176, .0485), R.BOXF, hide, soft=False)
        K.turn(it, (m[0] + .004, m[1], .001), (0, 0, 9))
        with K.made() as it: feather()
        K.turn(it, (m[0] - .075, m[1] - .048, .0515), (0, 0, 16))
        m = place(*PURSE)
        purse((m[0] - .016, m[1] + .010, 0))
        brass = K.plain("brass", "#8a6a36", .34, 1.0, vary=.4, scale=60, bump=.3, dist=.001)
        for x, y, z, t in ((.075, -.030, 0, 0), (.094, -.012, 0, 0), (.082, -.020, .0030, 6), (.060, -.052, 0, 0)): K.lathe([(0, 0), (.0125, 0), (.0128, .0014), (.0125, .0028), (.0104, .0028), (.0100, .0022), (0, .0022)], brass, (m[0] + x, m[1] + y, z), n=26, tilt=(t, 0, 0))
        m = place(*WATER)
        w = K.wood("bowl", "#1c120b", "#38271a", "#58402b", along=0, rough=.5, wear=.2)
        K.lathe([(0, 0), (.055, 0), (.062, .008), (.088, .030), (.099, .058), (.0965, .061), (.0925, .058), (.082, .034), (.050, .014), (0, .012)], w, m, n=64)
        K.lathe([(0, .046), (.0895, .046)], K.plain("black water", "#030405", .03, vary=0, bump=0), m, n=48)

    table()
    if what in ("table", "things", "open"):
        leaf(SHEET, .45, 11, curl=.012, folds=((True, .02), (False, .0)), stains=((.29, -.30, .040, .30),), corner=(-1, -1, .020))
        knife(place(752, 24), 14)
        leaf(SLIP, -.5, 12, "#cabe9f", .0075, .006, corner=(1, -1, .012))
        leaf(ROLL, .15, 13, "#c9bd9d", .0075, .020, folds=(), stains=((-.60, .10, .038, .14),))
        K.lump(place(1246, 598, .020), (.030, .022, .017), K.plain("pebble", "#5d5850", .8, vary=.4, scale=9), .12)
        K.lathe([(0, 0), (.026, 0), (.030, .012), (.024, .034), (.013, .040), (.014, .047), (.009, .047), (0, .036)], K.plain("inkpot", "#20242a", .25, vary=.2), place(808, 396), n=24)
    if what in ("things", "open"):
        letter(LETTER, what == "open")
        map_(MAP)
        things()
    if what in ("report", "report_things", "report_open"):
        leaf(REPORT, -.35, 14, curl=.014, folds=((True, .0), (False, .02)), stains=((.50, .34, .040, .24),), corner=(1, -1, .024))
        knife(place(980, 34), 10)
    if what in ("report_things", "report_open"): letter(LETTER_R, what == "report_open")


def shoot(A):
    import bpy
    import kit as K
    from mathutils import Vector
    for what in A.what.split(","):
        S = K.fresh(); K.FLAMES.clear(); K.OPENINGS.clear(); K.LIGHTS = {}
        build("report" if False else what)
        w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .16
        vl = S.view_layers[0]
        for g in LIGHTS: vl.lightgroups.add(name=g)
        w.lightgroup = "day"

        def area(name, at, to, size, power):
            l = bpy.data.lights.new(name, "AREA"); l.shape, l.size, l.energy = "DISK", size, power
            o = bpy.data.objects.new(name, l); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); o.lightgroup = name; S.collection.objects.link(o)
        area("day", (.2, 2.6, 3.0), (1.5, -.7, 0), 1.7, 190)  # the open door, up at the left
        area("fire", (4.4, .15, .55), (1.4, -.6, .1), .9, 60)  # the hearth, low, from the right
        for f in K.FLAMES:
            l = bpy.data.lights.new("lamp", "POINT"); l.energy, l.shadow_soft_size = 26, .020; o = bpy.data.objects.new("lamp", l); o.location = f["at"]; o.lightgroup = f["group"]; S.collection.objects.link(o)
        for x, y, e in ((500, 380, 9), (1100, 330, 9)):  # what the light gives back from a face, a wall, a sleeve: nothing on the table lies in the black
            l = bpy.data.lights.new("lamp", "AREA"); l.shape, l.size, l.energy = "DISK", 1.2, e; o = bpy.data.objects.new("soft", l); o.location = (*place(x, y)[:2], 1.5); o.lightgroup = "soft"; S.collection.objects.link(o)
        c = bpy.data.cameras.new("cam"); c.sensor_fit, c.angle = "HORIZONTAL", 2 * math.atan(VIEW[2] * MM / 2 / EYE); c.clip_start, c.clip_end = .05, 50
        o = bpy.data.objects.new("cam", c); o.location = place(VIEW[0] + VIEW[2] / 2, VIEW[1] + VIEW[3] / 2, EYE); S.collection.objects.link(o); S.camera = o
        S.render.engine, S.cycles.device = "CYCLES", "CPU"
        S.render.resolution_x, S.render.resolution_y = int(VIEW[2] * DOT * A.size), int(VIEW[3] * DOT * A.size)
        q = S.cycles; q.samples, q.use_adaptive_sampling, q.use_denoising = A.samples, False, False; q.max_bounces, q.diffuse_bounces, q.glossy_bounces = 5, 3, 2; q.caustics_reflective = q.caustics_refractive = False; q.sample_clamp_indirect = 5
        part = [float(v) for v in A.part.split(",")] if A.part else PARTS.get(what) if A.size == 1 else None
        if part:
            q = S.render; q.use_border = q.use_crop_to_border = True
            q.border_min_x, q.border_max_x = (part[0] - VIEW[0]) / VIEW[2], (part[0] + part[2] - VIEW[0]) / VIEW[2]
            q.border_max_y, q.border_min_y = 1 - (part[1] - VIEW[1]) / VIEW[3], 1 - (part[1] + part[3] - VIEW[1]) / VIEW[3]
        vl.cycles.denoising_store_passes = True
        im = S.render.image_settings; im.media_type = "MULTI_LAYER_IMAGE"; im.file_format, im.color_depth = "OPEN_EXR_MULTILAYER", "16"
        S.render.filepath = os.path.join(A.out, f"w_{what}.exr")
        json.dump({"order": LIGHTS, "part": part or VIEW}, open(os.path.join(A.out, f"w_{what}.json"), "w"))
        bpy.ops.render.render(write_still=True)
        print("taken:", what, flush=True)


SEEN = {}


def mixed(path, hour):
    """One picture out of the lights: by day, or at night."""
    import pack
    if path not in SEEN:
        SEEN.clear()
        SEEN[path] = pack.layers(pack.load(path), LIGHTS)
    alb, L = SEEN[path]
    T, F, D, N = np.array((1, .68, .39)), np.array((1, .46, .17)), np.array((.74, .86, 1.0)), np.array((.45, .62, 1))
    mix = {"day": (D * .70, T * .26, T * .08, T * .08, F * .14), "night": (N * .07, T * .92, T * .32, T * .86, F * .72)}[hour]
    E = sum(np.minimum(L[g], 2.2)[..., None] * c for g, c in zip(LIGHTS, mix))
    c = alb * E * (1.0 if hour == "day" else 1.0)
    H, W = c.shape[:2]
    y, x = np.mgrid[0:H, 0:W]
    q = json.load(open(path[:-4] + ".json"))["part"]
    X, Y = q[0] + x / W * q[2], q[1] + y / H * q[3]
    dark = np.clip((345 - X) / (240 if hour == "day" else 420), 0, 1) ** .8 * (.97 if hour == "day" else .88) + np.clip((X - 1290) / 260, 0, 1) * .7 + np.clip((-20 - Y) / 170, 0, 1) * .6 + np.clip((Y - 640) / 170, 0, 1) * .7  # where he stands, and what is past the table
    c = c * np.clip(1 - dark, .02, 1)[..., None]
    c = c * (c * 2.51 + .03) / (c * (c * 2.43 + .59) + .14)
    return np.clip(c, 0, 1) ** (1 / 2.2)


def look(A):
    import cv2
    for what in A.what.split(","):
        out = [mixed(f"{A.out}/w_{what}.exr", h) for h in ("night", "day")]
        H, W = out[0].shape[:2]
        a = out if json.load(open(f"{A.out}/w_{what}.json"))["part"] != list(VIEW) else [v[int(.14 * H):int(.86 * H), int(.145 * W):int(.856 * W)] for v in out]
        cv2.imwrite(f"{A.out}/w_{what}.jpg", (np.vstack(a) * 255).astype(np.uint8)[..., ::-1], [1, 92])


def pack_(A):
    """The pictures for the page, and where each one goes."""
    import cv2
    out, js, where = os.path.join(WEB, "img", "table"), os.path.join(WEB, "js", "wartable_art.js"), {}
    if os.path.exists(js):  # what isn't packed again keeps its place
        t = open(js).read(); where = json.loads(t[t.index("{"):t.rindex(";")])

    def cut(what, hour):
        q = json.load(open(f"{A.out}/w_{what}.json"))["part"]
        return mixed(f"{A.out}/w_{what}.exr", hour), q

    def save(name, im, alpha=None, quality=90):
        v = (im * 255 + .5).astype(np.uint8)[..., ::-1]
        if alpha is not None: v = np.dstack([v, (alpha * 255 + .5).astype(np.uint8)])
        cv2.imwrite(os.path.join(out, name + ".webp"), v, [cv2.IMWRITE_WEBP_QUALITY, quality])
    whole = {"table": "w_table", "report": "w_report"}
    pieces = {"things": {"w_letter": "letter", "w_map": "map", "w_book": "book", "w_purse": "purse", "w_water": "water"}, "open": {"w_open": "letter"}, "report_things": {"wr_letter": "letter_r"}, "report_open": {"wr_open": "letter_r"}}
    for what in A.what.split(","):
        for hour in ("day", "night"):
            im, q = cut(what, hour)
            if what in whole:
                save(f"{whole[what]}_{hour}", im); where[whole[what]] = [int(v) for v in q]
            for name, box in pieces.get(what, {}).items():
                b = CUTS[box]
                x, y = int(round((b[0] - q[0]) * DOT)), int(round((b[1] - q[1]) * DOT)); w, h = int(b[2] * DOT), int(b[3] * DOT)
                c = im[y:y + h, x:x + w]; assert c.shape[:2] == (h, w), (name, c.shape, w, h)
                Y, X = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(X, w - 1 - X), np.minimum(Y, h - 1 - Y)) / (7 * DOT)
                save(f"{name}_{hour}", c, np.clip(e, 0, 1), 90); where[name] = list(b)
    open(js, "w").write("/* Made by tools/art/camp/wartable.py: where each picture of the war table goes (left, top, width, height). Don't edit. */\nwindow.WARTABLE = " + json.dumps(where, separators=(",", ":")) + ";\n")
    print("packed", sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out) if f.startswith(("w_", "wr_"))) // 1024, "KB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("do", choices=["shoot", "look", "pack"])
    ap.add_argument("out")
    ap.add_argument("--what", default="table,things,open,report,report_things,report_open")
    ap.add_argument("--size", type=float, default=1.0)
    ap.add_argument("--samples", type=int, default=120)
    ap.add_argument("--part", help="only this part of the page: left,top,width,height")
    A = ap.parse_args()
    os.makedirs(A.out, exist_ok=True)
    {"shoot": shoot, "look": look, "pack": pack_}[A.do](A)
