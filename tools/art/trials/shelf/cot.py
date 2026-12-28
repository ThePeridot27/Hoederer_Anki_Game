"""Beside the cot: somebody lies behind the canvas. One reads until morning, so that they aren't alone with it."""
import sys, random
import rig as G
from rig import *
LATE = "late" in sys.argv
def main():
    G.start(); K.seed(51); r = random.Random(2)
    LIME = ("#5d564a", "#8b806d", "#aa9d86")
    for s_ in (-1, 1): K.wall((s_ * 3.4, -2.2 if s_ < 0 else 4.4), (s_ * 3.4, 4.4 if s_ < 0 else -2.2), 2.9, step=.025, sd=84 + s_, dust=0, tones=LIME, course=(.11, .20), wide=(.17, .42), rough=.009)
    K.wall((-3.4, 4.4), (3.4, 4.4), 2.9, step=.02, sd=81, dust=0, tones=LIME, course=(.11, .20), wide=(.17, .42), rough=.009)
    for i in range(34): x = -3.4 + i * .205; K.plank((x, -2.2, -.018), (x, 4.5, -.018), .197, .035, mat=R.BOARD())
    R.joists(-3.4, 3.4, -2.2, 4.4, 2.55, 10, .14)
    # the screen: canvas on a line, in soft folds, lit from behind
    C = K.cloth("screen", "#b09d78", "#7a6849", through=.62)
    n, m = 260, 60; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m)); X = U * 2.05
    Y = 2.55 + .045 * np.sin(X * 11 + .6 * np.sin(X * 3)) * (.35 + .65 * V) + .03 * np.sin(X * 4.3) * V; Z = 2.12 - .05 * (1 - U ** 2) - V * 1.86 + .012 * np.sin(X * 11) * V
    K.sheet(np.stack([X, Y, Z], -1), C, sub=0); K.rope((-3.4, 2.55, 2.17), (3.4, 2.55, 2.17), .008, .05)
    for i in range(24): x = -2.0 + i * .174; K.tube_ = None; K.tube([(x + .022 * math.cos(t), 2.55, 2.125 + .026 * math.sin(t)) for t in np.linspace(0, 6.28, 14)], .003, K.iron(), 5)
    # behind it: cot, somebody under a blanket, a lamp on the floor beyond
    y = 3.12; bl = K.plain("bl", "#3a2a22", .95); 
    K.plank((-1.05, y, .40), (1.05, y, .40), .70, .05, mat=R.OAK())
    for x in (-1.05, 1.05): K.beam((x, y, 0), (x, y, .74 if x < 0 else .60), .07, .07, R.OAK())
    K.lump((-.74, y, .53), (.26, .20, .085), bl, .05); head = K.lump((-.73, y, .685), (.118, .095, .098), bl, .03, sub=5)
    K.lump((-.66, y - .02, .665), (.030, .02, .022), bl, .02, sub=3); K.lump((-.735, y, .775), (.035, .03, .02), bl, .1, sub=3)
    xs = np.linspace(-.52, 1.0, 30); prof = [.60 + (.17 * math.exp(-((x + .20) / .24) ** 2) + .085 * math.exp(-((x - .42) / .20) ** 2) + .115 * math.exp(-((x - .90) / .075) ** 2)) for x in xs]
    U, V = np.meshgrid(range(30), np.linspace(-1, 1, 14)); PX = xs[U]; PZ = np.array(prof)[U] - .24 * np.abs(V) ** 3; K.sheet(np.stack([PX, y + V * .33, PZ], -1), bl, sub=1)
    if LATE:  # they have turned to the light, one hand on the edge
        K.tube([(-.30, y - .30, .62), (-.12, y - .36, .56), (.02, y - .38, .44)], .030, bl, 8, taper=.7)
    G.lamp((.15, 4.02, .86), 52 if not LATE else 34, (1, .60, .27), .035)
    if LATE: G.area((2.6, 4.2, 2.2), (0, 2.6, 1.0), 70, (1, .80, .60), .5, 1.0)
    # on this side: a stool with a candle, a cup, books on the floor, a coat over a chair's back
    R.stool((1.72, 1.35, 0), .47, 20); R.candle((1.70, 1.32, .47), .16 if not LATE else .035, .020, "wall", True, .042); K.cup((1.84, 1.42, .475), rot=1.2)
    if LATE: K.bowl((1.62, 1.48, .475), .07)
    for i in range(6 if not LATE else 9): R.book((-1.62 + .02 * (i % 3), 1.45 + .012 * (i % 2), .0 + i * .042), .040, .17, .25, R.LEATHER[i % 9], rot=(-14, 8, 20, -4, 12, -22, 6, 15, -8)[i], flat=True)
    R.tome((-1.60, 1.47, .255 if not LATE else .382), 12, .8, True, 6); R.stool((-2.35, 1.9, 0), .45, 10)
    K.lathe([(0, .008), (.11, .008), (.16, .09), (.172, .092), (.166, .098), (.155, .092), (.105, .018), (0, .018)], K.iron("tin", "#5b5a56", "#6b5138", .45), (2.35, 1.75, 0), n=44)
    R.cloak((-2.75, 4.38, 1.85), .54, 1.18, "#2f2a29", "b", 7); R.herbs((-1.9, 2.0, 2.2), 13, .27, 1, "#4b5236"); R.herbs((-1.62, 2.05, 2.2), 13, .27, 2, "#5c5a34"); R.herbs((2.2, 2.0, 2.2), 13, .27, 4, "#59502f")
    G.flames(3.4 if not LATE else 1.8); G.hide(G.lamp((0, -.6, 1.9), 4, (.8, .75, .9), .5)); G.area((-3.2, .4, 2.3), (-1, 2, .5), 8, COLD, .5, .9)
    G.shoot("cot" + ("_late" if LATE else ""), (.05, -1.55, 1.34), (.05, 2.6, 1.06), 72, exposure=.75)
main()
