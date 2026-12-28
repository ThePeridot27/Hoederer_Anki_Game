"""The sky over the camp: what lies under it. One sits low beside the fire and looks up over the tents."""
import random
from theme import *
import yard
from kit import fbm, smooth, log, lump, cloth, wood, plain, rope, beam, tube, hang, sheet
FIRE = (3.75, 7.6)
def lie(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return .10 * fbm(x * .45, y * .45, 3, 61) + .55 * smooth(9, 22, y) + .9 * smooth(6, 24, np.abs(x) - .25 * y) + .010 * np.clip(y - 20, 0, 200) + .8 * smooth(18, 60, y) * fbm(x * .05, y * .05, 3, 62)
def ground():
    g = K.Ground(-10.5, 11.5, 2.6, 17.0, step=.0135, sd=61, swell=0)
    g.Z += lie(g.X, g.Y).astype(np.float32); fx, fy = FIRE
    g.path([(-10, 6.2), (-4.5, 6.6), (.2, 6.7), (fx - 1.0, fy)], .52, .10, .4)
    g.path([(-3.9, 9.8), (-1.6, 8.2), (fx - 1.0, fy + .2)], .40, .09, .35); g.path([(-9.4, 11.8), (-7.4, 8.6), (-4.5, 6.8)], .40, .09, .35); g.path([(7.6, 10.9), (5.6, 9.0), (fx + .8, fy + .5)], .40, .09, .35)
    for a, b, c in ((fx, fy, 1.9),):
        k = smooth(c * 1.15, c * .55, np.hypot(g.X - a, g.Y - b) * (1 + .25 * fbm(g.X * .9, g.Y * .9, 3, 71)))
        g.worn = np.maximum(g.worn, k.astype(np.float32)); g.dirt = np.maximum(g.dirt, (k * .45).astype(np.float32)); g.Z -= (.07 * k).astype(np.float32)
    g.milling(fx, fy, 2.0, 70, .05)
    for off in (-.2, .05, .22): g.walk([(-10, 6.2 + off), (-4.5, 6.6 + off), (.2, 6.7 + off), (fx - 1.0, fy + off)], deep=.07)
    for off in (-.12, .12): g.walk([(-3.9 + off, 9.8), (-1.6 + off, 8.2), (fx - 1.2, fy + .2)], deep=.07); g.walk([(-9.4 + off, 11.8), (-7.4 + off, 8.6), (-4.5, 6.8)], deep=.07)
    g.walk([(-1.2, 2.7), (.6, 4.6), (2.4, 6.2)], deep=.10); g.walk([(-6.5, 3.2), (-5.4, 6.0), (-5.0, 8.6)], deep=.12)
    g.thaw(fx, fy, .62, 1.2, floor=float(lie(fx, fy)) - .13)
    return g
def tent(x, y, rot, g, s=1.0, sd=1, L=3.4, open_=.55, snow=True):
    """A ridge tent of heavy linen, sagging between its poles, the front half open. The lamp inside hangs from the ridge."""
    z0 = float(lie(x, y)) - .03; r = random.Random(sd); c, q = math.cos(rot), math.sin(rot); H, hw = 2.15 * s, 1.55 * s; L *= s
    at = lambda u, v, z: np.stack([x + np.asarray(u) * c - np.asarray(v) * q, y + np.asarray(u) * q + np.asarray(v) * c, z0 + np.asarray(z)], -1)  # noqa: E731
    lin = cloth("tent%d" % (sd % 3), ("#a8946c", "#9c8a68", "#b09a72")[sd % 3], ("#6a5636", "#5f4e37", "#75603c")[sd % 3], through=.50, seams=5, frost=.35); pole = wood("pole", "#2a1d12", "#55402b", "#86704f", along=2)
    for v in (.02, L - .02): log(tuple(at(0, v, -.1)), tuple(at(0, v, H + .30 * s)), .034, cut=False)
    log(tuple(at(0, -.22, H - .02)), tuple(at(0, L + .2, H)), .032, cut=False)
    nu, nv = 60, 40; caps = []
    for side in (-1, 1):
        V, S = np.meshgrid(np.linspace(0, L, nu), np.linspace(0, 1, nv)); out = hw * S ** .93; z = (H + .03) * (1 - S) ** 1.02
        P = at(side * out, V, z); pins = np.zeros((nv, nu), bool); pins[0] = True; pins[-1, ::8] = True; pins[-1, -1] = True
        P = hang(P, pins, 420, 1.03, (0, 0, 0), gust=0, sd=sd + side); P[..., 2] = np.maximum(P[..., 2], z0 - .02); sheet(P, lin); caps.append(P)
        for i in (0, nu // 2, nu - 1):
            a = P[int(nv * .62), i]; o = at(side * (hw + .85 * s), i / (nu - 1) * L, .03); rope(tuple(a), tuple(o), .008, .02); beam(tuple(o + np.array((0, 0, -.12))), tuple(o + np.array((0, 0, .13))), .035, .03, pole)
    for end in (0, 1):  # the ends: the far one closed, the near one parted
        for side in (-1, 1):
            T, S = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 1, 40)); w = hw * S ** .93; keep = open_ * np.clip((S - .10) / .9, 0, 1) ** 1.1 if end == 0 else 0 * S
            u = w * (T * (1 - keep) + keep) + (.03 * np.sin(T * 24) * S * (1 - T) if end == 0 else 0); v = np.full_like(u, -.01 if end == 0 else L + .01) + (.05 * np.cos(T * 24) * S * (1 - T) - .10 * S * (1 - T) if end == 0 else 0)
            sheet(at(side * u, v, (H + .02) * (1 - S) ** 1.02), lin)
    # what one sees through the gap: straw, a rolled blanket, a bed's edge
    K.lathe([(0, -.36), (.10, -.36), (.12, -.30), (.12, .30), (.10, .36), (0, .36)], cloth("roll%d" % sd, ("#6d3a30", "#4a4a3c", "#3d4656")[sd % 3], "#2c211a", through=0), tuple(at(-.35 * s, .9 * s, .14)), n=24, tilt=(90, 0, math.degrees(rot) + 80), wob=.06)
    K.crate(tuple(at(.62 * s, 1.0 * s, .0)), (.5, .4, .34), math.degrees(rot) + 10)
    lp = tuple(at(.05, .95 * s, H * .55)); lamp(lp, 34 * s * s, (1, .60, .28), .07, g); lamp(tuple(at(0, L * .72, .55)), 16 * s * s, (1, .52, .20), .12, g)
    K.FLAMES.clear(); mark(g, at(0, 0, H * .5)); return caps
def main():
    start(); K.seed(61); g = ground(); g.build(lod=[(0, 1), (5.0, 2), (8.5, 3)]); K.THE_GROUND = g; fx, fy = FIRE; fz = float(lie(fx, fy))
    # the fire, its kettle, the logs round it, from the camp's own yard
    before = set(K.SCENE.objects); yard.FIRE = (fx, fy); yard.fire("logs3"); yard.seats(False, ""); it = [o for o in K.SCENE.objects if o not in before]
    for o in it: o.location.z += fz
    K.LIGHTS = {}
    n0 = set(K.SCENE.objects)
    tent(-4.6, 9.3, -.42, "tent1", 1.0, 1); tent(-10.2, 13.2, -.50, "tent2", 1.0, 2); tent(8.9, 12.6, .70, "tent3", 1.05, 3)
    near = [o for o in K.SCENE.objects if o not in n0 and o.type == "MESH"]
    K.seed(5)
    # close by: a chest with a lantern, a cup and a book on it, and a fur-lined blanket over its edge
    cz = float(lie(-1.98, 2.9)); K.crate((-1.98, 2.92, cz - .02), (.80, .52, .76), 14); top = cz + .755
    R.book((-2.13, 2.84, top), .045, .17, .23, "#6a2a20", rot=24, flat=True); R.book((-2.12, 2.85, top + .047), .032, .15, .21, "#2f4a44", rot=8, flat=True)
    K.lantern((-1.80, 3.03, top), 1.12, "near"); K.cup((-1.80, 2.74, top), .040, .078, rot=.7); mark("cup", (-1.80, 2.74, top + .08)); mark("lantern", (-1.80, 3.03, top + .16))
    f = next(q for q in K.FLAMES if q["group"] == "near"); flame(f["at"], f["size"], 14, 9, (1, .58, .26), "lantern")
    # split wood under snow by the near tent, a sledge, a bucket, snowshoes
    for i in range(17): a = i % 6; b = i // 6; K.split_log((-6.6 + a * .17, 6.9, float(lie(-6.6, 6.9)) + .06 + b * .14), (-6.5 + a * .17, 7.45, float(lie(-6.6, 7.2)) + .06 + b * .14), .085)
    K.sledge((1.0, 9.6, float(lie(1.0, 9.6))), 1.2); yard.bucket((fx - 1.55, fy + 1.15, fz))
    K.lantern((5.72, 9.0, 1.52 + fz), 1.25, "post", hook=.14); log((5.95, 9.05, fz - .3), (5.93, 9.05, fz + 1.95), .055, cut=False); tube([(5.94, 9.05, fz + 1.86), (5.72, 9.0, fz + 1.86), (5.72, 9.0, fz + 1.78)], .008, K.iron(), 6)
    f = [q for q in K.FLAMES if q["group"] == "post"][0]; flame(f["at"], f["size"], 14, 22, (1, .58, .26), "post")
    g_ = lambda X, Y: g.field(X, Y)  # noqa: E731
    K.settle([o for o in near if o.name.split(".")[0] in ("canvas", "split", "log")], -8.5, 10.5, 8.2, 17.0, .02, .07, .07, ground=g_, steep=1.9, sd=3, thin=.5, floor=.2)
    # the wood round the clearing: low towards the middle, so that the sky comes down to it
    r = random.Random(12); T, Y = np.meshgrid(np.linspace(-1.3, 1.3, 560), np.concatenate([np.linspace(5, 60, 360), np.linspace(60.5, 420, 200)])); X = T * (Y + 9)
    ins = smooth(-10.9, -10.2, X) * smooth(11.9, 11.2, X) * smooth(17.4, 16.6, Y); K.mesh("floor", np.stack([X, Y, lie(X, Y) - .45 * ins + .01], -1).reshape(-1, 3), K.grid_faces(560, 560), K.snowy("snow"), np.ones((560 * 560, 3)) * K.SNOW)
    kinds = ((3, 9.0, .5), (4, 12.0, .45), (5, 14.0, .5), (6, 10.0, .55), (7, 15.0, .45))
    for x, y, k, s in ((-9.4, 8.2, 1, .36), (10.6, 9.6, 2, .40), (13.0, 13.0, 0, .62), (-7.0, 16.4, 0, .46), (-14.6, 15.4, 4, .40), (13.4, 16.4, 4, .38), (4.6, 18.0, 3, .36), (-2.9, 18.4, 0, .40)): K.plant(kinds[k], (x, y, float(lie(x, y)) - .1), r.uniform(0, 6.28), s)
    c = 0
    while c < 260:
        y = 21 + 130 * r.random() ** 1.3; x = r.uniform(-1, 1) * (y * 1.0 + 4); side = min(1, abs(x) / (y * .9)); s = r.uniform(.28, .40) * (1 + .45 * side ** 2) * (1 + .004 * y)
        K.plant(kinds[c % 5], (x, y, float(lie(x, y)) - .2), r.uniform(0, 6.28), s); c += 1
    from houses import mountain
    mountain(23, -900, 900, 420, 1500, 128, group="far")
    X, Y = np.meshgrid(np.linspace(-900, 900, 260), np.linspace(150, 640, 120)); K.mesh("slope", np.stack([X, Y, 1.0 + 24 * smooth(150, 560, Y) + 5 * fbm(X * .012, Y * .012, 4, 7) * smooth(150, 300, Y)], -1).reshape(-1, 3), K.grid_faces(260, 120), K.snowy("snow"), np.ones((260 * 120, 3)) * K.SNOW)
    c = 0
    while c < 420:  # far woods at the foot of it
        y = 150 + 330 * r.random(); x = r.uniform(-1, 1) * y * 1.0
        if fbm(np.array([x * .012]), np.array([y * .02]), 3, 15)[0] < .02: continue
        K.plant(kinds[c % 5], (x, y, 1.0 + 24 * float(smooth(150, 560, np.array(y))) - .5), r.uniform(0, 6.28), r.uniform(.6, 1.0)); c += 1
    lamp((fx - .12, fy - .10, fz + .42), 250, EMBER, .15, "fire"); lamp((fx + .10, fy + .04, fz + .75), 200, (1, .46, .17), .18, "fire"); mark("fire", (fx, fy, fz)); mark("firetop", (fx, fy, fz + 1.0))
    sun((-.45, -.35, .7), .55, MOON, 2.0, "cold")
    for f in ("smoke",): mark(f, (fx, fy, fz + 1.7))
    shoot("sky", (0, -.2, 1.22), (0, 10, 3.50), 78, ["cold", "fire", "tent1", "tent2", "tent3", "lantern", "post"], samples=64, world=(.035, .055, .105), clear=True)
main()
