"""The black ice: a lake frozen over, pages lying in it. One clears the snow away and reads what is underneath."""
import sys, random
import rig as G
from rig import *
LATE = "late" in sys.argv
def main():
    G.start(); K.seed(41); r = random.Random(9)
    q = K.Nodes("ice"); b = q.b; v = q.coords()
    b.inputs["Base Color"].default_value = (.70, .86, .92, 1); b.inputs["Transmission Weight"].default_value = 1; b.inputs["IOR"].default_value = 1.14
    n1 = q.noise(v, 2.2, 8, .68); q.link(q.ramp(n1, [(.50, (.015,) * 3), (.72, (.24,) * 3)]), b.inputs["Roughness"]); q.bump(q.math("ADD", q.math("MULTIPLY", n1, .7), q.math("MULTIPLY", q.noise(v, 30, 4, .7), .08)), .10, .02)
    K.mesh("ice", [(-6, -2, 0), (6, -2, 0), (6, 9, 0), (-6, 9, 0)], [(0, 1, 2, 3)], q.m, soft=False)
    K.mesh("deep", [(-9, -4, -1.5), (9, -4, -1.5), (9, 12, -1.5), (-9, 12, -1.5)], [(0, 1, 2, 3)], K.plain("deepw", "#03080b", .6, vary=.3, scale=1.2, bump=0), soft=False)
    # cracks: white sheets that go down into the ice, forking
    cr = K.Nodes("crack"); cr.b.inputs["Base Color"].default_value = (.75, .88, .95, 1); cr.b.inputs["Alpha"].default_value = .16; cr.b.inputs["Roughness"].default_value = .6; cr.b.inputs["Emission Color"].default_value = (.45, .65, .8, 1); cr.b.inputs["Emission Strength"].default_value = .05
    def crack(x, y, a, L, d, lvl=0):
        P = [(x, y)]
        for i in range(int(L / .07)):
            a += r.gauss(0, .16); x += .07 * math.cos(a); y += .07 * math.sin(a); P.append((x, y))
            if lvl < 2 and r.random() < .055: crack(x, y, a + r.choice((-1, 1)) * r.uniform(.4, 1.1), L * r.uniform(.25, .55), d * .6, lvl + 1)
        P = np.array(P); t = np.linspace(0, 1, len(P)); lean = r.uniform(-.12, .12)
        V = np.concatenate([np.c_[P, np.full(len(P), -.002)], np.c_[P[:, 0] + lean * d * 2, P[:, 1] + lean * d, -d * (1 - .8 * t) - .004]]); m = len(P)
        K.mesh("crack", V, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], cr.m)
        w = .0035 * (1 - .4 * lvl); N = np.gradient(P, axis=0); N = np.c_[-N[:, 1], N[:, 0]] / (np.linalg.norm(N, axis=1)[:, None] + 1e-9)
        ww = (w * (1 - .7 * t))[:, None]; K.mesh("line", np.concatenate([np.c_[P - N * ww, np.full(m, .001)], np.c_[P + N * ww, np.full(m, .001)]]), [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], K.plain("rime", "#dbe8ef", .8, vary=.1))
    for x, y, a, L in ((-2.6, .6, .35, 5.0), (2.4, .2, 2.0, 4.2), (-.6, 3.6, -.6, 3.4), (.9, 2.9, .9, 2.6), (-1.7, 2.3, 1.3, 2.4), (.2, .3, 2.7, 2.0)): crack(x, y, a, L, r.uniform(.03, .08))
    # pages, at every depth
    for i in range(46):
        x, y = r.uniform(-2.7, 2.7), r.uniform(.2, 5.6); dz = r.uniform(.04, .75) ** 1.3
        if abs(x) < .55 and 1.2 < y < 2.2 and dz < .3: dz += .3
        w = .23 if r.random() < .7 else .17
        o = R.paper((0, 0, 0), w, w * 1.38, 0, i % 9, .030, (lambda U, V, k=i: .80 * (np.sin(V * 34 + k) > .35) * (np.abs(U) < .80 - .1 * np.sin(V * 9 + k)) * (np.abs(V) < .86)), ("#d8c99e", "#c7b688", "#e2d6b2")[i % 3], n=60)
        K.turn(o, (x, y, -.03 - dz), (r.uniform(-20, 20), r.uniform(-20, 20), r.uniform(0, 360)))
        if i % 4 == 0: K.lathe([(0, 0), (.022, .001), (.024, .005), (.016, .008), (0, .007)], K.plain("wax", "#b51f14", .35, vary=.2), (x + .02, y - .06, -.018 - dz), n=20, wob=.12)
    bub = K.plain("bubble", "#cfe0e8", .5, vary=.1); 
    for _ in range(26):
        x, y, n = r.uniform(-2.6, 2.6), r.uniform(.3, 5), r.randrange(3, 9)
        for i in range(n): s = r.uniform(.005, .022); K.lump((x + r.gauss(0, .05), y + r.gauss(0, .05), -.015 - .035 * i), (s, s, .003), bub, .03, sub=3)
    # snow, swept aside in one wide clearing
    wx, wy = (1.72, 1.15) if not LATE else (2.5, 2.0)
    X, Y = np.meshgrid(np.linspace(-5.2, 5.2, 900), np.linspace(-.8, 9, 820))
    k = np.hypot(X / wx, (Y - 1.75) / wy) + .20 * K.fbm(X * 1.3, Y * 1.3, 4, 5) + .05 * K.fbm(X * 5, Y * 5, 4, 2)
    bank = K.smooth(.92, 1.12, k) * (.055 + .10 * np.exp(-((k - 1.22) / .16) ** 2)) + .05 * K.smooth(1.0, 1.6, k) * (1 + K.fbm(X * .9, Y * .9, 5, 8)) + .012 * K.smooth(1, 1.2, k) * K.fbm(X * 9, Y * 9, 3, 9)
    K.mesh("snow", np.stack([X, Y, bank - .004], -1).reshape(-1, 3), K.grid_faces(900, 820, bank[:-1, :-1] > .0055), K.snowy("snow"), np.ones((900 * 820, 3)) * K.SNOW)
    K.lantern((-1.62 if not LATE else -2.15, 2.62, .06), 1.35, "tent", tilt=(4, -5, 0)); from yard import axe
    # a broom of twigs, put down
    tw = K.wood("twig", "#1d1712", "#4a3626", "#7a5a3c", along=0)
    K.log((1.95, 1.0, .20), (2.75, 2.35, .16), .016, cut=False)
    for i in range(46): a = 1.03 + r.gauss(0, .13); L = r.uniform(.30, .46); K.tube([(1.98, 1.06, .20 + r.gauss(0, .014)), (1.98 - L * math.cos(a), 1.06 - L * math.sin(a), .11 + r.gauss(0, .035))], .0030, tw, 5, taper=.5)
    G.flames(5.0)
    G.sun((-.45, -.5, .75), 1.1 if not LATE else 1.6, MOON, 1.0)
    for x, y in ((-.9, 3.4), (1.4, 2.6), (0, 1.2)): G.hide(G.lamp((x, y, -1.1), 3 if not LATE else 6, (.30, .72, .85), .4))
    G.hide(G.area((0, 2.3, -.012), (0, 2.3, -1), 95 if not LATE else 170, (.46, .74, .92), 5.4, 4.4))
    G.shoot("ice" + ("_late" if LATE else ""), (0, -.55, 1.86), (0, 2.02, .0), 72, exposure=.85, world=(.018, .034, .075))
main()
