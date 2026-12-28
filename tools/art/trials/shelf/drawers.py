"""The wall of drawers: a drawer for every card, a column for every topic, brass for three stars."""
import sys, random
import rig as G
from rig import *
LATE = "late" in sys.argv
def main():
    G.start(); K.seed(11); r = random.Random(5)
    W = K.wood("cab", "#1a0f09", "#43281a", "#76502f", along=0, rough=.5)
    W2 = K.wood("cabv", "#140c07", "#352014", "#5f3f26", along=2, rough=.55)
    brass = K.plain("brass", "#a87c36", .28, 1.0, vary=.25, scale=14, bump=.12)
    dull = K.iron("dull", "#2b2825", "#3d2a1d")
    wax = K.plain("wax", "#8d1712", .35, vary=.2, scale=20, bump=.1)
    lab = [K.plain("lab%d" % i, c, .9, vary=.12) for i, c in enumerate(("#cdbd96", "#b9a87f", "#d6c9a6"))]
    cols, rows, cw, ch = 17, 9, .285, .235
    x0, z0 = -cols * cw / 2, .16
    y = 2.6
    K.mesh("back", R._box(0, y + .32, z0 + rows * ch / 2, cols * cw, .60, rows * ch), R.BOXF, K.plain("inside", "#0a0705", vary=.1, bump=0), soft=False)
    for i in range(cols + 1): K.plank((x0 + i * cw, y, z0 - .02), (x0 + i * cw, y, z0 + rows * ch + .02), .05, .030, up=(1, 0, 0), mat=W2)
    for j in range(rows + 1): K.plank((x0 - .02, y - .002, z0 + j * ch), (x0 + cols * cw + .02, y - .002, z0 + j * ch), .05, .026, up=(0, 0, 1), mat=W)
    for z, d in ((z0 + rows * ch + .05, .12), (z0 + rows * ch + .11, .17), (z0 - .05, .10)): K.beam((x0 - .1, y - .02, z), (x0 + cols * cw + .1, y - .02, z), d, .07, W)
    K.block(-3.2, 3.2, y - .1, y + .7, -.05, .08, 4, .03, "f", dust=0)
    open_ = {(4, 5): .20, (12, 3): .13, (13, 6): .06, (2, 2): .10} if not LATE else {(2, 2): .10, (4, 5): .20, (5, 7): .12, (3, 6): .17, (12, 3): .24, (13, 6): .16, (14, 4): .10, (11, 6): .12, (1, 4): .15, (15, 7): .2}
    for i in range(cols):
        for j in range(rows):
            cx, cz = x0 + (i + .5) * cw, z0 + (j + .5) * ch
            out = open_.get((i, j), r.uniform(-.004, .005))
            stars = 3 if (i * 7 + j * 5) % 10 < 3 else 2 if (i + j * 3) % 3 else 1
            K.mesh("front", R._box(cx, y - .012 - out, cz, cw - .040, .022, ch - .036), R.BOXF, K.wood("dr%d" % r.randrange(4), "#1d110a", ("#4a2d1b", "#553420", "#41281a", "#5b3a22")[r.randrange(4)], "#8a6038", along=0, rough=.45), soft=False)
            if out > .03:  # pulled out: its sides, and the slips that stand in it
                for s in (-1, 1): K.mesh("side", R._box(cx + s * (cw / 2 - .030), y - out / 2 - .01, cz - .01, .010, out, ch - .075), R.BOXF, W, soft=False)
                K.mesh("floor", R._box(cx, y - out / 2, cz - ch / 2 + .030, cw - .06, out, .008), R.BOXF, W, soft=False)
                for k in range(int(out / .011)):
                    yy = y - out + .012 + k * .011
                    K.mesh("slip", R._box(cx + r.uniform(-.006, .006), yy, cz + .012 + r.uniform(-.006, .016), cw - .085, .0022, ch - .085), R.BOXF, lab[r.randrange(3)], soft=False)
            yy = y - .024 - out
            K.mesh("label", R._box(cx, yy, cz + .032, .115, .002, .044), R.BOXF, lab[r.randrange(3)], soft=False)
            m = brass if stars == 3 else dull
            for s in ((-1, 1) if stars == 3 else (0,)):
                pass
            if stars == 3:  # a cup handle of brass
                K.tube([(cx - .045, yy, cz - .032), (cx - .040, yy - .022, cz - .044), (cx, yy - .030, cz - .050), (cx + .040, yy - .022, cz - .044), (cx + .045, yy, cz - .032)], .0065, brass, 10)
                for s in (-1, 1): K.lump((cx + s * .046, yy, cz - .030), (.011, .005, .011), brass, .02, sub=3)
                for q in range(3): K.lump((cx + (q - 1) * .020, yy - .001, cz + .070), (.0055, .004, .0055), brass, .02, sub=2)
            else:
                K.lathe([(0, 0), (.011, 0), (.009, .010), (.015, .019), (.011, .026), (0, .028)], dull if stars == 1 else K.plain("copper", "#6b4024", .42, .9, vary=.4, scale=20), (cx, yy, cz - .036), n=16, tilt=(90, 0, 0))
            if LATE and (i * 5 + j * 11) % 9 < 4 and out < .03: K.lathe([(0, 0), (.017, .001), (.019, .004), (.014, .007), (0, .006)], wax, (cx + .085, yy - .001, cz + .055), n=20, tilt=(90, 0, 0), wob=.12)
    # a ladder on a rail, with her lamp on a rung
    lx = 1.62
    rail = z0 + rows * ch - .30
    K.tube([(x0 - .1, y - .13, rail), (-x0 + .1, y - .13, rail)], .013, brass, 10)
    for s in (-1, 1): K.beam((lx + s * .20, y - .62, 0), (lx + s * .20, y - .13, rail + .16), .05, .03, W2)
    for k in range(7):
        t = (k + .7) / 7.4; K.tube([(lx - .20, y - .62 + .49 * t, t * (rail + .16)), (lx + .20, y - .62 + .49 * t, t * (rail + .16))], .014, W, 10)
    K.lantern((lx - .02, y - .66, 1.16), 1.15, "tent", hook=.12)
    # a counter in front, seen from above its edge
    K.plank((-3, 1.18, .70), (3, 1.18, .70), .62, .05, mat=W)
    R.candle((-1.02, 1.30, .727), .11, .020, "wall", True, .040); R.candle((-.90, 1.22, .727), .06, .018, "wall", True, .036)
    R.tome((-.60, 1.22, .727), 9, .9, True, 3, "#26303b"); R.quill((.86, 1.18, .74), 200, 26); R.crock((1.05, 1.28, .727), .05, .10, "#6b5a48", True)
    R.book((.78, 1.30, .727), .035, .14, .2, "#4d1f1a", rot=14, flat=True)
    for i in range(5): R.paper((.45 + .05 * i, 1.10 + .03 * (i % 2), .729 + .001 * i), .11, .07, -14 + 9 * i, 9 + i, .003, lambda U, V: .7 * (np.sin(V * 20) > .5) * (np.abs(U) < .8), "#cdbd96")
    G.flames(1.5 if not LATE else 1.9)
    G.lamp((-2.2, .9, 2.4), 16 if not LATE else 34, WARM, .3); G.area((3.2, -.5, 2.8), (.5, 2.6, 1.2), 26, COLD, .8, 1.6); G.lamp((0, .4, 2.6), 9, WARM, .5)
    G.shoot("drawers" + ("_late" if LATE else ""), (-.05, -.62, 1.30), (0, 2.6, 1.22), 66, exposure=.55)
main()
