"""The book wagon: her shelves on wheels, a bench with a quilt, a lamp that swings. Out of the back lies the road one has already come."""
import sys, random
from theme import *; import yard
from kit import fbm, smooth, beam, plank, tube, rope, plain, wood, cloth, sheet, hang
ST = 0  # only the inside: what lies behind it is in roads.py, one picture for each place on the way
Y0, Y1, HWD, SIDE, FL = -1.6, 3.45, 1.24, .98, .35
BOOKS = ("#4a2c1c", "#5a3c26", "#38281e", "#31392f", "#66482c", "#4c3a2a", "#5a2a22", "#2c333c", "#776646", "#3c4334", "#52392a", "#2b2521", "#6e5638", "#443024")
def over(t): return HWD * math.cos(t), SIDE + 1.22 * max(0, math.sin(t)) ** .9
def cover():
    C = cloth("cover", "#8f7d5c", "#54442f", through=.42, seams=6); a = np.linspace(0, math.pi, 64); arc = np.array([over(t) for t in a])
    prof = np.concatenate([np.stack([np.full(10, HWD + .01), np.linspace(FL - .02, SIDE - .02, 10)], -1), arc, np.stack([np.full(10, -HWD - .01), np.linspace(SIDE - .02, FL - .02, 10)], -1)]); ys = np.linspace(Y0, Y1, 90); P = np.zeros((90, len(prof), 3))
    P[..., 0], P[..., 2], P[..., 1] = prof[:, 0], prof[:, 1], ys[:, None]; P[..., 2] -= .05 * np.sin((ys[:, None] - Y0) / ((Y1 - Y0) / 4) * math.pi) ** 2 * smooth(1.05, 1.9, prof[:, 1]); P[..., 0] += .018 * fbm(P[..., 1] * 2, P[..., 2] * 2, 4, 3); sheet(P, C)
    W = wood("hoop", "#2a1a0f", "#6b4526", "#a37746", along=0, rough=.55)
    for y in np.linspace(Y0, Y1, 5): tube([(.985 * over(t)[0], y, SIDE + .985 * (over(t)[1] - SIDE)) for t in np.linspace(0, math.pi, 34)], .024, W, 10)
    back(W)
def flapcloth(name, col, stain, **kw):
    """Canvas that the wind can take: how much of it stands in its colour attribute and is given out as a light of its own (group flap), so the page knows where to move the picture."""
    m = cloth(name, col, stain, **kw); t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; t.links.new(a.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.0; return m
def flap(P, w, mat):
    m, n = P.shape[:2]; U, V = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m)); o = K.mesh("flap", P.reshape(-1, 3), K.grid_faces(n, m), mat, np.repeat(np.clip(w, 0, 1).reshape(-1, 1), 3, 1), uv=np.stack([U, V], -1).reshape(-1, 2)); q = o.modifiers.new("s", "SUBSURF"); q.levels = q.render_levels = 1; o.lightgroup = "flap"; return o
def back(W):
    """The open back: two halves of the cover tied to the sides by hand, never alike, a ragged strip of it left hanging from the last hoop, a tailboard with snow on it."""
    rg = random.Random(8); C = flapcloth("flapc", "#8f7d5c", "#4c3d2a", through=.44, seams=3, frost=.55); hemp = plain("hemp", "#b0935a", .95, vary=.3, scale=90, bump=.6); lerp = lambda a, b, t: a + (b - a) * t  # noqa: E731
    # each half: where it hangs from the hoop, how its free edge swings to the tie, where it falls from there. u: 0 at the side, 1 at the free edge
    for s, top, ctl, tie, foot, sd in ((-1, (-.10, 2.17), (-.80, 1.98), (-.955, 1.10), (-.70, .50), 3), (1, (.16, 2.16), (.78, 2.08), (1.00, .95), (.60, .60), 7)):
        n, m, vt = 150, 150, .62; U, V = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m)); t0 = math.acos(max(-1, min(1, top[0] / HWD))); a = lerp(math.pi * .985 if s < 0 else math.pi * .015, t0, U); Tx, Tz = HWD * np.cos(a), SIDE + 1.22 * np.maximum(0, np.sin(a)) ** .9
        side = s * (HWD - .02); Kx, Kz = lerp(side, tie[0], U ** .8), tie[1] + .05 * np.sin(U * 3) - .02; mx, mz = (Tx + Kx) / 2, (Tz + Kz) / 2; ex, ez = (top[0] + tie[0]) / 2, (top[1] + tie[1]) / 2; Qx, Qz = mx + U ** 1.6 * (ctl[0] - ex) * 1.0, mz + U ** 1.6 * (ctl[1] - ez)
        t = np.clip(V / vt, 0, 1); X = (1 - t) ** 2 * Tx + 2 * t * (1 - t) * Qx + t * t * Kx; Z = (1 - t) ** 2 * Tz + 2 * t * (1 - t) * Qz + t * t * Kz; w = np.clip((V - vt) / (1 - vt), 0, 1); fz = foot[1] + .07 * fbm(U * 3 + sd, U * 0 + 1, 3, sd) - .10 * (1 - U); X = X + (lerp(side, foot[0], U ** .9) - Kx) * (1 - (1 - w) ** 2.2); Z = Z + (fz - Kz) * w
        near = np.exp(-((V - vt) / .10) ** 2); ph = 2 * math.pi * (8.3 * U + .35 * fbm(U * 2, V * 1.6 + sd, 3, 5)) + sd; amp = (.012 + .046 * smooth(.02, .35, V)) * (1 - .35 * near) * (.75 + .5 * fbm(U * 4, V * 2, 3, sd + 2)); wr = .016 * fbm(U * 5 + V * 3, V * 13 - U * 4, 4, sd) * (1 + near)
        Y = Y1 + .055 + amp * np.cos(ph) + wr + .05 * w * U; X = X + .30 * amp * np.sin(ph) * (1 - U ** 6); fray = smooth(.955, 1, U); X = X - s * fray * (.018 * fbm(V * 26, V * 0 + sd, 4, 2) - .006); Z = Z + smooth(.955, 1, V) * .028 * fbm(U * 24, U * 0 + sd, 4, 4)
        if s > 0: bl = smooth(.25, 1, U) * smooth(vt, 1, V); rise = smooth(.15, 1, U) ** 1.3 * w ** .8; X, Y, Z = X - .06 * bl, Y + .26 * bl, Z + .36 * rise + .035 * bl * np.sin(U * 7 + 1) - .07 * smooth(.75, 1, w) * U ** 3  # its rope has worked loose: the corner stands out in the wind
        k = (smooth(.30, 1, U) * (.30 + .70 * smooth(.10, .5, V)) + .35 * smooth(.45, 1, V) * U) * (1 - .88 * near) * (.60 if s < 0 else .85); flap(np.stack([X, Y, Z], -1), np.where(V > vt, np.maximum(k, smooth(.1, 1, U) * w * (.7 if s < 0 else 1.0)), k), C)
        for i in range(3): q = np.linspace(0, 2 * math.pi, 22); tube([(tie[0] - s * .005 + s * .085 - .115 * math.cos(x), Y1 + .05 + .088 * math.sin(x), tie[1] - .022 + .021 * i + .010 * math.sin(x * 2 + i)) for x in q], .0095, hemp, 7)
        tube([(tie[0] + s * .19, Y1 + .02, tie[1] + .0), (s * (HWD - .03), Y1 - .01, tie[1] + .10)], .009, hemp, 7); x0 = tie[0] - s * .02
        for dx, L in ((.0, .34), (.035, .24)): tube([(x0 - s * dx, Y1 - .045, tie[1]), (x0 - s * (dx + .02), Y1 - .062, tie[1] - L * .5), (x0 - s * (dx + .005), Y1 - .055, tie[1] - L)], .0072, hemp, 7)
        for i in range(18): v = rg.uniform(.12, .97); j = int(v * (m - 1)); p = (X[j, -1], Y[j, -1], Z[j, -1]); L = rg.uniform(.012, .055); tube([p, (p[0] - s * L * .5, p[1], p[2] - L * .5), (p[0] - s * L * .55, p[1] + .004, p[2] - L)], .0011, hemp, 4)
    # what is left of the middle: a strip that was cut away in a hurry
    n, m = 340, 40; A = np.linspace(math.pi * .93, math.pi * .07, n); hx, hz = HWD * np.cos(A), SIDE + 1.22 * np.sin(A) ** .9; drop = .090 + .075 * fbm(hx * 2.3 + 1, hx * 0, 3, 4) + .020 * fbm(hx * 13, hx * 0, 3, 6) + .23 * np.exp(-((hx + .52) / .080) ** 2) ** .7 + .10 * np.exp(-((hx - .44) / .11) ** 2) + .05 * smooth(.6, 1.1, np.abs(hx)); S = np.linspace(0, 1, m)[:, None]
    f = np.cos(hx * 34 + 2 * fbm(hx * 2, hx * 0, 2, 3)) * (.6 + .4 * fbm(hx * 5, hx * 0, 2, 8)); cx, cz = hx / HWD, (hz - SIDE) / 1.22; X, Z = hx - cx * drop * .55 * S, hz + .02 - np.maximum(cz, .45) * drop * S + .010 * fbm(hx * 40, hx * 0, 3, 5) * S ** 6; Y = Y1 - .030 + .030 * f * S ** .7 - .02 * S
    flap(np.stack(np.broadcast_arrays(X, Y, Z), -1), S ** 1.4 * (.34 + .66 * np.exp(-((hx + .52) / .10) ** 2)), C)
    for i in range(26): j = rg.randrange(8, n - 8); L = rg.uniform(.012, .06); p = (float(X[-1, j]), float(Y[-1, j]), float(Z[-1, j])); tube([p, (p[0] + rg.uniform(-.008, .008), p[1], p[2] - L)], .0015, hemp, 4)
    for t in np.linspace(math.pi * .90, math.pi * .10, 21):  # laced to the hoop
        x, z = over(t); c, q = math.cos(t), math.sin(t); tube([(x * .985 + .030 * c * math.cos(b) - .012 * q * b / 3, Y1 - .005 + .036 * math.sin(b), SIDE + (z - SIDE) * .985 + .030 * q * math.cos(b)) for b in np.linspace(0, 2 * math.pi, 14)], .0052, hemp, 6)
    # the tailboard, and what the weather has left on it
    Wx = wood("tail", "#22150c", "#573822", "#8a6440", along=0, rough=.75, wear=.4) if "wear" in wood.__code__.co_varnames else wood("tail", "#22150c", "#573822", "#8a6440", along=0, rough=.75)
    for z, h, dx, lean in ((.445, .125, .0, .004), (.580, .118, .010, -.007), (.700, .108, -.012, .009)): plank((-HWD + .03 + dx, Y1 + .035, z - lean), (HWD - .03 + dx, Y1 + .035, z + lean), h, .036, up=(0, 1, 0), mat=Wx)
    for x in (-.78, .02, .80): plank((x, Y1 + .008, .36), (x + .008, Y1 + .008, .745), .085, .026, up=(0, 1, 0), mat=wood("tailz", "#22150c", "#573822", "#8a6440", along=2, rough=.75)); [K.lump((x + .004, Y1 - .008, z), (.011, .008, .011), K.iron(), .03) for z in (.45, .58, .70)]
    U, V = np.meshgrid(np.linspace(-1, 1, 420), np.linspace(-1, 1, 14)); h = np.clip(.030 + .052 * fbm(U * 4.2 + 2, V * .2, 4, 6) + .02 * smooth(.45, 1, np.abs(U)), 0, .09) * (1 - V ** 2) ** .6; K.mesh("ledge", np.stack([U * (HWD - .06), Y1 + .035 + V * (.030 + .35 * h), .752 + .009 * U + h - .004 * (h < .004)], -1).reshape(-1, 3), K.grid_faces(420, 14), K.snowy("snow"), np.ones((420 * 14, 3)) * K.SNOW)
    # a blanket hung over it to dry, a coil of rope
    n, m = 90, 120; U, S = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m)); L = np.where(S < 0, .23, .40) * np.abs(S); k = smooth(0, .12, np.abs(S)); fold = .013 * np.sin(U * 21 + 1.2 * S) * k + .008 * fbm(U * 4, S * 3, 3, 2)
    K.blanket(np.stack([-.60 + .37 * U + .02 * S * (U - .5), Y1 + .035 + np.sign(S) * (.026 + .010 * k) + fold, .775 + .012 * (1 - k) - L * k + .012 * np.sin(U * 6)], -1), cloth("wool2", "#6a4a3a", "#3a271e", through=0, stripe="#a08a62"), .012)
    for i in range(7): r_ = .082 + .006 * math.sin(i * 2.2); tube([(.47 + r_ * math.cos(b) * .92, Y1 - .020 - .010 * i * .6, .655 + .012 * math.sin(i) + r_ * 1.25 * math.sin(b)) for b in np.linspace(0, 2 * math.pi, 26)], .0085, hemp, 7)
def bookrow(to, u0, u1, z, r, face):
    """Books of every size, gilt bands on the spines, some leaning, some lying."""
    u = u0; gilt = K.plain("gilt", "#c9952f", .28, metal=1.0, vary=.15); page = plain("pagee", "#cdbd94", .95, vary=.2, scale=120)
    lea = [plain("lea%d" % i, c, .50, vary=.35, scale=26, bump=.22, dist=.002) for i, c in enumerate(BOOKS)]
    while u < u1 - .015:
        if r.random() < .05 and u < u1 - .22:  # a small pile
            z_ = z
            for _ in range(r.randint(2, 4)): h = r.uniform(.022, .045); p = to(u + .09, .13, z_); R.book((p[0], p[1], p[2]), h, .14, .19, r.choice(BOOKS), rot=face + r.uniform(-14, 14), flat=True); z_ += h + .001
            u += .20; continue
        w, h, d = r.uniform(.018, .052), r.uniform(.17, .285), r.uniform(.13, .19)
        if u + w > u1: break
        lean = r.uniform(.10, .22) if r.random() < .07 else 0; k = r.randrange(len(lea)); BX(lea[k], to, u + w / 2 + lean * h / 2, d / 2 + .05, z + h / 2, w - .001, d, h, lean); BX(page, to, u + w / 2 + lean * h / 2, d / 2 + .045, z + h / 2 + .0008, w - .008, d - .006, h - .004, lean)
        if r.random() < .75:
            for t in ((.16, .22, .84) if r.random() < .5 else (.12, .88)): BX(gilt, to, u + w / 2 + lean * (h * t), d + .0515, z + h * t, w * .98, .0015, .0035, lean)
            if r.random() < .5: BX(gilt, to, u + w / 2 + lean * h * .62, d + .0512, z + h * .62, w * .55, .0012, h * .09, lean)
        u += w + (.03 if lean else .0015)
B = {}
def BX(m, to, u, o, z, w, d, h, lean=0):
    q = B.setdefault(m.name, (m, [], [])); n = len(q[1])
    for sz in (-1, 1):
        for su, so in ((-1, -1), (1, -1), (1, 1), (-1, 1)): p = to(u + su * w / 2 + lean * sz * h / 2, o + so * d / 2, z + sz * h / 2); q[1].append(tuple(p))
    q[2].extend(tuple(n + i for i in f) for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)))
def inside():
    r = random.Random(4); W = wood("wag", "#2a1a0f", "#6b4526", "#a37746", along=1, rough=.6); Wx = wood("wagx", "#2a1a0f", "#6b4526", "#a37746", along=0, rough=.6); Wz = wood("wagz", "#2a1a0f", "#6b4526", "#a37746", along=2, rough=.6); hemp = plain("hemp", "#b0935a", .95, vary=.3, scale=90, bump=.6)
    plank((0, Y0, FL - .05), (0, Y1, FL - .05), 2 * HWD, .02, mat=plain("under", "#0c0806", 1))  # no light through the floor
    for i in range(13): x = -HWD + .10 + i * (2 * HWD - .1) / 12.4; plank((x, Y0, FL), (x, Y1 + .06, FL), .196, .035, mat=W)
    for s in (-1, 1):
        face = 90 if s < 0 else -90; x0 = s * (HWD - .03); to = lambda u, o, z, s=s, x0=x0: (x0 - s * o, 1.02 + u, FL + z)  # noqa: E731
        L0, L1 = -1.75, 1.90; zs = (.06, .43, .78) if s < 0 else (.43, .78); hi = 1.12
        for z in zs + (hi,): plank(to(L0, .13, z - .012), to(L1, .13, z - .012), .26, .024, mat=W)
        for u in np.linspace(L0, L1, 5): plank(to(u, .13, 0), to(u, .13, hi), .26, .026, up=(0, 1, 0), mat=Wz)
        cut = np.linspace(L0, L1, 5)
        for j, z in enumerate(zs):
            for k in range(4): bookrow(to, cut[k] + .02, cut[k + 1] - (.02 if (j + k + (s > 0)) % 4 else .34), z, r, face)
            tube([to(L0, .272, z + .085), to(L1, .272, z + .085)], .0055, hemp, 6)
        for j, z in enumerate(zs):  # what stands between the books
            for k in range(4):
                if (j + k + (s > 0)) % 4 == 0:
                    for q in range(3): (R.bottle if q % 2 else R.crock)(to(cut[k + 1] - .27 + .10 * q, .15, z), .036, .15 + .02 * q)
        # along the top of the shelf
        for u, k in ((-1.2, 0), (-.55, 1), (.15, 2), (.75, 3), (1.35, 4)):
            p = to(u, .13, hi)
            if (k + (s > 0)) % 5 == 0: R.crock(p, .062, .13, "#7a5a40")
            elif (k + (s > 0)) % 5 == 1: [R.book(to(u + r.uniform(-.02, .02), .13, hi + .036 * i), .034, .15, .21, r.choice(BOOKS), rot=face + r.uniform(-20, 20), flat=True) for i in range(3)]
            elif (k + (s > 0)) % 5 == 2: R.candle(p, .09, .017, "shelf%d" % (s > 0), True, .034)
            elif (k + (s > 0)) % 5 == 3:  # maps rolled up
                for i in range(4): a = to(u - .24, .08 + .055 * (i % 3), hi + .03 + .048 * (i // 3)); K.lathe([(0, 0), (.024, 0), (.024, .50), (0, .50)], plain("maproll", "#c8b484", .95, vary=.25, scale=20), a, n=14, tilt=(-90, 0, 0))
            else: R.bottle(p, .036, .19, "#3a5a3c"); R.bottle(to(u + .1, .15, hi), .030, .15, "#6a3a24")
    # on the right a bench instead of the lowest shelf: cushion, quilt, somebody's book left open
    bx = HWD - .47; plank((bx, -.7, FL + .30), (bx, 3.2, FL + .30), .46, .04, mat=W); [beam((bx - .20, y, FL), (bx - .20, y, FL + .29), .05, .05, Wz) for y in (-.6, .6, 1.8, 3.1)]
    U, V = np.meshgrid(np.linspace(-1, 1, 40), np.linspace(-1, 1, 160)); puff = (1 - np.abs(U) ** 6) * (1 - np.abs(V) ** 26); K.mesh("cushion", np.stack([bx + .225 * U, 1.25 + 1.9 * V, FL + .325 + .075 * puff * (1 + .10 * np.cos(V * 30) * np.cos(U * 5))], -1).reshape(-1, 3), K.grid_faces(40, 160), cloth("cush", "#4e3428", "#2e1f19", through=0, stripe="#8a7450"))
    rug((0, 1.15, FL + .022), 1.02, 3.3)
    n1, n2 = 150, 150; T, S = np.meshgrid(np.linspace(0, .92, n1), np.linspace(0, .74, n2)); e = .455; q = np.clip((S - e + .04) / .08, 0, 1); wav = .012 * np.sin(T * 19 + 1.5 * fbm(T * 3, S * 2, 2, 8)) * smooth(e, .74, S)  # over the bench and down its front
    X = bx + .215 - np.minimum(S, e) - .012 * np.sin(q * math.pi / 2) - wav; Z = FL + .412 + .010 * fbm(T * 5, S * 5, 3, 5) + .006 * np.sin(T * 48) * np.sin(S * 48) - np.clip(S - e, 0, 1) * smooth(0, 1, q); Y = .30 + T + .10 * S * (T - .4) + .02 * np.sin(S * 9)
    K.blanket(np.stack([X, Y, Z], -1), quilt(), .016)
    for y, c, t in ((1.10, "#6e5a3a", 14),): pillow((bx + .10, y, FL + .49), c, t)
    R.tome((bx - .03, .55, FL + .442), -72, .70, True, 4, "#2f4a44")
    # by the left shelf a chest: lamp, cup, spectacles' case, an apple
    K.crate((-.62, 1.42, FL + .02), (.44, .60, .36), 4); z = FL + .385; K.cup((-.55, 1.27, z), .042, .080, rot=2.4); mark("cup", (-.55, 1.27, z + .085)); R.candle((-.66, 1.52, z), .085, .018, "chest", True, .036); K.lump((-.52, 1.44, z + .032), (.034, .034, .031), plain("apple", "#a8281c", .35, vary=.5, scale=30, bump=.05), .03); R.book((-.70, 1.29, z), .03, .13, .18, "#6b1f26", rot=20, flat=True)
    # within reach on the left a board one can fold out: her cup, a candle, a letter, ink
    bz = FL + .655; plank((-.80, .06, bz), (-.80, .66, bz), .40, .024, mat=W); [tube([(-.62, y, bz - .01), (-.98, y, bz - .30)], .009, K.iron(), 6) for y in (.12, .60)]; bz += .013
    K.cup((-.70, .33, bz), .044, .084, rot=2.2); mark("cup2", (-.70, .33, bz + .09)); R.candle((-.86, .52, bz), .075, .018, "board", True, .036); R.paper((-.74, .53, bz + .004), .15, .21, 24, 3, .006, lambda U, V: .55 * (np.sin(V * 38) > .5) * (np.abs(U) < .8) * (np.abs(V) < .85), n=40); R.bottle((-.92, .33, bz), .026, .055, "#1f2a3a"); R.book((-.86, .18, bz), .035, .14, .19, "#6b1f26", rot=80, flat=True); R.book((-.86, .18, bz + .036), .028, .13, .18, "#2f4a44", rot=66, flat=True)
    K.sack((-.66, 2.18, FL + .02), (.22, .19, .26), .4); K.lathe([(0, 0), (.13, 0), (.16, .10), (.165, .26), (.155, .265), (.15, .10), (0, .02)], wood("bask", "#3a2817", "#7a5a36", "#a98658", along=2, scale=3), (-.64, 2.74, FL + .02), n=26, wob=.05); [K.lump((-.64 + .07 * math.cos(i * 2.1), 2.74 + .07 * math.sin(i * 2.1), FL + .27), (.055,) * 3, cloth("yarn%d" % i, ("#8a3a2c", "#3f5a6a", "#b0935a")[i], through=0), .04) for i in range(3)]
    # overhead: the lamp, herbs, a cloak, small things on strings that swing when the road is bad
    K.lantern((.0, 1.52, 1.66), 1.30, "main", hook=.30); [R.herbs((x, y, 2.10 - .10 * abs(x)), 13, .27, 6 + i, c) for i, (x, y, c) in enumerate(((-.52, 1.95, "#7a7a48"), (-.34, 2.02, "#8a6f9a"), (.50, 2.05, "#6b7a4a"), (.33, 1.98, "#a08a4a")))]
    for i, (x, y, l) in enumerate(((-.58, .78, .34), (-.24, 2.72, .26), (.28, 2.78, .30), (.62, 1.72, .22))):
        t = math.acos(max(-1, min(1, x / HWD))); z0 = over(t)[1] - .05; rope((x, y, z0), (x, y, z0 - l), .0035, 0); m = K.plain("brass", "#c08a34", .30, metal=1, vary=.2)
        if i % 3 == 0: K.lathe([(0, 0), (.030, 0), (.026, .02), (.018, .045), (.006, .056), (0, .056)], m, (x, y, z0 - l - .05), n=18); K.lump((x, y, z0 - l - .053), (.007,) * 3, m, .02)
        elif i % 3 == 1: K.lathe([(.036, -.002), (.040, 0), (.036, .002), (.032, 0), (.036, -.002)], m, (x, y, z0 - l - .036), n=26, tilt=(90, 0, 25)); tube([(x - .03, y, z0 - l - .036), (x + .03, y, z0 - l - .036)], .0016, m, 5); tube([(x, y, z0 - l - .07), (x, y, z0 - l)], .0016, m, 5)
        else: [K.lump((x, y, z0 - l + .05 * j), (.011,) * 3, plain("bead%d" % j, ("#a8281c", "#c9a24a", "#39506a")[j % 3], .3), .04) for j in range(3)]
    chart()
    for m, V, F in B.values(): K.mesh("books", V, F, m, soft=False)
MAP = dict(at=(.70, .98, 1.655), w=.52, h=.29)
def road_on_map(t):
    """The way on the map, from 0 (left) to 1: u and v on the sheet, both -1 to 1."""
    t = np.asarray(t, float); return -.80 + 1.60 * t, -.42 + .62 * t + .30 * np.sin(t * 6.6 + .4) * (1 - .35 * t)
def map_point(u, v):
    x, y, z = MAP["at"]; a = .34; w, h = MAP["w"] / 2, MAP["h"] / 2; return (x + u * w * math.cos(a), y - u * w * math.sin(a) - .010, z + v * h)
def chart():
    n, m = 260, 150; U, V_ = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m)); hx = lambda h: np.array(K.hexc(h))  # noqa: E731
    C = hx("#d2ba88") * (.80 + .45 * fbm(U * 3, V_ * 2, 5, 3))[..., None]; edge = np.minimum(1 - np.abs(U), (1 - np.abs(V_)) * .55); C = C * (1 - .55 * np.exp(-edge / .07))[..., None]; ink = np.zeros((m, n)); px = lambda d, w: np.exp(-(d / w) ** 2)  # noqa: E731
    ink += .5 * px(edge - .055, .006)
    for i in range(26):  # mountains along the top, a wood, a river, as somebody draws them who has been there
        cx, cy, s = -.86 + i * .068 + .02 * math.sin(i * 5), .62 + .13 * math.sin(i * 2.3), .055 + .02 * math.sin(i * 3.1); d = np.abs(V_ - (cy + s * 2.4 - np.abs(U - cx) * 2.6)); ink += .75 * px(d, .022) * (np.abs(U - cx) < s) * (V_ > cy - .02)
    rg = random.Random(4)
    for i in range(90): cx, cy = rg.uniform(-.92, .30), rg.uniform(-.85, .30); ink += .55 * px(np.hypot((U - cx) * 1.8, V_ - cy) - .035, .012) * (np.abs(np.interp(cx, road_on_map(np.linspace(0, 1, 50))[0], road_on_map(np.linspace(0, 1, 50))[1]) - cy) > .16)
    ink += .6 * px(V_ - (-.55 + .25 * np.sin(U * 4 + 1) + .5 * (U - .2)), .018) * (U > .05)
    t = np.linspace(0, 1, 300); ru, rv = road_on_map(t); D = np.min(np.hypot((U[..., None] - ru) * 1.85, V_[..., None] - rv), -1); T = t[np.argmin(np.hypot((U[..., None] - ru) * 1.85, V_[..., None] - rv), -1)]; ink += .8 * px(D, .020) * (np.sin(T * 150) > -.1)
    for q in (0, .25, .5, .75, 1.0): a, b = road_on_map(q); ink += 1.0 * px(np.hypot((U - a) * 1.85, V_ - b) - .075, .020)
    C = C * (1 - np.clip(ink, 0, 1) * .80)[..., None] + hx("#2a1a10") * (np.clip(ink, 0, 1) * .5)[..., None]; x, y, z = MAP["at"]; bow = .012 * np.cos(U * 1.5) + .010 * fbm(U * 2, V_ * 2, 3, 8)
    P = np.stack(np.broadcast_arrays(*[np.asarray(q) for q in map_point(U, V_)]), -1).copy(); P[..., 1] -= bow; K.mesh("map", P.reshape(-1, 3), K.grid_faces(n, m), K.painted("mapp", .95, 200, .25), np.clip(C, .004, 1).reshape(-1, 3))
    rod = wood("rodm", "#2a1a0f", "#6b4526", "#a37746", along=0, rough=.5)
    for v in (-1.02, 1.02): tube([map_point(-1.10, v), map_point(1.10, v)], .011, rod, 8)
    for u in (-.9, .9): p = map_point(u, 1.04); rope(p, (p[0], p[1], p[2] + .22), .004, 0)
    for i, q in enumerate(np.linspace(0, 1, 41)): mark("way%02d" % i, map_point(*[float(c) for c in road_on_map(q)]))
def quilt():
    """Patches, each from another worn-out coat."""
    if "quilt" in K.MATS: return K.MATS["quilt"]
    q = K.Nodes("quilt"); v = q.coords((1, 1, 1), "Object"); vo = q.n("TexVoronoi", _Scale=8.5, _Randomness=.0); mv = q.n("VectorMath", operation="ADD"); mv.inputs[1].default_value = (.01, .02, .055); q.link(v, mv.inputs[0]); q.link(mv.outputs[0], vo.inputs["Vector"]); s = q.n("SeparateColor"); q.link(vo.outputs["Color"], s.inputs[0]); x = q.n("ValToRGB"); x.color_ramp.interpolation = "CONSTANT"; e = x.color_ramp.elements
    cols = ("#5e3a2c", "#8f8262", "#39424c", "#6f5638", "#454c3a", "#4c3234", "#9a8d6e"); [e.new(.5) for _ in range(len(cols) - 2)]
    for i, c in enumerate(cols): e[i].position = i / len(cols); e[i].color = (*K.hexc(c), 1)
    q.link(s.outputs[0], x.inputs[0]); w = q.noise(v, 90, 3); q.link(q.mix(x.outputs[0], (.02, .015, .01), q.math("MULTIPLY", w, .35)), q.b.inputs["Base Color"]); q.b.inputs["Roughness"].default_value = .95; q.bump(vo.outputs["Distance"], -.6, .02); K.MATS["quilt"] = q.m; return q.m
def pillow(at, col, tilt):
    U, V = np.meshgrid(np.linspace(-1, 1, 36), np.linspace(-1, 1, 36)); k = (1 - U ** 4) * (1 - V ** 4); a = math.radians(68); m = cloth("pil" + col[1:], col, "#1d1712", through=0)
    for s in (-1, 1):
        x, y, z = .16 * U * (1 - .08 * V ** 2), .16 * V * (1 - .08 * U ** 2), s * .055 * k ** .6; c, n = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); X, Z = x * math.cos(a) + z * math.sin(a), x * math.sin(a) - z * math.cos(a); K.mesh("pillow", np.stack([at[0] + X, at[1] + y * c + Z * n * .3, at[2] + Z + .07], -1).reshape(-1, 3), K.grid_faces(36, 36), m)
def rug(at, w, l):
    n, k = 120, 380; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, k)); hx = lambda h: np.array(K.hexc(h))  # noqa: E731
    d = np.maximum(np.abs(U) * w / 2 - w / 2, np.abs(V) * l / 2 - l / 2) * -1; C = np.ones((k, n, 3)) * hx("#3d2a20"); C[d < .13] = hx("#25211e"); C[(d < .145) & (d > .125)] = hx("#76643f"); C[d < .035] = hx("#76643f")
    a = np.abs(((V * l / 2) / .36 + .5) % 1 - .5) + np.abs(U) * w / 2 / .42; C[(a < .40) & (d > .15)] = hx("#76643f"); C[(a < .33) & (d > .15)] = hx("#25211e"); C[(a < .16) & (d > .15)] = hx("#553020"); z = ((U * w / 2 / .05) % 1 < .5) & (d < .11) & (d > .06) & (((V * l / 2) / .08) % 1 < .6); C[z] = hx("#553020")
    C = C * (.62 + .55 * fbm(U * 5, V * 14, 4, 3))[..., None]; K.mesh("rug", np.stack([at[0] + U * w / 2, at[1] + V * l / 2, at[2] + .006 + .006 * fbm(U * 3, V * 8, 3, 5)], -1).reshape(-1, 3), K.grid_faces(n, k), K.painted("rug", .97, 240, .7), np.clip(C, .003, 1).reshape(-1, 3))
def outside():
    r = random.Random(4); from houses import mountain
    way = lambda y: 2.4 * np.sin(np.clip(y - 6, 0, None) / 15.0) * smooth(6, 24, y) + (6 * smooth(26, 70, y) if ST > 1 else 0)  # noqa: E731
    drop = {1: 0, 2: 7, 3: 15}[ST]; T, Y = np.meshgrid(np.linspace(-1, 1, 560), 3.7 + (240 if ST < 3 else 900) * np.linspace(0, 1, 760) ** 2.3); X = T * (3.2 + Y * 1.0); d = X - way(Y)
    base = lambda x, y: -.95 + (.012 * y if ST == 1 else -drop * smooth(10, 70 if ST == 2 else 150, y) + (1.5 if ST == 2 else 3) * fbm(x * .016, y * .013, 4, 5) * smooth(14, 60, y) + (.022 * np.clip(y - 230, 0, 900) if ST == 3 else .012 * np.clip(y - 90, 0, 900) if ST == 2 else 0))  # noqa: E731
    Z = base(X, Y) + .10 * fbm(X * .5, Y * .35, 4, 8) + (1.1 if ST == 1 else .45) * smooth(2.4, 11, np.abs(d)) * (1 + .4 * fbm(X * .1, Y * .06, 3, 5)); near = smooth(120, 40, Y)
    rut = np.exp(-((np.abs(d) - .72) / (.11 + .0016 * Y)) ** 2) * near; mid = np.exp(-(d / .34) ** 2) * (fbm(X * 3.2, Y * 2.2, 3, 6) > .05) * near; Z = Z - .13 * rut - .05 * mid; dirt = np.clip(.62 * rut + .34 * mid, 0, 1)[..., None]
    K.mesh("road", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(560, 760), K.snowy("snow"), (K.SNOW * (1 - dirt) + np.array(K.hexc("#4a4034")) * dirt).reshape(-1, 3)); kinds = ((3, 9.0, .45), (4, 12.0, .45), (5, 14.0, .45), (6, 10.0, .45), (7, 15.0, .45)); c = 0; want = (260, 150, 420)[ST - 1]
    while c < want:
        y = (8 + 150 * r.random() ** 1.6) if ST < 3 else (30 + 420 * r.random()); x = r.uniform(-1, 1) * (y * .85 + 6); dd = abs(x - float(way(np.array(y))))
        if dd < 3.0 + .03 * y: continue
        if ST == 2 and (y < 26 or fbm(np.array([x * .03]), np.array([y * .03]), 3, 21)[0] < .06): continue
        if ST == 3 and ((y < 260 and abs(x) < .17 * y + 4) or math.hypot(x - 10, (y - 190) * .8) < 34): continue
        if ST == 3 and fbm(np.array([x * .012]), np.array([y * .012]), 3, 22)[0] < .03: continue
        K.plant(kinds[c % 5], (x, y, float(base(np.array(x), np.array(y))) + (1.0 if dd > 8 and ST == 1 else .3) - .3), r.uniform(0, 6.28), r.uniform(.7, 1.1)); c += 1
    if ST == 2:  # posts along the road, one with a lantern somebody left burning
        for i in range(9): y = 8 + i * 6.5; x = float(way(np.array(y))) + 2.0; K.log((x, y, float(base(np.array(x), np.array(y))) - .3), (x + .05, y, float(base(np.array(x), np.array(y))) + 1.45), .06, cut=False)
    if ST == 3: town(base)
    ridge()
def town(base):
    """Where one slept last night: steep roofs under snow, a lamp behind some of the panes, a church, a palisade."""
    r = random.Random(11); g = glow("win", (1, .50, .17), 5.5); wall_ = [plain("tw%d" % i, c, .95, vary=.35, scale=1.5, bump=.3) for i, c in enumerate(("#4b3a2b", "#5c4a38", "#3a3029", "#6a5a48"))]; stone = plain("farstone", "#565049", .95, vary=.4, scale=.8, bump=.3); sn = K.snowy("snow"); done = []; c = 0
    while len(done) < 44 and c < 2000:
        c += 1; x, y = r.gauss(6, 15), r.uniform(158, 232); big = r.random() < .2
        if abs(x - 1.5 - .10 * (y - 160)) < 3.2 or any(math.hypot(x - a_, (y - b_) * .8) < 6.0 for a_, b_ in done): continue
        done.append((x, y)); z = float(base(np.array(x), np.array(y))) - .1; w, d, h, rise = r.uniform(4.4, 6.4) * (1.25 if big else 1), r.uniform(4.6, 6.4), r.uniform(2.0, 3.0) * (1.4 if big else 1), r.uniform(3.0, 4.6); an = r.choice((0, 1.57)) + r.uniform(-.35, .35); m = r.choice(wall_)
        q = lambda u, v, zz: (x + math.cos(an) * u - math.sin(an) * v, y + math.sin(an) * u + math.cos(an) * v, z + zz)  # noqa: E731,B023
        K.mesh("house", [q(-w / 2, -d / 2, -2), q(w / 2, -d / 2, -2), q(w / 2, d / 2, -2), q(-w / 2, d / 2, -2), q(-w / 2, -d / 2, h), q(w / 2, -d / 2, h), q(w / 2, d / 2, h), q(-w / 2, d / 2, h)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, soft=False)
        K.mesh("gable", [q(-w / 2, -d / 2, h), q(-w / 2, d / 2, h), q(-w / 2, 0, h + rise), q(w / 2, -d / 2, h), q(w / 2, d / 2, h), q(w / 2, 0, h + rise)], [(0, 1, 2), (3, 5, 4)], m, soft=False)
        U, T = np.meshgrid(np.linspace(-1, 1, 14), np.linspace(-1, 1, 15)); uu, vv = U * (w / 2 + .5), T * (d / 2 + .7); zz = h + rise * (1 - np.abs(T) * (1 + 1.4 / d)) + .34 * (1 - np.abs(T) ** 6) + .10 * fbm(uu + x, vv + y, 3, 4); X_, Y_ = x + math.cos(an) * uu - math.sin(an) * vv, y + math.sin(an) * uu + math.cos(an) * vv  # snow, thick and a little uneven
        K.mesh("roof", np.stack([X_, Y_, z + zz], -1).reshape(-1, 3), K.grid_faces(14, 15), sn, np.ones((210, 3)) * K.SNOW)
        cx = r.uniform(-.3, .3) * w; K.beam(q(cx, .4, h + rise * .5), q(cx, .4, h + rise + 1.3), .9, .8, stone); K.beam(q(cx, .4, h + rise + 1.3), q(cx, .4, h + rise + 1.55), 1.05, .95, sn)
        side = [(u, -d / 2 - .03, 0) for u in np.linspace(-w / 2 + 1.0, w / 2 - 1.0, 3 if big else 2)] if abs(math.sin(an)) < .7 else [(-w / 2 - .03, v, 1) for v in np.linspace(-d / 2 + 1.1, d / 2 - 1.1, 2)]
        for u, v, e in side + ([(-w / 2 - .03, 0, 2)] if abs(math.sin(an)) > .7 else []):
            lit, z0 = r.random() < .62, h + .5 if e == 2 else h * .38; hw, hh = .34, .50
            P = [(u - hw, v, z0 - hh), (u + hw, v, z0 - hh), (u + hw, v, z0 + hh), (u - hw, v, z0 + hh)] if e == 0 else [(u, v + hw, z0 - hh), (u, v - hw, z0 - hh), (u, v - hw, z0 + hh), (u, v + hw, z0 + hh)]
            o = K.mesh("win", [q(*p) for p in P], [(0, 1, 2, 3)], g if lit else plain("darkpane", "#141a22", .3), soft=False); o.lightgroup = "town" if lit else ""
    x, y = 13.5, 205; z = float(base(np.array(float(x)), np.array(float(y)))); K.beam((x, y, z - 2), (x, y, z + 11), 4.2, 4.2, stone); K.lathe([(0, 13), (.25, 11), (.9, 6), (2.0, 2.2), (3.5, 0), (3.2, -.3)], plain("spire", "#39404a", .8, vary=.4, scale=1.2), (x, y, z + 11), n=8); K.mesh("bell", [(x - .7, y - 2.14, z + 7.6), (x + .7, y - 2.14, z + 7.6), (x + .7, y - 2.14, z + 9.6), (x - .7, y - 2.14, z + 9.6)], [(0, 1, 2, 3)], plain("dark", "#0c0a09"), soft=False)
    for i in range(150):  # a palisade in front, open where the road comes out
        x = -24 + i * .36; y = 150 + 2.5 * math.sin(x * .12)
        if -1.5 < x < 3.5: continue
        z = float(base(np.array(x), np.array(y))); K.beam((x, y, z - 1), (x, y, z + r.uniform(1.9, 2.5)), .26, .26, wall_[2])
def ridge():
    """Mountains with rock in them and woods at their feet."""
    if ST == 1: from houses import mountain; mountain(9, -900, 900, 260, 1500, 300, group="far"); return
    n, m = 700, 300; X, Y = np.meshgrid(np.linspace(-520, 520, n), np.linspace(230, 1100, m)); hi, low = ((88, 14), (74, 24))[ST - 2]; k = smooth(230, 900, Y); rid = 1 - np.abs(fbm(X * .0062 + 3, Y * .0050, 5, 31 + ST)) * 2.1; rid2 = 1 - np.abs(fbm(X * .021, Y * .016, 5, 37 + ST)) * 2.0
    Z = -low + hi * k * (.45 + .55 * rid) + 15 * k * rid2 + 5 * fbm(X * .05, Y * .05, 4, 9) * k; gx = np.gradient(Z, axis=1) / (1040 / n); gy = np.gradient(Z, axis=0) / (870 / m); st = np.hypot(gx, gy)
    rock = np.clip(smooth(.34, .75, st + .26 * fbm(X * .045, Y * .045, 5, 12)), 0, 1) * (.8 if ST == 2 else .55); tr = np.clip(smooth(-.06, .16, fbm(X * .022, Y * .022, 5, 14)) * smooth(34, 8, Z + low - .25 * hi * k), 0, 1) * .8; q = np.maximum(rock, tr)[..., None]
    K.mesh("ridge", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(n, m), K.painted("far", grain=.05, bump=0), (K.SNOW * .92 * (1 - q) + np.array(K.hexc("#2a2e33" if ST == 2 else "#575866")) * q).reshape(-1, 3), group="far")
def main():
    start(); K.seed(17); cover(); inside()
    P = {"main": (30, WARM), "board": (5.5, (1, .54, .22)), "shelf0": (4.2, (1, .50, .19)), "shelf1": (3.4, (1, .50, .19)), "chest": (2.4, (1, .50, .19))}
    for f in K.FLAMES: w, c = P[f["group"]]; flame(f["at"], f["size"], 14, w, c, f["group"]); mark(f["group"], f["at"])
    hide(area((0, Y1 + .35, 1.45), (0, .6, .9), 70, (1, 1, 1), 2.0, 1.4, "day")); hide(area((-.5, Y1 + 1.2, 2.6), (.2, 1.0, .5), 26, (1, 1, 1), .8, .6, "day", 40))
    shoot("inside", (.0, -1.05, 1.42), (0, 3.4, .88), 74, ["day", "main", "board", "shelf0", "shelf1", "chest", "flap"], samples=56, world=(0, 0, 0), world_group="day", clear=True)
main()
