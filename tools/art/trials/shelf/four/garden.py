"""The winter garden: old windows leant against the infirmary wall, a path through the middle, green on every side of it."""
import sys
from theme import *; from plants import *
from kit import fbm, smooth, beam, plank, tube, rope, plain, wood
NOW = int(sys.argv[1]) if len(sys.argv) > 1 else 5  # 1: dead of winter. 2: cleared, first shoots. 3: green, little in flower. 4: buds, longer vines. 5: everything at once
ST = max(1, NOW - 2)
XW, XG, YE, HW, HG = -1.85, 2.0, 7.4, 3.25, 2.12  # the wall, the glass, the far end; how high the slope begins and ends
def roof(x): return HW + (HG - HW) * (x - XW) / (XG - XW)
def shell():
    sash = wood("sash", "#33291f", "#6b5a45", "#9c8b71", along=1, rough=.8); sx = wood("sashx", "#33291f", "#6b5a45", "#9c8b71", along=0, rough=.8); sz = wood("sashz", "#33291f", "#6b5a45", "#9c8b71", along=2, rough=.8)
    q = K.Nodes("pane"); b = q.b; b.inputs["Base Color"].default_value = (.86, .94, .97, 1); b.inputs["Transmission Weight"].default_value = 1; b.inputs["IOR"].default_value = 1.02; fr = q.noise(q.coords((1, 1, 1), "Object"), 3.0, 9, .72)
    q.link(q.ramp(fr, [(.26, (.16,) * 3), (.50, (.95,) * 3)] if NOW == 1 else [(.40, (.02,) * 3), (.60, (.75,) * 3)] if NOW == 2 else [(.48, (.02,) * 3), (.66, (.55,) * 3)]), b.inputs["Roughness"]); q.bump(q.noise(q.coords(), 9, 4, .7), .06, .01); K.MATS["pane"] = q.m
    lp, tr, mx = q.n("LightPath"), q.n("BsdfTransparent"), q.n("MixShader"); out = next(x for x in q.t.nodes if x.type == "OUTPUT_MATERIAL"); tr.inputs[0].default_value = (.80, .88, .92, 1); q.link(lp.outputs["Is Shadow Ray"], mx.inputs[0]); q.link(b.outputs[0], mx.inputs[1]); q.link(tr.outputs[0], mx.inputs[2]); q.link(mx.outputs[0], out.inputs[0])  # moon and lamp shine through
    K.wall((XW, YE + .3), (XW, -1.6), 3.5, step=.016, sd=61, dust=.12, damp=.7, rough=.008, wide=(.22, .50), tones=("#4b463b", "#6d6757", "#8a8371"))
    K.wall((XG + .02, -1.6), (XG + .02, YE), .72, step=.024, sd=62, dust=0, tones=("#4b463b", "#6d6757", "#8a8371")); K.wall((XW, YE + .02), (-.62, YE + .02), .72, step=.024, sd=63, dust=0); K.wall((.72, YE + .02), (XG, YE + .02), .72, step=.024, sd=64, dust=0)
    ys = np.arange(-1.3, YE + .1, 1.09)
    for y in ys: beam((XW, y, HW), (XG, y, HG), .05, .09, sx); beam((XG, y, .72), (XG, y, HG + .02), .06, .06, sz)
    for k in range(1, 6): x = XW + (XG - XW) * k / 6; beam((x, -1.6, roof(x) + .01), (x, YE, roof(x) + .01), .028, .03, sash)
    beam((XG, -1.6, HG), (XG, YE, HG), .09, .08, sash); beam((XG, -1.6, .75), (XG, YE, .75), .14, .05, sash); beam((XG, -1.6, 1.42), (XG, YE, 1.42), .03, .03, sash); beam((XW + .05, -1.6, HW), (XW + .05, YE, HW), .10, .12, sash)
    for x in (-1.24, -.62, .72, 1.36): beam((x, YE, .72 if abs(x) > .75 else 0), (x, YE, roof(x)), .06, .06, sz)
    for z in (.74, 1.45, 2.14): beam((XW, YE, z), (-.62, YE, z), .035, .04, sx); beam((.72, YE, z), (XG, YE, z), .035, .04, sx)
    beam((-.62, YE, 2.14), (.72, YE, 2.14), .08, .07, sx)  # the door at the end, glazed too
    for x in (-.55, .05, .65): beam((x, YE - .02, .03), (x, YE - .02, 2.08), .07 if x != .05 else .035, .045, sz)
    for z in (.10, .74, 1.42, 2.06): beam((-.55, YE - .02, z), (.65, YE - .02, z), .10 if z < .2 else .05, .04, sx)
    K.lump((.55, YE - .07, 1.02), (.03,) * 3, K.iron())
    pane = lambda P: K.mesh("glass", P, [(0, 1, 2, 3)], q.m, uv=[(0, 0), (1, 0), (1, 1), (0, 1)], soft=False)  # noqa: E731
    pane([(XW, -1.6, HW + .03), (XG, -1.6, HG + .03), (XG, YE, HG + .03), (XW, YE, HW + .03)]); pane([(XG + .015, -1.6, .75), (XG + .015, YE, .75), (XG + .015, YE, HG), (XG + .015, -1.6, HG)]); pane([(XW, YE + .012, .1), (XG, YE + .012, .1), (XG, YE + .012, HG), (XW, YE + .012, HG)]); pane([(XW, YE + .012, HG), (XG, YE + .012, HG), (XG, YE + .012, HG + .01), (XW, YE + .012, HW)])
    # snow in the lower corners of the panes, and a little at the foot of the slope
    sn = K.snowy("snow")
    for y0, y1 in zip(ys[:-1], ys[1:]):
        for z0 in (.775,):
            U = np.linspace(0, 1, 40); h = .018 + .055 * np.abs(2 * U - 1) ** 7 * (1 + .5 * np.sin(y0 * 7 + z0)) + .012 * fbm(U * 7 + y0, U * 0 + z0, 3, 5); T = np.linspace(0, 1, 7)[:, None]; Y = np.repeat((y0 + .03 + (y1 - y0 - .06) * U)[None], 7, 0)
            K.mesh("snow", np.stack([XG + .035 + .05 * np.sin(T * math.pi) * np.ones_like(Y), Y, z0 + h * T], -1).reshape(-1, 3), K.grid_faces(40, 7), sn, np.ones((280, 3)) * K.SNOW)
    # the path: flags with moss between them
    K.slab(-.86, 1.98, -1.5, YE, .0, sd=8, step=.02, tones=("#4a463d", "#6b6557", "#857e6c"), damp=.5)
def outside():
    r = random.Random(7); U, T = np.meshgrid(np.linspace(-40, 60, 420), np.linspace(-6, 90, 360)); d = np.maximum(np.clip(U - XG, 0, None), np.clip(T - YE, 0, None)); Z = np.where(d <= 0, -.25, .30 + (.20 * fbm(U * .4, T * .4, 4, 14) + .16 * np.exp(-d / .8)) * smooth(0, 1.5, d) + .05 * d)
    K.mesh("field", np.stack([U, T, Z], -1).reshape(-1, 3), K.grid_faces(420, 360), K.snowy("snow"), np.ones((420 * 360, 3)) * K.SNOW); c = 0
    while c < 70:
        x, y = (r.uniform(6, 40), r.uniform(-4, 60)) if c % 2 else (r.uniform(-22, 30), r.uniform(15, 70))
        d = max(x - XG, y - YE)
        if d < 9 or (x > XG and d < 13): continue
        K.plant(((3, 9.0, .5), (4, 12.0, .45), (5, 14.0, .5), (6, 10.0, .55))[c % 4], (x, y, .05 + .05 * d), r.uniform(0, 6), r.uniform(.6, 1.0)); c += 1
def pot(at, s=1.0, k=0, sq=1.0):
    c = plain("clay%d" % (k % 4), ("#a05a36", "#8a4a2c", "#b0683f", "#7d6a58")[k % 4], .85, vary=.35, scale=16, bump=.25)
    K.lathe([(0, 0), (.058 * s, 0), (.080 * s, .115 * s), (.089 * s, .115 * s), (.091 * s, .142 * s), (.079 * s, .142 * s), (.074 * s, .12 * s), (0, .118 * s)], c, at, n=30); return (at[0], at[1], at[2] + .115 * s)
def basket(at, r_, P, s=1.0, hook=None):
    x, y, z = at; w = wood("wicker", "#3a2817", "#7a5a36", "#a98658", along=0, scale=3); K.lathe([(0, -.13), (.08, -.125), (.14, -.07), (.165, .0), (.155, .01), (.13, -.05), (0, -.06)], w, at, n=26, wob=.05)
    top = hook or (x, y, roof(x) - .03)
    for a in range(3): rope((x + .15 * math.cos(a * 2.1), y + .15 * math.sin(a * 2.1), z), top, .005, 0)
    P.put((x, y, z - .01), r_.uniform(0, 6), s)
def grow():
    r = random.Random(5); full, mid = ST == 3, ST >= 2; Plant.young = .46 if NOW == 2 else 0; b = {1: 0, 2: .5, 3: 1}[ST]; soil = plain("soil", "#2a1d13", .98, vary=.6, scale=50, bump=.9, dist=.012); bw = wood("bedw", "#241910", "#5a4129", "#86643f", along=1, rough=.8)
    # models: two of each, so that no two neighbours are the same
    two = lambda f: [f(random.Random(i * 7 + 1)) for i in range(2)]  # noqa: E731
    FE, FES = two(lambda q: fern(q, 13, .62)), two(lambda q: fern(q, 11, .40)); FG = two(lambda q: foxglove(q, .98, b, "fox")); FW = two(lambda q: foxglove(q, .82, b, "cream")); MI, SA = two(lambda q: bush(q, G_("mint"), .30, 13, .075, .52)), two(lambda q: bush(q, G_("sage"), .30, 12, .095, .36)); LA = two(lambda q: lavender(q, b))
    CH = two(lambda q: bush(q, G_("fern"), .34, 24, .050, .10, 9, .75, "lance", daisy_(), b * .9 + .06)); MA = two(lambda q: bush(q, G_("mint"), .27, 11, .105, .30, 7, .75, "lance", marigold, b * .9 + .08)); BL = two(lambda q: bush(q, G_("lime"), .24, 16, .045, .38, 7, .8, "oval", clover, b)); HO, BI = two(lambda q: rosette(q, G_("lime"), 13, .24, .42, .9, "oval", .75, .06)), two(lambda q: rosette(q, G_("big"), 10, .46, .40, 1.05, "oval", .75, .07))
    NA = two(lambda q: nasturtium(q, 12, (.38, .60, .85)[ST - 1], .08 + .5 * b)); IV = two(lambda q: nasturtium(q, 10, (.35, .6, .9)[ST - 1], 0)); MO, MD = moss(r, .55, 520, "lime"), moss(r, .55, 480, "fern"); DA = two(lambda q: bush(q, G_("mint"), .20, 12, .05, .42, 5, .8, "oval", daisy_(.018, "cream", 11), b))
    pick = lambda L: L[r.randrange(2)]  # noqa: E731
    # left: a raised bed along the wall, tall things at the back
    X0, X1, zb = XW + .10, -.80, .46
    for z in (.10, .30): plank((X1, -1.5, z + .06), (X1, YE - .1, z + .06), .215, .035, up=(1, 0, 0), mat=bw)
    for y in np.arange(-1.2, YE, 1.4): beam((X1 + .03, y, 0), (X1 + .03, y, .50), .06, .06, bw)
    U, T = np.meshgrid(np.linspace(X0, X1, 50), np.linspace(-1.5, YE - .1, 420)); K.mesh("soil", np.stack([U, T, zb + .03 * fbm(U * 7, T * 7, 4, 5) + .03 * np.sin((U - X0) / (X1 - X0) * math.pi)], -1).reshape(-1, 3), K.grid_faces(50, 420), soil)
    for i in range(26):  # three rows
        y = .95 + i * .255 + r.uniform(-.05, .05); k = i % 6; q = (FG, FE, FW, FG, FE, FG)[k]; s = r.uniform(.85, 1.1) * (.80 + .2 * b if q in (FG, FW) else 1); pick(q).put((X0 + .20 + r.uniform(-.05, .07), y, zb), r.uniform(0, 6), s, (r.uniform(-.06, .06), r.uniform(0, .12)))
        q = (LA, MA, CH, SA, MI, CH, LA, HO)[i % 8]; pick(q).put((X0 + .52 + r.uniform(-.05, .05), y + .12, zb), r.uniform(0, 6), r.uniform(.95, 1.2))
        q = (BL, MI, DA, HO, MA, BL, SA)[i % 7]; pick(q).put((X1 - .17 + r.uniform(-.03, .03), y + .04, zb), r.uniform(0, 6), r.uniform(.8, 1.0))
    for i in range(16): (MO if i % 2 else MD).put((X1 - .035, .75 + i * .43, zb + .01), 1.57 + r.uniform(-.06, .06), 1.0)
    for i in range(7 if ST > 1 else 4): pick(IV if i % 2 else NA).put((X1 - .02, 1.35 + i * (.86 if ST > 1 else 1.5), zb + .02), r.uniform(0, 6), .62)
    # right: a bench under the glass with pots, shade under it for ferns
    for x in (1.18, 1.40, 1.62, 1.84): plank((x, -1.5, .80), (x, YE - .1, .80), .205, .032, mat=bw)
    for y in np.arange(-.9, YE, 1.55): beam((1.14, y, 0), (1.14, y, .78), .06, .06, wood("bz", "#241910", "#5a4129", "#86643f", along=2)); beam((1.10, y, .74), (1.95, y, .74), .05, .07, bw)
    for i in range(24):
        y = .85 + i * .275 + r.uniform(-.04, .04); s = r.uniform(1.15, 1.6); p = pot((1.24 + r.uniform(-.03, .04), y, .818), s, i); q = (MA, HO, LA, DA, SA, CH, MI, BL)[i % 8]; pick(q).put((p[0], p[1], p[2] - .01), r.uniform(0, 6), s * .72)
        s = r.uniform(1.5, 2.1); p = pot((1.64 + r.uniform(-.04, .05), y + .13, .818), s, i + 1); q = (FE, CH, FG, FE, LA, FES, FW, MA)[i % 8]; pick(q).put((p[0], p[1], p[2] - .01), r.uniform(0, 6), s * (.36 if q is FE else .40 if q in (FG, FW) else .56))
    for i in range(9 if ST > 1 else 5): pick(NA if i % 2 else IV).put((1.13, 1.2 + i * (.72 if ST > 1 else 1.3), .84), r.uniform(0, 6), .72)
    for i in range(13): pick((FE, BI, FES)[i % 3]).put((1.10 + r.uniform(-.08, .22), 1.1 + i * .50, .0), r.uniform(0, 6), r.uniform(.72, .95))
    # close by: the lemon tree in its tub, big leaves, an open crate of seedlings
    K.barrel((-1.02, 1.55, 0), .62, .29, lid=False); K.lathe([(0, .55), (.26, .55), (.26, .56), (0, .60)], soil, (-1.02, 1.55, 0), n=30); lemon_tree(random.Random(3), 1.55, .46, (0, 5, 13)[ST - 1], .24 if NOW == 2 else 1).put((-1.06, 1.58, .55), .6, (.86, .95, 1.02)[ST - 1], keep=True); MO.put((-1.02, 1.4, .60), 0, .7); MD.put((-1.0, 1.6, .60), 1, .7)
    BI[0].put((-.98, .62, .30), 1.1, 1.25); BI[1].put((1.20, .55, .80), 2.4, 1.12); FE[1].put((1.48, .82, .92), .4, .85); FE[0].put((-1.42, .78, .50), 2.0, 1.1)
    # over one's head: baskets and vines along rafters, thicker every week
    for i, (x, y, z, L) in enumerate(((1.02, 2.0, 2.02, NA), (-.55, 3.0, 2.34, IV), (1.05, 3.9, 1.98, FES), (-.60, 4.9, 2.30, NA), (1.0, 5.7, 1.95, IV), (.18, 2.35, 2.30, NA) if ST > 1 else (.9, 6.6, 1.9, IV))): basket((x, y, z), r, L[i % 2], 1.0 if L is not FES else 1.05)
    hang = .07 if NOW == 2 else (.22, .45, .72)[ST - 1]; bl = (.02, .10, .20)[ST - 1]
    for j, (y, x0, x1, lf, fl) in enumerate(((1.42, XW + .1, (.1, 1.3, XG)[ST - 1], "vine", "white"), (2.52, (.6, -.4, XW + .1)[ST - 1], XG, "ivy", None), (3.62, XW + .1, (.4, 1.6, XG)[ST - 1], "vine", "white"), (4.72, XW + .1, (.0, 1.4, XG)[ST - 1], "lime", "white"), (5.82, XW + .1, XG, "vine", None))):
        if x0 > x1: x0, x1 = x1, x0
        n = 14; vine(random.Random(20 + j), [(x0 + (x1 - x0) * i / n, y - .03, roof(x0 + (x1 - x0) * i / n) - .07 - .03 * math.sin(i)) for i in range(n + 1)], lf, .075 if NOW == 2 else (.036, .028, .021)[ST - 1], .044 if NOW == 2 else .060, fl, bl if NOW > 2 else 0, hang).put((0, 0, 0))
    for j, y in enumerate((1.0, 1.45, 1.9, 2.4, 2.95, 3.55, 4.2, 4.9, 5.7, 6.5)):  # up the wall
        H = (.75 if NOW == 2 else 2.05, 2.5, 2.8)[ST - 1] * r.uniform(.85, 1.05); n = 12; q = random.Random(40 + j); vine(q, [(XW + .07, y + .30 * math.sin(i * .5 + j) * i / n, zb + H * i / n) for i in range(n + 1)], ("ivy", "vine", "lime")[j % 3], (.026, .022, .018)[ST - 1], (.080, .076, .074)[ST - 1], "red" if j % 3 == 1 else "white" if j % 3 == 2 else None, (.03, .10, .20)[ST - 1], 0, spread=.13).put((0, 0, 0))
    for j, y in enumerate((-.25, 3.05, 6.3)): n = 9; vine(random.Random(60 + j), [(XG - .06, y + .05 * math.sin(i), .8 + 1.3 * i / n) for i in range(n + 1)], "vine", (.04, .03, .022)[ST - 1], .055, "white", bl, 0, spread=.08).put((0, 0, 0))
    for i in range(5 if ST > 1 else 2): R.herbs((-1.45 + .13 * i, 2.52, 2.86 - .04 * i), 13, .26, 50 + i, ("#7a7a48", "#8a6f9a", "#6b7a4a")[i % 3])
    # moss and small things between the flags
    for i in range(34): (MO if i % 3 else MD).put(((-.66 if i % 2 else .82) + r.uniform(-.03, .03), .9 + i * .19, .004), 1.57 + r.uniform(-.2, .2), r.uniform(.6, .9))
    can = K.iron("can", "#5e6a5c", "#4a3a26", .5); K.lathe([(0, 0), (.10, 0), (.10, .20), (.085, .22), (0, .22)], can, (.60, 1.95, 0), n=26); tube([(.69, 1.95, .05), (.80, 1.95, .15), (.86, 1.95, .27)], .014, can, 8); tube([(.52, 1.95, .19), (.44, 1.95, .26), (.50, 1.95, .34), (.60, 1.95, .32), (.63, 1.95, .23)], .008, can, 6)
    lab, rd = plain("labl", "#d5c8a4", .9, vary=.1), plain("labr", "#c42a18", .7)
    for i in range(16):
        for x, z, o in ((X1 - .06, zb + .06, .1),): y = 1.0 + i * .41 + o; K.mesh("peg", R._box(x, y, z + .06, .004, .032, .17), R.BOXF, lab, soft=False); (i % 3 == 0) and K.mesh("peg", R._box(x, y, z + .125, .006, .033, .04), R.BOXF, rd, soft=False)
def dead(name, col):
    return leafmat(name, col, 0, .15, .9, light=1.0)
def barren():
    """How one finds it: nobody has been here since autumn. A pane is gone and the snow came in."""
    r = random.Random(8); bw = wood("bedw", "#1d1712", "#463829", "#6f5d45", along=1, rough=.85); soil = plain("soil", "#2b2622", .98, vary=.5, scale=40, bump=.9, dist=.012); br, gy, bk = dead("dry", "#6b5030"), dead("dry2", "#7d6a48"), G_("bark"); sn = K.snowy("snow")
    X0, X1, zb = XW + .10, -.80, .46
    for z in (.10, .30): plank((X1, -1.5, z + .06), (X1, YE - .1, z + .06), .215, .035, up=(1, 0, 0), mat=bw)
    for y in np.arange(-1.2, YE, 1.4): beam((X1 + .03, y, 0), (X1 + .03, y, .50), .06, .06, bw)
    U, T = np.meshgrid(np.linspace(X0, X1, 90), np.linspace(-1.5, YE - .1, 640)); n = fbm(U * 1.6, T * .9, 5, 21); Zb = zb - .02 + .05 * fbm(U * 7, T * 7, 4, 5) + .03 * np.sin((U - X0) / (X1 - X0) * math.pi); K.mesh("soil", np.stack([U, T, Zb], -1).reshape(-1, 3), K.grid_faces(90, 640), soil)
    hs = Zb + .09 * smooth(-.04, .30, n) - .012; K.mesh("snow", np.stack([U, T, hs], -1).reshape(-1, 3), K.grid_faces(90, 640, (hs - Zb)[:-1, :-1] > .001), sn, np.ones((90 * 640, 3)) * K.SNOW)
    def stick(P, a, H, lean, leaves, m):  # a dry stem, some withered leaves still on it
        X = bend(a, lean, H, 7); snap = r.random() < .35
        if snap: k = r.randint(3, 5); d = np.array((math.cos(a + 1), math.sin(a + 1), -.7)); X = X[:k] + [X[k - 1] + d * (H * (1 - k / 8)) * t for t in (.3, .7, 1.0)]
        P.stalk(X, .0036, m, .4, 5)
        for j in range(leaves): p = X[min(len(X) - 1, 1 + j * (len(X) - 1) // max(1, leaves))]; b = r.uniform(0, 6.28); P.leaf(p, (math.cos(b), math.sin(b), -.9), r.uniform(.05, .11), .012, br if j % 2 else gy, .5, .7, n=5, shape="lance")
    K1 = []
    for q in range(5):
        P = Plant()
        for i in range(r.randint(4, 9)): stick(P, i * 2.4 + r.random(), r.uniform(.25, .75), r.uniform(.2, .9), r.randint(0, 4), br if i % 3 else gy)
        K1.append(P)
    for i in range(24): K1[i % 5].put((X0 + r.uniform(.15, .8), .9 + i * .27, zb), r.uniform(0, 6), r.uniform(.6, 1.05), (r.uniform(-.2, .2), r.uniform(-.2, .2)))
    # the bench: empty pots, some fallen, some stacked, snow on it under the hole
    for x in (1.18, 1.40, 1.62, 1.84): plank((x, -1.5, .80), (x, YE - .1, .80), .205, .032, mat=bw)
    for y in np.arange(-.9, YE, 1.55): beam((1.14, y, 0), (1.14, y, .78), .06, .06, wood("bz", "#1d1712", "#463829", "#6f5d45", along=2)); beam((1.10, y, .74), (1.95, y, .74), .05, .07, bw)
    for i in range(15):
        y = .72 + i * .44 + r.uniform(-.1, .1); s = r.uniform(1.1, 1.9); k = r.random()
        if k < .28:
            with K.made() as it: pot((0, 0, 0), s, i)
            K.turn(it, (1.42 + r.uniform(-.1, .2), y, .82 + .088 * s), (r.uniform(80, 95), 0, r.uniform(0, 360)))
        elif k < .5: [pot((1.40, y, .818 + .05 * q * s), s * (1 - .04 * q), i) for q in range(3)]
        else: p = pot((1.32 + r.uniform(-.06, .3), y, .818), s, i); (r.random() < .55) and K1[i % 5].put((p[0], p[1], p[2] - .01), r.uniform(0, 6), .42)
    def drift(cx, cy, rx, ry, h, z0, sd):
        U, T = np.meshgrid(np.linspace(-1, 1, 180), np.linspace(-1, 1, 180)); q = np.hypot(U, T) + .22 * fbm(U * 2, T * 2, 4, sd); Z = h * smooth(1.0, .0, q) ** 1.3 + .02 * fbm(U * 9, T * 9, 4, sd + 1) * smooth(1, .5, q) - .012; K.mesh("snow", np.stack([cx + U * rx, cy + T * ry, z0 + Z], -1).reshape(-1, 3), K.grid_faces(180, 180, Z[:-1, :-1] > .0012), sn, np.ones((180 * 180, 3)) * K.SNOW)
    drift(1.50, 2.75, .52, 1.05, .24, .815, 31); drift(.42, 2.75, .95, 1.25, .30, .0, 32); drift(-.1, 5.2, .6, 1.0, .08, .0, 33); drift(-1.35, 3.4, .5, .9, .16, zb, 34)
    gl = K.MATS["pane"]  # what is left of the pane: teeth round the frame, more of it on the floor
    for i in range(26):
        a = r.uniform(0, 6.28); cx, cy = 1.36 + .50 * math.cos(a) * r.uniform(.9, 1.05), 2.76 + .50 * math.sin(a) * r.uniform(.9, 1.05); z = roof(cx) + .03; d = np.array((1.36 - cx, 2.76 - cy)); d /= np.linalg.norm(d); L, w = r.uniform(.07, .26), r.uniform(.05, .13); s_ = (HG - HW) / (XG - XW)
        P = [(cx - d[1] * w, cy + d[0] * w), (cx + d[1] * w, cy - d[0] * w), (cx + d[0] * L, cy + d[1] * L)]; K.mesh("shard", [(x, y, roof(x) + .032) for x, y in P], [(0, 1, 2)], plain("ice", "#a9c4d6", .12, vary=.2), soft=False)
    for i in range(16): x, y, a, s_ = r.uniform(-.2, 1.0), r.uniform(2.0, 3.6), r.uniform(0, 6), r.uniform(.04, .12); K.mesh("shard", [(x + s_ * math.cos(a + k * 2.1 + r.random() * .5), y + s_ * math.sin(a + k * 2.1), .012 + .05 * r.random() + (.18 if math.hypot(x - .42, y - 2.75) < .6 else 0)) for k in range(3)], [(0, 1, 2)], plain("ice", "#a9c4d6", .12, vary=.2), soft=False)
    # the lemon tree without a leaf, what is left of the vines, baskets with nothing in them
    K.barrel((-1.02, 1.55, 0), .62, .29, lid=False); K.lathe([(0, .55), (.26, .55), (.26, .56), (0, .60)], sn, (-1.02, 1.55, 0), n=30); lemon_tree(random.Random(3), 1.55, .46, 0, 0.0).put((-1.06, 1.58, .55), .6, .86)
    for i, (x, y, z) in enumerate(((1.02, 2.0, 2.02), (-.55, 3.0, 2.34), (1.05, 3.9, 1.98), (-.60, 4.9, 2.30), (1.0, 5.7, 1.95))): basket((x, y, z), r, K1[i], .34)
    def bare(P, path, q):
        X = np.asarray(path, float); X = X + np.array([(.02 * math.sin(i * 1.7), .02 * math.cos(i * 1.3), .02 * math.sin(i * 2.3)) for i in range(len(X))]); P.stalk(X, .0060, bk, .4, 5)
        for i in range(1, len(X)):
            for _ in range(2):
                d = np.array((q.uniform(-1, 1), q.uniform(-1, 1), q.uniform(-1.6, .3))); L = q.uniform(.06, .26); P.stalk([X[i], X[i] + d * L * .5, X[i] + d * L + np.array((0, 0, -.05))], .0026, bk, .3, 4)
                if q.random() < .20: P.leaf(X[i] + d * L * .8, (q.uniform(-1, 1), q.uniform(-1, 1), -1), .045, .016, br, .4, .6, n=5, shape="heart")
    P = Plant(); q = random.Random(20)
    for y, x0, x1 in ((1.42, XW + .1, 1.0), (2.52, -.4, XG), (3.62, XW + .1, 1.6), (4.72, XW + .1, 1.4), (5.82, XW + .1, XG)): bare(P, [(x0 + (x1 - x0) * i / 16, y - .03, roof(x0 + (x1 - x0) * i / 16) - .07 - .03 * math.sin(i)) for i in range(17)], q)
    for j, y in enumerate((1.0, 1.45, 1.9, 2.4, 2.95, 3.55, 4.2, 4.9, 5.7, 6.5)): H = q.uniform(1.2, 2.6); bare(P, [(XW + .06, y + .30 * math.sin(i * .5 + j) * i / 14, zb + H * i / 14) for i in range(15)], q)
    P.put((0, 0, 0))
    for y in np.arange(-1.3, YE + .1, 1.09): K.icicles((XW + .3, y, roof(XW + .3) - .05), (XG - .1, y, roof(XG - .1) - .05), 16, (.03, .17), int(y * 10) + 20)
    for i in range(60):  # dead leaves on the flags
        x, y, a = r.gauss(.1, .4), r.uniform(.5, 7), r.uniform(0, 6.28); P = Plant() if i == 0 else P
        P.leaf((x, y, .012), (math.cos(a), math.sin(a), .12), r.uniform(.04, .08), .02, br if i % 2 else gy, .1, .5, n=5)
    P.put((0, 0, 0)); can = K.iron("can", "#5e6a5c", "#4a3a26", .5)
    with K.made() as it: K.lathe([(0, 0), (.10, 0), (.10, .20), (.085, .22), (0, .22)], can, (0, 0, 0), n=26); tube([(.09, 0, .05), (.20, 0, .15), (.26, 0, .27)], .014, can, 8)
    K.turn(it, (.66, 1.95, .10), (92, 0, 35))
def main():
    start(); K.seed(33); shell(); outside(); barren() if NOW == 1 else grow()
    for g, at, s in (("lamp1", (-.30, 1.92, 2.02), 1.25), ("lamp2", (.52, 3.55, 1.98), 1.2), ("lamp3", (-.16, 5.45, 2.00), 1.2)):
        K.FLAMES.clear(); K.lantern(at, s, g, hook=roof(at[0]) - at[2] - .30); f = K.FLAMES[0]; flame(f["at"], f["size"], 14, None, WARM, g); lamp(f["at"], 46, (1, .60, .28), .035, g); mark(g, f["at"])
        hide(lamp((at[0], at[1] - .1, at[2] - .25), 16, (1, .62, .32), .28, g))
    hide(area((.1, -.4, 2.3), (0, 2.2, .8), 9, (1, .68, .42), 1.6, .5, "lamp1"))
    sun((.72, .30, .62), 1.5, MOON, 2, "cold"); sun((.66, .34, .74), 5.0, (1, .74, .48), 1.6, "dawn"); hide(area((1.3, 3, 4.6), (0, 3, .6), 70, (.75, .85, 1), 3, 6, "dawn"))
    shoot("garden%d" % NOW, (.06, -.62, 1.62), (.02, 4, 1.30), 76, ["cold", "lamp1", "lamp2", "lamp3", "dawn"], samples=52, world=(.045, .08, .17))
main()
