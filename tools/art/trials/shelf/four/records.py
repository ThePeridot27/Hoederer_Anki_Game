"""The records room: a house for sick minds, left long ago. Files to the ceiling, snow through the roof. Lamps are lit one by one down the aisle."""
import random, sys
from theme import *
VAR = sys.argv[1] if len(sys.argv) > 1 else "A"  # A: as one finds it. B, C: what has moved when one looks again. E: at the end, warm and swept; from plants import bend, Plant
from plants import bend, Plant
from kit import fbm, smooth, beam, plank, tube, rope, plain, wood, cloth, lump
HX, HY, H, YE = .12, 5.6, 3.35, 12.0
B = {}
def BX(m, to, u, o, z, w, d, h, lean=0.0):
    q = B.setdefault(m.name, (m, [], [])); n = len(q[1])
    for sz in (-1, 1):
        for su, so in ((-1, -1), (1, -1), (1, 1), (-1, 1)): q[1].append(tuple(to(u + su * w / 2 + lean * sz * h / 2, o + so * d / 2, z + sz * h / 2)))
    q[2].extend(tuple(n + i for i in f) for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)))
MAN = ("#b39a68", "#9c7f50", "#c4ad7e", "#8a6f46", "#a98f62"); COL = ("#66785c", "#8a3a2a", "#46607a", "#93713f", "#54402f", "#6b2a2e", "#2f4a44")
SCROLLS = []
def files(to, u0, u1, z, r, hmax=.33):
    man = [plain("man%d" % i, c, .92, vary=.28, scale=14, bump=.18) for i, c in enumerate(MAN)]; col = [plain("fcol%d" % i, c, .85, vary=.3, scale=16, bump=.2) for i, c in enumerate(COL)]; pg = plain("page", "#ded2b2", .95, vary=.18, scale=160); red = plain("tabr", "#b0281a", .6); lab = plain("lab", "#d9cba6", .9, vary=.2); string = plain("twine", "#8a7448", .95)
    lea = [plain("led%d" % i, c, .50, vary=.40, scale=24, bump=.25, dist=.002) for i, c in enumerate(("#4a2a1a", "#5e2420", "#2e3a2c", "#3a3328", "#6b4526", "#2c3442"))]; gilt = plain("gilt", "#b08632", .32, metal=1, vary=.25); wood_ = plain("bxw", "#5a4028", .8, vary=.4, scale=9, bump=.3)
    u = u0
    while u < u1 - .03:
        k = r.random()
        if k < .20 and u < u1 - .20:  # ledgers bound in leather, ribbed at the back
            for _ in range(r.randint(2, 4)):
                w, h, d = r.uniform(.034, .062), r.uniform(.25, .315), .30
                if u + w > u1: break
                m = r.choice(lea); BX(m, to, u + w / 2, d / 2 + .05, z + h / 2, w - .002, d, h); BX(pg, to, u + w / 2, d / 2 + .044, z + h / 2 + .001, w - .012, d - .006, h - .006)
                for t in (.14, .34, .62, .84): BX(m, to, u + w / 2, d + .053, z + h * t, w - .001, .006, .010); BX(gilt, to, u + w / 2, d + .0515, z + h * t - .009, w * .9, .002, .0025)
                if r.random() < .30: BX(red, to, u + w / 2, d + .056, z + h * .48, .010, .004, h * .5)  # a ribbon hangs out
                u += w + .001
        elif k < .37 and u < u1 - .34:  # bundles lying flat, tied up
            w = r.uniform(.24, .31); z_ = z
            for _ in range(r.randint(2, 4)):
                h = r.uniform(.035, .075)
                if z_ + h > z + hmax: break
                o, du = r.uniform(.17, .20), r.uniform(-.012, .012); BX(pg, to, u + w / 2 + du, o, z_ + h / 2, w - .012, .33, h - .006); BX(r.choice(man + col), to, u + w / 2 + du, o, z_ + .002, w, .345, .004); BX(r.choice(man + col), to, u + w / 2 + du, o, z_ + h - .002, w, .345, .004); BX(string, to, u + w * r.uniform(.35, .65), o, z_ + h / 2, .005, .349, h + .002)
                if r.random() < .25: BX(red, to, u + w * .22, o + .174, z_ + h / 2, .030, .004, h * .5)
                z_ += h + .001
            u += w + .01
        elif k < .46 and u < u1 - .30: SCROLLS.append((to, u, z, r.randint(3, 4), r.random())); u += .27  # scrolls, end on
        elif k < .56 and u < u1 - .24:  # a box of boards with a cord round it
            w, h = r.uniform(.16, .22), r.uniform(.15, .24); BX(wood_, to, u + w / 2, .19, z + h / 2, w, .32, h); BX(wood_, to, u + w / 2, .19, z + h, w + .012, .335, .018); BX(string, to, u + w * .5, .19, z + h / 2 + .004, .008, .342, h + .02); BX(lab, to, u + w * .5, .354, z + h * .52, .055, .002, .035); u += w + .02
        elif k < .66: u += r.uniform(.08, .30)
        else:  # folders standing, as thick as somebody's years
            lean = r.uniform(-.02, .09) if r.random() < .8 else r.uniform(.12, .24)
            for _ in range(r.randint(3, 8)):
                w, h, d = r.uniform(.008, .034), r.uniform(.22, .315), r.uniform(.30, .35)
                if u + w + .02 > u1: break
                x = u + w / 2 + lean * h / 2; m = r.choice(man) if r.random() < .68 else r.choice(col); BX(m, to, x, d / 2 + .02, z + h / 2, w - .0016, d, h, lean); BX(pg, to, x, d / 2 + .026, z + h / 2 - .005, max(.002, w - .006), d, h - .018, lean)
                if r.random() < .34: BX(red if r.random() < .30 else lab, to, x + lean * h * .28, d + .026, z + h * r.uniform(.62, .86), max(.010, w * .9), .014, .034, lean)
                u += w
            u += .012
def scrolls():
    """Maps and long lists, rolled on rods, tied with cord; no two the same."""
    P = [plain("roll%d" % i, c, .95, vary=.4, scale=20, bump=.35) for i, c in enumerate(("#c4ae7c", "#b09662", "#d0bd90"))]; rod = plain("rod", "#4a2f1a", .5, vary=.3); knob = plain("knob", "#7a4a24", .4, vary=.3); r = random.Random(77); cord = (plain("tabr", "#a02a1c"), plain("twine", "#8a7448", .95), plain("cordb", "#3a4a5a", .9))
    for to, u, z, n, t in SCROLLS:
        for row in range(n):
            for i in range(n - row):
                rr = r.uniform(.026, .031); x, h = u + .035 + (i + row / 2) * .062 + r.uniform(-.004, .004), z + rr + row * .050; o = r.uniform(.24, .36); p, q = to(x, .02, h), to(x, o, h); L = o - .02; sg = 90 if q[0] > p[0] else -90; tl = (r.uniform(-4, 4), sg, r.uniform(-5, 5)); m = r.choice(P)
                K.lathe([(0, 0), (rr, 0), (rr * 1.03, L * .5), (rr * .98, L), (rr * .86, L + .001), (rr * .82, L - .006), (rr * .70, L - .001), (rr * .66, L - .007), (rr * .54, L - .002), (rr * .50, L - .008), (rr * .38, L - .003), (rr * .34, L - .012), (0, L - .016)], m, p, n=18, tilt=tl, wob=.05)
                if r.random() < .30: K.lathe([(0, L - .02), (.0040, L - .02), (.0040, L + .010), (.0062, L + .012), (.0066, L + .017), (.0040, L + .022), (0, L + .0225)], rod if r.random() < .5 else knob, p, n=12, tilt=tl)
                for f in ((.86,) if r.random() < .6 else (.70, .88)): K.lathe([(rr * 1.0, L * f), (rr * 1.10, L * f + .002), (rr * 1.10, L * f + .007), (rr * 1.0, L * f + .009)], r.choice(cord), p, n=16, tilt=tl)
def rack(s, r):
    ok, okx = wood("oakv", "#1d140d", "#4d3722", "#80613f", along=2, rough=.65), wood("oakh", "#1d140d", "#4d3722", "#80613f", along=1, rough=.65); x0 = s * 1.42; to = lambda u, o, z: (x0 - s * o, u, z)  # noqa: E731
    for k in range(9):
        y = -1.1 + k * 1.42
        plank(to(y, .20, 0), to(y, .20, 2.94), .42, .035, up=(0, 1, 0), mat=ok); plank(to(y + .02, .41, 2.86), to(y + 1.40, .41, 2.86), .12, .03, up=(1, 0, 0), mat=okx)
        BX(plain("lab", "#e6dbbd"), to, y + .71, .428, 2.86, .26, .004, .07); plank(to(y, .02, 1.45), to(y + 1.42, .02, 1.45), 2.8, .015, up=(1, 0, 0), mat=okx)
        for j, z in enumerate((.10, .50, .90, 1.30, 1.70, 2.10, 2.50)):
            plank(to(y, .205, z - .013), to(y + 1.42, .205, z - .013), .40, .026, mat=okx)
            files(to, y + .03, y + 1.39, z, r)
        if r.random() < .6: u = y + r.uniform(.2, .9); [BX(plain("man%d" % (i % 5), MAN[i % 5]), to, u + .02 * i, .2, 2.96 + .05 * i, .34, .3, .045) for i in range(r.randint(1, 4))]
def main():
    start(); K.seed(29); r = random.Random(6); PL = ("#59604f", "#79806c", "#969a86")
    K.slab(-1.9, 1.9, -1.6, YE, .0, sd=9, step=.022, course=(.40, .52), wide=(.40, .55), joint=.010, rough=.006, tones=("#33342f", "#4c4d45", "#63635a"), damp=.8)
    for s in (-1, 1): K.wall((s * 1.62, -1.6 if s > 0 else YE), (s * 1.62, YE if s > 0 else -1.6), H, step=.04, sd=70 + s, dust=0, tones=PL)
    # the far end: an arched door, ajar; a round window over it
    K.wall((-1.7, YE), (-.56, YE), H, step=.026, sd=73, dust=0, tones=PL); K.wall((.60, YE), (1.7, YE), H, step=.026, sd=74, dust=0, tones=PL); K.wall((-.56, YE + .02), (.60, YE + .02), .50, 2.22, step=.026, sd=75, dust=0, tones=PL); K.wall((-.56, YE + .02), (-.24, YE + .02), .45, 2.71, step=.026, sd=78, dust=0, tones=PL); K.wall((.28, YE + .02), (.60, YE + .02), .45, 2.71, step=.026, sd=79, dust=0, tones=PL); K.wall((-.56, YE + .02), (.60, YE + .02), .20, 3.15, step=.026, sd=76, dust=0, tones=PL)
    dk = wood("doorw", "#1a120b", "#46301c", "#74552f", along=2, rough=.6); fr = wood("fram", "#1a120b", "#3a2818", "#5f4529", along=2)
    for x in (-.56, .60): beam((x, YE - .03, 0), (x, YE - .03, 2.24), .11, .14, fr)
    beam((-.62, YE - .03, 2.24), (.66, YE - .03, 2.24), .13, .14, fr); a = math.radians(62 if VAR != "E" else 84)
    for i in range(5): u = .10 + i * .205; plank((-.51 + u * math.cos(a), YE + .02 + u * math.sin(a), .03), (-.51 + u * math.cos(a), YE + .02 + u * math.sin(a), 2.18), .20, .04, up=(math.sin(a), -math.cos(a), 0), mat=dk)
    K.wall((-3, YE + 3.2), (3, YE + 3.2), 3.2, step=.05, sd=77, dust=0, tones=("#6a5a42", "#8c7a5a", "#a89470")); K.mesh("floor2", [(-3, YE, -.005), (3, YE, -.005), (3, YE + 3.2, -.005), (-3, YE + 3.2, -.005)], [(0, 1, 2, 3)], plain("fl2", "#5a4530", .7), soft=False)
    lamp((.55, YE + 1.6, 1.7), 200, (1, .60, .28), .22, "door"); area((.1, YE + 2.4, 1.5), (0, 6, .8), 70, (1, .62, .30), 1.0, 1.8, "door", 60); mark("door", (.05, YE, 1.1)); cat((.20, YE + .02, 0) if VAR != "E" else (.02, 9.6, -3), 1.35)
    K.lathe([(.225, -.05), (.27, -.05), (.27, .05), (.225, .05), (.225, -.05)], fr, (.02, YE - .03, 2.93), n=36, tilt=(90, 0, 0)); K.mesh("moonpane", [(.02 + .225 * math.cos(t), YE + .01, 2.93 + .225 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 32, endpoint=False)] + [(.02, YE + .01, 2.93)], [(i, (i + 1) % 32, 32) for i in range(32)], glow("moonp", (.42, .58, 1), .16)); K.SCENE.objects[-1].lightgroup = "cold"; [beam((.02 + .24 * math.cos(q), YE - .02, 2.93 + .24 * math.sin(q)), (.02 - .24 * math.cos(q), YE - .02, 2.93 - .24 * math.sin(q)), .022, .02, K.iron()) for q in (.785, 2.356, 0, 1.571)]
    # ceiling, and the hole in it
    cl = wood("ceil", "#2a2820", "#5e5b4c", "#8a8570", along=1); x = -1.7; i = 0
    while x < 1.75:
        near = abs(x - HX) < .82 + .16 * math.sin(i * 1.7); y0, y1 = HY - .95 + .45 * math.sin(i * 2.1) + .5 * abs(x - HX), HY + 1.05 + .4 * math.sin(i * 1.3 + 1) - .4 * abs(x - HX)
        for a_, b_ in (((-1.6, y0), (y1, YE)) if near else ((-1.6, YE),)): plank((x, a_, H), (x, b_, H), .150, .022, mat=cl)
        x += .153; i += 1
    bw = wood("cb", "#191410", "#40331f", "#6b563a", along=0)
    for y in (-.6, 1.3, 3.2, 8.0, 9.9, 11.6): beam((-1.7, y, H - .10), (1.7, y, H - .10), .15, .19, bw)
    beam((-1.7, 5.0, H - .12), (-.55, 5.1, H - .10), .15, .18, bw); beam((1.7, 5.95, H - .10), (.85, 5.9, H - .13), .15, .18, bw)
    if VAR == "E":  # somebody has seen to the roof: boards from below, sailcloth over them, a pipe through it
        for q in range(9): x = HX - .86 + q * .215; plank((x, HY - 1.35, H - .035), (x + .02, HY + 1.45, H - .035), .20, .024, mat=wood("newb", "#3a2817", "#8a6a42", "#c09a66", along=1))
        for y in (HY - .8, HY + .75): plank((HX - 1.0, y, H - .062), (HX + 1.0, y, H - .062), .11, .03, mat=wood("newx", "#3a2817", "#8a6a42", "#c09a66", along=0))
    else:
        sp = random.Random(9); wd = wood("splint", "#2a2820", "#7a684a", "#b09a70", along=1)
        for q in range(120):  # torn ends all round, long and short
            a = q / 120 * 2 * math.pi; ex, ey = HX + .86 * math.cos(a) * sp.uniform(.94, 1.1), HY + 1.06 * math.sin(a) * sp.uniform(.92, 1.08)
            if abs(ex - HX) > .98: continue
            L = sp.uniform(.10, .42); s_ = -1 if ey > HY else 1; plank((ex, ey - s_ * .30, H + sp.uniform(-.004, .012)), (ex + sp.uniform(-.03, .03), ey + s_ * L * .6, H - sp.uniform(.0, .16) * L * 2), sp.uniform(.014, .05), sp.uniform(.008, .018), mat=wd)
        for x_, y_, l in ((-.55, 4.52, .9), (.75, 6.72, .8)): beam((x_, y_, H - .05), (x_ + .12, y_ + (.5 if y_ < HY else -.5), H - l), .10, .035, wd)  # two boards that hang by a nail
        for i in range(5): plank((-.55 + .23 * i, 4.9 + .22 * i, .06 + .03 * i), (-.2 + .30 * i, 6.1 - .15 * i, .10 + .05 * i), .15, .022, mat=cl)
        K.icicles((-.6, HY - .82, H - .02), (.8, HY - .75, H - .02), 26, (.05, .34), 5); K.icicles((-.6, HY + 1.0, H - .02), (.8, HY + .9, H - .02), 22, (.05, .30), 6)
    V_ = Plant(); vm = wood("root", "#17110c", "#3a2d1f", "#5a4a35", along=2)
    for i in range(9): x = HX + r.uniform(-.7, .7); y = HY + r.choice((-.85, .95)) + r.uniform(-.1, .1); L = r.uniform(.4, 1.25) * {"A": 1, "B": 1.45, "C": 2.1, "E": .0001}[VAR]; V_.stalk([(x + .05 * math.sin(j * .8 + i), y + .04 * math.cos(j * .7 + i), H - L * j / 9) for j in range(10)], .0055, vm, .25)
    V_.put((0, 0, 0)); rack(-1, r); rack(1, r); scrolls()
    for m, V, F in B.values(): K.mesh("files", V, F, m, soft=False)
    # snow: a heap under the hole that thins out over the flags, and lies on whatever stands near it
    U, T = np.meshgrid(np.linspace(-.98, .98, 420), np.linspace(-2.6, 2.6, 900)); q = np.hypot((U + .02) / 1.02, T / 2.0) + .20 * fbm(U * 2.1, T * 1.6, 4, 13)
    Z = .30 * smooth(.85, .0, q) ** 1.5 + .055 * smooth(1.12, .55, q) * (.75 + .5 * fbm(U * 5, T * 5, 4, 3)) - .022 - .045 * smooth(.62, 1.15, q) * (1 + 1.4 * fbm(U * 9, T * 9, 5, 4)) + .006 * fbm(U * 26, T * 26, 3, 6)
    if VAR != "A":
        for k in range(9):  # someone went through it
            fx, fy = -.52 + (.10 if k % 2 else -.10) + .02 * math.sin(k), -1.9 + k * .42; Z -= .06 * np.exp(-(((U - fx) / .055) ** 2 + ((T - fy) / .13) ** 2) ** 2) * smooth(0, .05, Z)
    if VAR != "E": K.mesh("drift", np.stack([U, HY + T, Z], -1).reshape(-1, 3), K.grid_faces(420, 900, Z[:-1, :-1] > .0015), K.snowy("snow"), (lambda k: (K.SNOW * .80 * k + np.array(K.hexc("#4c4d45")) * (1 - k)).reshape(-1, 3))((smooth(-.004, .05, Z + .02 * fbm(U * 17, T * 17, 4, 8)) * .92 + .08)[..., None]))
    # leaves of paper that came down with it
    ink = lambda U, V: .55 * (np.sin(V * 38) > .5) * (np.abs(U) < .8) * (np.abs(V) < .85)  # noqa: E731
    for i in range(46 if VAR != "E" else 0):
        x, y = r.uniform(-.92, .92), r.uniform(.2, 11.5)
        if abs(y - HY) < 1.2 or (abs(x) < .30 and r.random() < .7): continue
        R.paper((x, y, .006 + .001 * (i % 5)), .21, .29, r.uniform(0, 360), i % 6, .012, ink, ("#c9bd98", "#b5a985", "#d5caa8")[i % 3], n=26)
    # a ladder on its rail; a trolley somebody loaded; a chair with a blanket
    lw = wood("lad", "#2a1a0f", "#6b4526", "#a37746", along=2)
    ly = {"A": 4.05, "B": 5.9, "C": 3.05, "E": 6.6}[VAR]
    for y in (ly, ly + .40): beam((-.62, y, .02), (-.98, y, 2.82), .045, .035, lw)
    for k in range(9): t = .08 + k * .105; beam((-.62 - .36 * t, ly, .02 + 2.8 * t), (-.62 - .36 * t, ly + .40, .02 + 2.8 * t), .035, .025, lw)
    tube([(-1.0, -1.1, 2.76), (-1.0, 11.6, 2.76)], .012, K.iron("rail", "#6a5a3a", "#4a3426", .4), 8)
    tx, ty = -.52, 2.05; st = K.iron("rack", "#45483f", "#5a4030", .5); tw = wood("trol", "#2a1a0f", "#6b4526", "#a37746", along=1)
    for z in (.36, .80): plank((tx, ty - .42, z), (tx, ty + .42, z), .46, .025, mat=tw)
    for x in (tx - .22, tx + .22):
        for y in (ty - .40, ty + .40): tube([(x, y, .07), (x, y, .93)], .011, st, 8); K.lathe([(0, -.012), (.045, -.012), (.05, 0), (.045, .012), (0, .012)], st, (x, y, .05), n=18, tilt=(0, 90, 0))
        tube([(x, ty - .40, .92), (x, ty + .40, .92)], .009, st, 8)
    K.lantern((tx + .04, ty - .15, .813), 1.15, "l1"); mark("l1", (tx + .04, ty - .15, 1.0)); K.cup((tx + .12, ty - .34, .813), .042, .080, rot=.6); mark("cup", (tx + .12, ty - .34, .90))
    global_to = lambda u, o, z: (tx - .20 + o, u, z)  # noqa: E731
    B.clear(); SCROLLS.clear(); files(global_to, ty - .40, ty + .40, .373, r)
    for i in range(6): BX(plain("man%d" % (i % 5), MAN[i % 5]), lambda u, o, z: (tx - .08 + o + .02 * math.sin(i * 2), ty - .33 + u, z), 0, 0, .825 + .022 * i, .24, .31, .018)  # noqa: B023
    for m, V, F in B.values(): K.mesh("files", V, F, m, soft=False)
    for i in range(4): K.lathe([(0, 0), (.021, 0), (.021, .36), (0, .36)], plain("roll", "#cdb98a", .95, vary=.25, scale=20), (tx - .16 + .05 * i, ty + .16, .835 + (.036 if i == 3 else 0)), n=14, tilt=(-90, 0, 4 * i - 6))
    for i in range(3): R.book((tx + .13, ty + .26, .813 + .040 * i), .038, .16, .22, ("#2f4a44", "#7a2a20", "#8a5a24")[i], rot=86 + 9 * i, flat=True)
    if VAR in "AB":
        R.stool((.46, 3.55, 0), .46); U, V = np.meshgrid(np.linspace(-.42, .42, 60), np.linspace(-.40, .40, 60)); P = np.stack([.46 + U, 3.55 + V, .50 + 0 * U], -1)
        def push(P): X = P[..., :2] - (.46, 3.55); t = (np.hypot(X[..., 0], X[..., 1]) < .17) & (P[..., 2] < .478); P = P.copy(); P[..., 2] = np.where(t, .478, P[..., 2]); return P
        P = K.hang(P, np.zeros((60, 60), bool), 300, 1.0, floor=.02, push=push, stiff=.05); K.blanket(P, cloth("wool", "#7a3a2e", "#46231d", through=0, stripe="#c0a980"), .014)
        for i in range(4 if VAR == "A" else 1): R.book((.46, 3.55, .50 + .036 * i), .034, .17, .23, ("#7a2a20", "#2f4a44", "#8a5a24", "#3a4a6a")[i], rot=12 * i - 20, flat=True)
        if VAR == "B": [R.book((x, y, .012), .034, .17, .23, c, rot=a, flat=True) for x, y, c, a in ((.18, 3.25, "#2f4a44", 40), (.05, 3.62, "#8a5a24", 115), (.62, 3.10, "#3a4a6a", 170))]
    elif VAR == "C":
        with K.made() as it: R.stool((0, 0, 0), .46)
        K.turn(it, (.52, 3.35, .17), (96, 0, 35)); [R.book((x, y, .012), .034, .17, .23, c, rot=a, flat=True) for x, y, c, a in ((.18, 3.05, "#2f4a44", 60), (.30, 2.72, "#8a5a24", 95), (.62, 2.85, "#3a4a6a", 190), (.02, 3.35, "#7a2a20", 10))]
    if VAR in "BC":  # files that somebody has pushed out from behind
        B.clear(); rq = random.Random(5); to = lambda u, o, z: (1.42 - o, u, z)  # noqa: E731
        rows = [(1.62, 1.70, .17), (1.68, 1.70, .12), (2.62, 1.30, .20), (2.95, 2.10, .16), (3.65, 1.70, .19), (1.20, 2.10, .15), (4.4, 1.30, .18)] if VAR == "B" else [(1.0 + i * .062, z, .04 + .20 * (.5 + .5 * math.sin(i * .16 + z * 2.1))) for z in (1.30, 1.70, 2.10) for i in range(66)]
        for u, z, out in rows:
            w, h = rq.uniform(.020, .034), rq.uniform(.25, .315); m = plain("man%d" % rq.randrange(5), MAN[rq.randrange(5)]); BX(m, to, u, .36 / 2 + .06 + out, z + h / 2, w, .34, h); BX(plain("page", "#ded2b2"), to, u, .36 / 2 + .064 + out, z + h / 2 - .005, w - .006, .34, h - .018)
        for m, V_q, F in B.values(): K.mesh("files", V_q, F, m, soft=False)
    if VAR == "E": home()
    else: shrouded(*{"A": (-.40, 8.9, .15), "B": (-.12, 7.35, -.05), "C": (-.06, 4.35, .02)}[VAR])
    for g, at, s in ((("l2", (.62, 4.42, .0), 1.15), ("l3", (-.60, 7.95, .0), 1.15), ("l4", (.55, 9.9, .0), 1.2)) if VAR != "E" else (("l2", (.70, 3.35, 1.74), 1.15), ("l3", (-.72, 6.1, 1.80), 1.15), ("l4", (.72, 8.8, 1.82), 1.2))): K.lantern(at, s, g); mark(g, (at[0], at[1], .2))
    for f in list(K.FLAMES): flame(f["at"], f["size"], 14, None, WARM, f["group"]); lamp(f["at"], 13 if f["group"] == "l1" else 34, (1, .60, .28), .035, f["group"]); hide(lamp((f["at"][0] * .5, f["at"][1], 1.5), 5 if f["group"] == "l1" else 9, (1, .62, .32), .30, f["group"]))
    hide(lamp((-.35, .1, 1.75), 2.6, (1, .66, .38), .3, "l1")); hide(area((HX + .25, HY + .1, 6.2), (HX - .05, HY - .05, 0), 17, (.55, .72, 1.0), 1.0, 1.2, "cold", 26)); hide(area((HX, HY, 3.1), (HX, HY, 0), 2.2, (.55, .72, 1.0), 1.1, 1.3, "cold")); mark("hole", (HX, HY, H)); mark("heap", (HX, HY, .3))
    e = (-.22, -1.05, 1.50); K.settle([o for o in K.SCENE.objects if o.type == "MESH" and o.name.split(".")[0] in ("beam", "plank")], -1.0, 1.0, HY - 1.2, HY + 1.3, .012, .05, .05, ground=None, steep=1.4, sd=3, thin=.4, floor=.3) if False else None
    shoot("records" + VAR, e, (e[0] + .40 * 6, e[1] + 6, 1.43), 74, ["cold", "l1", "l2", "l3", "l4", "door"] + (["stove"] if VAR == "E" else []), samples=46, world=(.010, .014, .024), clear=True)
CH = lambda x, y: np.maximum.reduce([np.where((np.abs(x) < .30) & (y > .10) & (y < .36), 1.10 + .13 * np.cos(np.clip(x / .30, -1, 1) * 1.45), 0), np.where((np.abs(x) < .32) & (y > -.36) & (y < .12), .50, 0), np.where((np.abs(x) > .24) & (np.abs(x) < .36) & (y > -.34) & (y < .14), .70, 0)])  # noqa: E731  an armchair, as a height
def shrouded(x0, y0, rot):
    """A chair under a dust sheet. It is only a chair. Laid out section by section from the floor up: seat, arms, back, and what sits highest."""
    Z = [(.0, .475, -.52, .45), (.05, .455, -.49, .43), (.25, .42, -.45, .40), (.46, .405, -.42, .385), (.54, .402, -.37, .38), (.62, .398, -.30, .378), (.69, .380, -.18, .375), (.74, .335, -.05, .37), (.82, .300, .03, .365), (.98, .285, .08, .36), (1.08, .262, .10, .35), (1.14, .205, .11, .34), (1.19, .148, .11, .325), (1.25, .132, .11, .31), (1.30, .105, .13, .29), (1.335, .060, .17, .25), (1.345, .004, .205, .215)]
    n, m = 260, 150; T, V = np.meshgrid(np.linspace(0, 2 * math.pi, n), np.linspace(0, 1, m) ** .92); q = np.array(Z); z = V * 1.345; k = lambda c: np.interp(z, q[:, 0], q[:, c]); hx, f, b_ = k(1), k(2), k(3); cy, hy = (f + b_) / 2, (b_ - f) / 2; pw = 2 / np.interp(z, (0, .5, .9, 1.15, 1.345), (3.0, 3.2, 3.0, 2.2, 2.0)); sg = lambda v: np.sign(v) * np.abs(v) ** pw  # noqa: E731
    low = np.clip(1 - z / 1.2, 0, 1); a = .004 + .034 * low ** 1.4; drift = .7 * fbm(np.cos(T) * 1.3 + 3, np.sin(T) * 1.3 + z * .6, 3, 4); fold = np.cos(T * 9 + 5 * drift + 1.2 * z) * .6 + np.cos(T * 15 - 6 * drift + 2.1) * .4; fold = np.sign(fold) * np.abs(fold) ** .8 * a + .010 * fbm(np.cos(T) * 3, np.sin(T) * 3 + z * 4, 4, 9)
    sag = .022 * np.exp(-((z - .62) / .10) ** 2) * np.cos(np.sin(T) * 9) * (np.sin(T) < 0); x = (hx + fold) * sg(np.cos(T)); y = cy + (hy + fold) * sg(np.sin(T)) + sag; z = z + .012 * low * np.cos(T * 9) * (V < .03); c, s = math.cos(rot), math.sin(rot)
    K.mesh("sheet", np.stack([x0 + x * c - y * s, y0 + x * s + y * c, np.maximum(z, .006)], -1).reshape(-1, 3), K.grid_faces(n, m), cloth("sheet", "#857f70", "#544e43", through=.06, rough=.97)); mark("sheet", (x0, y0, 1.0))
def home():
    """The same corner once it is looked after: the chair without its sheet, a stove, a rug, somebody's blanket."""
    vel, dk, ir = cloth("velvet", "#4c2523", "#2f1615", through=0), wood("leg", "#1a110a", "#38261a", "#5f4631", along=2), K.iron("stove", "#26231f", "#3a2a1c", .5); x0, y0, rot = .40, 4.70, .34; c, s = math.cos(rot), math.sin(rot); at = lambda x, y, z: (x0 + x * c - y * s, y0 + x * s + y * c, z)  # noqa: E731
    def pad(cx, cy, cz, a, b, h, p=3.6, tilt=0.0):
        A, T = np.meshgrid(np.linspace(0, 2 * math.pi, 60), np.linspace(-math.pi / 2, math.pi / 2, 30)); pw = lambda v: np.sign(v) * np.abs(v) ** (2 / p); x, y, z = a * pw(np.cos(T)) * pw(np.cos(A)), b * pw(np.cos(T)) * pw(np.sin(A)), h * pw(np.sin(T)); y = y + tilt * z; q = at(cx + x, cy + y, cz + z); K.mesh("pad", np.stack(q, -1).reshape(-1, 3), K.grid_faces(60, 30), vel)  # noqa: E731
    pad(0, -.10, .40, .30, .30, .10); pad(0, .25, .72, .30, .10, .46, 3.0, .12); pad(-.31, -.08, .52, .065, .29, .17); pad(.31, -.08, .52, .065, .29, .17); pad(0, -.10, .26, .33, .33, .09, 6)
    for x in (-.27, .27):
        for y in (-.32, .30): beam(at(x, y, 0), at(x, y, .2), .045, .045, dk)
    U, V = np.meshgrid(np.linspace(-.30, .30, 60), np.linspace(-.42, .46, 80)); q = at(.31 + .12 * np.sign(V) * np.minimum(np.abs(V), .09) / .09, -.10 + U, .705 - np.clip(np.abs(V) - .09, 0, 1) + .008 * np.sin(U * 40)); K.blanket(np.stack(q, -1), cloth("wool", "#7a3a2e", "#46231d", through=0, stripe="#c0a980"), .014)
    from wagon_rug import rug; rug((.05, 4.35, .012), 1.35, 2.3)
    sx, sy = -.20, 5.95; K.lathe([(.0, .20), (.23, .20), (.25, .24), (.25, .72), (.235, .76), (.0, .76)], ir, (sx, sy, 0), n=40); [beam((sx + .17 * math.cos(a), sy + .17 * math.sin(a), 0), (sx + .15 * math.cos(a), sy + .15 * math.sin(a), .22), .035, .035, ir) for a in (.8, 2.4, 3.9, 5.5)]
    K.lathe([(.075, 0), (.08, .01), (.08, H - .74), (.075, H - .74)], ir, (sx + .02, sy + .06, .74), n=24); [K.lathe([(.082, z), (.092, z), (.092, z + .02), (.082, z + .02)], ir, (sx + .02, sy + .06, 0), n=24) for z in (1.4, 2.1, 2.8)]
    g = glow("grate", (1, .38, .10), 9)
    for i in range(5): o = K.mesh("grate", R._box(sx - .10 + .05 * i, sy - .252, .46, .022, .004, .20), R.BOXF, g, soft=False); o.lightgroup = "stove"
    import yard; yard.kettle((sx - .04, sy - .03, .78), .62); mark("kettle", (sx + .10, sy - .05, 1.02)); lamp((sx + .05, sy - .42, .46), 26, EMBER, .12, "stove"); hide(lamp((sx + .2, sy - .7, .9), 9, (1, .50, .22), .3, "stove")); mark("stove", (sx, sy - .25, .46)); loaf((-.115, 3.92, .016), .22)
    for i in range(9): K.split_log((sx - .28, sy + .52 + .14 * (i % 3), .07 + .13 * (i // 3)), (sx + .12, sy + .52 + .14 * (i % 3), .07 + .13 * (i // 3)), .065)
def cat(at, s):
    """Somebody's cat, sitting in the doorway with its back to the light."""
    P = [(-.10, 0), (.10, 0), (.125, .06), (.12, .13), (.085, .21), (.058, .265), (.066, .30), (.070, .345), (.074, .415), (.040, .378), (.0, .385), (-.040, .378), (-.074, .415), (-.070, .345), (-.066, .30), (-.058, .265), (-.085, .21), (-.12, .13), (-.125, .06)]; m = plain("cat", "#171310", .95); n = len(P); x, y, z = at
    V = [(x + s * a, y - .05, z + s * b) for a, b in P] + [(x + s * a, y + .05, z + s * b) for a, b in P]; import bpy as b
    me = b.data.meshes.new("cat"); me.from_pydata(V, [], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]); me.materials.append(m); K.put(b.data.objects.new("cat", me))
    tube([(x + .09 * s, y - .04, z + .02), (x + .20 * s, y - .10, z + .02), (x + .25 * s, y - .04, z + .03), (x + .22 * s, y + .06, z + .045)], .017 * s, m, 8, taper=.6)
def loaf(at, turn=.0):
    """The same cat, come nearer: paws tucked in, on the rug, its face this way. A few round shapes run into one another; the light does the rest."""
    m = plain("catfur", "#2b221d", .85, vary=.35, scale=60, bump=.5); c, s = math.cos(turn), math.sin(turn); W = lambda x, y, z: (at[0] + x * c - y * s, at[1] + x * s + y * c, at[2] + z)  # noqa: E731
    def ball(cx, cy, cz, a, b, h):
        A, T = np.meshgrid(np.linspace(0, 2 * math.pi, 48), np.linspace(-math.pi / 2, math.pi / 2, 26)); q = W(cx + a * np.cos(T) * np.cos(A), cy + b * np.cos(T) * np.sin(A), np.maximum(cz + h * np.sin(T), .002)); K.mesh("cat", np.stack(q, -1).reshape(-1, 3), K.grid_faces(48, 26), m)
    ball(0, .10, .105, .150, .215, .120); ball(0, .19, .115, .160, .150, .130); ball(0, -.06, .110, .118, .110, .115); ball(0, -.10, .225, .082, .074, .072); ball(-.035, -.148, .205, .034, .034, .028); ball(.035, -.148, .205, .034, .034, .028); ball(-.055, -.145, .03, .04, .05, .03); ball(.055, -.145, .03, .04, .05, .03)
    for k in (-1, 1):
        A = np.linspace(0, 2 * math.pi, 14, endpoint=False); rim = [W(k * .050 + .032 * math.cos(a), -.092 + .018 * math.sin(a), .268) for a in A] + [W(k * .066, -.090, .352)]; K.mesh("ear", np.array(rim), [(i, (i + 1) % 14, 14) for i in range(14)], m)
    tube([W(.13, .24, .04), W(.20, .12, .035), W(.185, -.04, .032), W(.12, -.15, .030)], .026, m, 12, taper=.7); mark("cat", W(0, -.172, .232))
main()
