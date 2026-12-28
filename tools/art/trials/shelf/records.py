"""The records room: a house for sick minds, left long ago. Case files to the ceiling, and snow that came in through the roof."""
import sys, random
import rig as G
from rig import *
LATE = "late" in sys.argv
def main():
    G.start(); K.seed(29); r = random.Random(6)
    st = K.iron("rack", "#30322f", "#4a3426", .55); pl = ("#6f7468", "#8a8d7e", "#a09f8c")
    H = 3.3
    K.wall((-2.9, 11), (2.9, 11), H, step=.03, sd=70, dust=0, tones=pl)
    tile = K.plain("floor", "#2b2c28", .16, vary=.5, scale=2.2, bump=.10, dist=.01)
    K.mesh("floor", [(-4, -2, 0), (4, -2, 0), (4, 11, 0), (-4, 11, 0)], [(0, 1, 2, 3)], tile, soft=False)
    # ceiling: planks and beams, and the hole
    hx, hy = .10, 5.4
    for i in range(40):
        x = -3.0 + i * .152
        for a, b in ((-2, hy - .75 + .5 * math.sin(i * 2.1)), (hy + .85 + .45 * math.sin(i * 1.3 + 1), 11)) if abs(x - hx) < .78 + .2 * math.sin(i) else ((-2, 11),):
            K.plank((x, a, H), (x, b, H), .148, .02, mat=K.wood("ceil", "#23221d", "#5a594e", "#8a8877", along=1))
    for y in (-.6, 1.4, 3.4, 7.4, 9.4): K.beam((-3, y, H - .10), (3, y, H - .10), .13, .18, K.wood("cb", "#1b1814", "#3f372c", "#665a48", along=0))
    K.beam((-.9, hy - .2, H - .15), (.75, hy + .5, H - 1.0), .12, .15, K.wood("cb", "#1b1814"))
    # racks: one long aisle, files standing in them, some fallen out
    cols = ["#8d7f5e", "#a59669", "#6d6248", "#8b5a3a", "#5d5f52", "#b5a87f", "#74402c"]
    fm = [K.plain("file%d" % i, c, .9, vary=.3, scale=16, bump=.25) for i, c in enumerate(cols)]; red = K.plain("tab", "#b0261a", .7); tab = K.plain("tab2", "#cfc4a0", .9)
    B = {}
    def box(m, x, y, z, a, b, c):
        q = B.setdefault(m.name, (m, [], [])); o = len(q[1]); q[1].extend(R._box(x, y, z, a, b, c)); q[2].extend(tuple(o + i for i in f) for f in R.BOXF)
    for s in (-1, 1):
        for k in range(8):
            y = -.9 + k * 1.42
            for yy in (y, y + 1.36):
                for dx in (.92, 1.36): box(st, s * dx, yy, 1.45, .035, .035, 2.9)
            for j in range(7):
                z = .12 + j * .43; box(st, s * 1.14, y + .68, z, .48, 1.38, .022)
                u = y + .05
                while u < y + 1.30:
                    w, h, d = r.uniform(.012, .050), r.uniform(.24, .33), r.uniform(.30, .38)
                    if r.random() < (.10 if k < 5 else .16): u += r.uniform(.06, .30); continue
                    m = fm[r.randrange(7)]; box(m, s * (.93 + d / 2), u + w / 2, z + .011 + h / 2, d, w, h)
                    if r.random() < .5: box(red if r.random() < .3 else tab, s * (.93 - .004), u + w / 2, z + .02 + h * r.uniform(.55, .85), .010, w * .8, .045)
                    u += w + .003
        for k in range(5): pass
    for m, V, F in B.values(): K.mesh("files", V, F, m, soft=False)
    # loose leaves on the floor, wet
    for i in range(70):
        x, y = r.gauss(0, .42), r.uniform(.6, 9)
        if abs(x) > .86: continue
        R.paper((x, y, .004 + .001 * (i % 5)), .21, .29, r.uniform(0, 360), i % 6, .004, (lambda U, V: .55 * (np.sin(V * 38) > .5) * (np.abs(U) < .8) * (np.abs(V) < .85)), ("#aaa184", "#978d70", "#b9b093")[i % 3], n=26)
    # snow under the hole
    U, T = np.meshgrid(np.linspace(-1, 1, 260), np.linspace(-1.9, 1.9, 420)); q = np.hypot(U / .92, T / 1.6)
    Z = .30 * K.smooth(1.0, .0, q + .22 * K.fbm(U * 1.6, T * 1.4, 4, 13)) ** 1.3 + .10 * K.fbm(U * 2.2, T * 1.9, 4, 3) * K.smooth(1.0, .5, q) + .015 * K.fbm(U * 14, T * 14, 3, 4) * K.smooth(1, .6, q) - .030
    K.mesh("drift", np.stack([hx + U * .92, hy + T, Z], -1).reshape(-1, 3), K.grid_faces(260, 420, Z[:-1, :-1] > .002), K.snowy("snow"), np.ones((260 * 420, 3)) * K.SNOW)
    fl = K.plain("flake", "#dfe6ee", .9, vary=0, bump=0)
    for i in range(260): K.lump((hx + r.gauss(0, .42), hy + r.gauss(0, .55), r.uniform(.3, 3.2)), (.006,) * 3, fl, .1, sub=1)
    # a trolley with a lantern; a chair that faces the wrong way
    for z in (.42, .82): K.plank((-.98, 1.92, z), (-.42, 1.92, z), .40, .02, mat=st)
    for x in (-.96, -.44):
        for y in (1.75, 2.09): K.tube([(x, y, .04), (x, y, .86)], .010, st, 8)
    K.lantern((-.62, 1.92, .835), 1.05, "tent"); R.book((-.85, 1.92, .832), .05, .2, .28, "#564430", rot=8, flat=True); R.book((-.84, 1.92, .882), .03, .2, .28, "#43201b", rot=-5, flat=True)
    if LATE:
        for y, x in ((3.6, .62), (7.4, -.55), (8.9, .5)): K.lantern((x, y, .01), 1.0, "tent")
    G.flames(2.2 if not LATE else 3.4)
    G.area((hx + .1, hy, 5.2), (hx - .1, hy + .1, 0), 150 if not LATE else 230, (.62, .76, 1.0), .9, 1.1)
    G.area((0, 10.8, 2.6), (0, 6, 1), 14, COLD, 2, .8); G.lamp((.2, -1.2, 2.2), 7, (.7, .8, 1), .4)
    G.shoot("records" + ("_late" if LATE else ""), (.12, -1.15, 1.42), (.02, 5, 1.36), 66, exposure=.75, world=(.01, .014, .022))
main()
