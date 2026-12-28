"""What she keeps in jars: something black in each, that settles once you know what it is."""
import sys, random
import rig as G
from rig import *
LATE = "late" in sys.argv
def fluid(name, col, dens, emit=0.0):
    if name in K.MATS: return K.MATS[name]
    q = K.Nodes(name); b = q.b
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = .04
    b.inputs["Transmission Weight"].default_value = dens; b.inputs["IOR"].default_value = 1.18
    if emit: b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    K.MATS[name] = q.m
    return q.m
def shard(at, s, r, m):
    for _ in range(r.randrange(5, 9)):
        a, t = r.uniform(0, 6.28), r.uniform(.1, 1.1); L = s * r.uniform(.5, 1.1); w = s * r.uniform(.10, .17)
        d = np.array((math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t))); p = np.array(at); u = np.cross(d, (.3, .2, .9)); u /= np.linalg.norm(u); v = np.cross(d, u)
        ring = [p + w * (math.cos(k * 1.2566) * u + math.sin(k * 1.2566) * v) for k in range(5)]
        V = ring + [q + d * L * .72 for q in ring] + [p + d * L]
        K.mesh("shard", V, [(k, (k + 1) % 5, 5 + (k + 1) % 5) for k in range(5)] + [(k, 5 + (k + 1) % 5, 5 + k) for k in range(5)] + [(5 + k, 5 + (k + 1) % 5, 10) for k in range(5)], m, soft=False)
def jar(x, y, z, r_, h, calm, R_, stars):
    prof = [(0, .004), (r_ * .92, .004), (r_, .014), (r_, h * .80), (r_ * .86, h * .90), (r_ * .72, h * .94), (r_ * .74, h), (r_ * .80, h * 1.01)]
    g = K.lathe(prof, GLASS, (x, y, z), n=36)
    inn = [(0, .010), (r_ * .90, .010), (r_ * .955, .020), (r_ * .955, h * .74), (0, h * .74)]
    if calm:
        K.lathe(inn, fluid("clear", (1.0, .62, .20), .97), (x, y, z), n=30)
        shard((x, y, z + .022), h * .20, R_, STILL)
    else:
        K.lathe(inn, fluid("murk", (.55, .60, .50), .97), (x, y, z), n=30)
        c = (x + R_.uniform(-.1, .1) * r_, y + R_.uniform(-.2, .1) * r_, z + h * R_.uniform(.34, .48))
        kind = R_.randrange(3)
        if kind == 0:
            shard(c, h * .27, R_, LIVE)
        else:  # a knot of something that has put out feelers
            K.lump(c, (r_ * .34, r_ * .34, h * .11), LIVE, .5, sub=4, freq=3)
            for _ in range(9):
                a = R_.uniform(0, 6.28); e = r_ * R_.uniform(.65, .93); up = h * R_.uniform(-.28, .24)
                K.tube([c, (c[0] + e * .5 * math.cos(a + .4), c[1] + e * .5 * math.sin(a + .4), c[2] + up * .3), (c[0] + e * .85 * math.cos(a), c[1] + e * .85 * math.sin(a), c[2] + up), (c[0] + e * math.cos(a - .2), c[1] + e * math.sin(a - .2), c[2] + up * 1.3)], r_ * .035, LIVE, 6, taper=.3)
        G.hide(G.lamp((c[0], c[1] - r_ * .2, c[2]), .16, (1, .25, .05), .03))
    if stars == 3: K.lathe([(0, 0), (r_ * .84, 0), (r_ * .86, .012), (r_ * .70, .020), (r_ * .30, .024), (0, .024)], WAX, (x, y, z + h), n=30, wob=.10)
    else: K.lathe([(0, 0), (r_ * .80, 0), (r_ * .80, .016), (0, .018)], CORK if stars == 2 else R.OAK(), (x, y, z + h), n=24)
    K.mesh("label", [(x + r_ * 1.012 * math.sin(a), y - r_ * 1.012 * math.cos(a), z + h * k) for k in (.10, .30) for a in np.linspace(-.55, .55, 9)], [(i, i + 1, 10 + i, 9 + i) for i in range(8)], K.plain("lab", "#c2b48e", .9, vary=.15), soft=True)
def main():
    global GLASS, WAX, CORK, LIVE, STILL
    G.start(); K.seed(7); r = random.Random(12)
    GLASS = K.plain("jarglass", "#b9c6c2", .03, vary=.02, bump=0); GLASS.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = .97
    GLASS.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.12
    WAX = K.plain("wax", "#8d1712", .35, vary=.2, scale=20, bump=.1); CORK = K.plain("cork", "#8a6a44", .9, vary=.4, scale=40, bump=.5)
    LIVE = fluid("live", (.02, .012, .010), 0); LIVE.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .18
    LIVE.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, .16, .03, 1); LIVE.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .012
    STILL = K.plain("still", "#15110f", .15, .3, vary=.3)
    K.wall((-3, 3.0), (3, 3.0), 3.0, step=.02, sd=40, dust=0, tones=("#2a2723", "#47423a", "#625b50"), course=(.14, .24), wide=(.2, .5))
    B = K.wood("slab", "#150e09", "#38261a", "#5e4430", along=0, rough=.6)
    lev = (.52, 1.02, 1.55, 2.08)
    for z in lev:
        K.plank((-3, 2.72, z - .022), (3, 2.72, z - .022), .42, .044, mat=B)
        for x in (-2.45, -1.2, 0, 1.2, 2.45): K.beam((x, 2.98, z - .22), (x, 2.60, z - .05), .045, .045, B)
    n = 0
    for li, z in enumerate(lev):
        x = -2.55
        while x < 2.5:
            r_ = r.uniform(.070, .125); h = min(.40, r_ * r.uniform(2.3, 3.4)); st = r.choice((1, 2, 2, 3))
            calm = r.random() < (.62 if LATE else .12)
            jar(x + r_, 2.70 - r.uniform(0, .07), z, r_, h, calm, r, st); x += 2 * r_ + r.uniform(.03, .11); n += 1
        G.hide(G.area((0, 2.72, z + .44), (0, 3.0, z + .16), 26 if not LATE else 40, (1, .60, .28), 5.2, .05))
    for i in range(3): R.candle((-1.32 + .12 * i, 1.72 + .05 * (i % 2), .46), .05 + .03 * i, .018, "wall", True, .036)
    K.plank((-3, 1.62, .435), (3, 1.62, .435), .62, .05, mat=B)
    R.tome((-.95, 1.60, .46), 6, .8, True, 5); R.book((1.05, 1.62, .46), .04, .14, .2, "#43201b", rot=-12, flat=True)
    K.cup((1.38, 1.66, .46), rot=1.0)
    G.flames(1.4); G.area((2.6, .2, 2.7), (0, 2.7, 1.2), 12, COLD, .6, 1.2); G.lamp((-1.8, .8, 2.0), 14, WARM, .3)
    print("jars", n)
    G.shoot("jars" + ("_late" if LATE else ""), (0, -.25, 1.26), (0, 2.7, 1.24), 68, exposure=.7)
main()
