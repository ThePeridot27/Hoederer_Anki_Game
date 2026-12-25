"""A kitchen in the Row, lent for the night: two maps side by side under one lamp, and room on the bench."""
import math

import numpy as np

import kit as K
import rooms as R
from kit import beam, block, cup, iron, lantern, lathe, plain, plank, tube, wood

CAM = {"at": (.05, -.10, 1.38), "yaw": 0.0, "fov": 76.0, "horizon": .56}
SIZE = (2240, 1052)
FACING = 214.0
INDOORS = True
FIRE = (1.72, 4.02, .26)
FLAME = .52
ORDER = ["sky", "glowW", "moon", "fire1", "fire2", "fire3", "tent", "wall"]
SUNS = {"glowW": (238, 20), "moon": (220, 30)}
X0, X1, Y0, Y1, H = -2.35, 2.35, -1.2, 4.25, 2.22
LIME = ("#6a6152", "#94866f", "#ab9d85")
OWNED = ("#a5645a", "#7a5a3c", "#a8904a", "#5c7a54")  # pink for one house, brown for the Crown, yellow for some bank, green


def survey(n=260, m=180):
    """Printed, coloured by who owns what."""
    U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m))
    a, b = K.fbm(U * 1.4, V * 1.4, 4, 21), K.fbm(U * 1.4 + 7, V * 1.4, 4, 22)
    tongue = K.smooth(.20, .10, np.abs(U + .1 - .35 * V - .10 * np.sin(V * 4)) - .10 * (V > .2)) * (V > -.8)
    col = np.ones((m, n, 3)) * np.array(K.hexc("#c4b898"))
    for k, c in ((a > .10, OWNED[1]), (b > .16, OWNED[2]), ((a < -.12) & (b < .05), OWNED[3]), (tongue > .5, OWNED[0])):
        col = np.where(k[..., None], col * .42 + np.array(K.hexc(c)) * .62, col)
    lines = np.zeros_like(U)
    for f in (a * 9, b * 7): lines = np.maximum(lines, K.smooth(.10, .02, np.abs(f - np.round(f))) * .34)
    ink = np.maximum(lines, .8 * (np.maximum(np.abs(U) / .95, np.abs(V) / .93) > .985) * (np.maximum(np.abs(U) / .95, np.abs(V) / .93) < 1.0))
    ink = np.maximum(ink, .75 * (np.abs(U - .72) < .16) * (np.abs(V + .74) < .12) * (np.sin(V * 120) > .1))
    out = np.maximum(np.abs(U) / .95, np.abs(V) / .93) > 1.0
    col = np.where(out[..., None], np.array(K.hexc("#c4b898")), col) * (1 - ink[..., None] * .8)
    return U, V, col * (1 + .10 * K.fbm(U * 2, V * 2, 5, 23)[..., None])


def lay(at, w, h, rot, U, V, col, curl, sd, ragged=0.0):
    n, m = U.shape[1], U.shape[0]
    Z = curl * (np.abs(U) ** 4 + .4 * np.abs(V) ** 5) + .004 * K.fbm(U * 1.6, V * 1.6, 3, sd) + .004
    r = 1 + ragged * (K.fbm(np.arctan2(V, U) * 1.6, np.hypot(U, V), 3, sd + 3) - .1) if ragged else 1
    o = K.mesh("sheet", np.stack([U * w / 2 * r, V * h / 2 * r, Z], -1).reshape(-1, 3), K.grid_faces(n, m), K.painted("paper", .85, grain=80, bump=.08), np.clip(col, 0, 1).reshape(-1, 3))
    return K.turn([o], at, (0, 0, rot))


def table():
    x, y, h = -.28, 2.28, .74
    R.table((x, y, 0), 2.25, .92, h, 0, 4, trestle=False, top=wood("scrubbed", "#4a3a28", "#8a7253", "#b39a74", along=2, wear=.8))
    t = h + .004
    lay((x + .46, y - .02, t), .92, .66, -4, *survey(), .010, 5)
    n, m = 240, 170
    U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m))
    ink = np.clip(R.chart(U * .95, V * .95), 0, 1)
    for i in range(9): ink = np.maximum(ink, .8 * (np.abs(V - (-.7 + i * .17) - .05 * math.sin(i * 3)) < .020) * (np.abs(U - (.5 * math.sin(i * 2.4))) < .10 + .03 * (i % 3)) * (np.sin(U * 130) > -.2))
    hide = np.array(K.hexc("#8a6c44")) * (1 + .30 * K.fbm(U * 1.4, V * 1.4, 5, 31)[..., None]) * (1 - .40 * K.smooth(.7, 1.0, np.maximum(np.abs(U), np.abs(V)))[..., None])
    lay((x - .48, y - .01, t), .86, .66, 6, U, V, hide * (1 - ink[..., None] * .78), .022, 6, .06)
    lathe([(0, 0), (.040, 0), (.043, .004), (.043, .026), (.045, .028), (.045, .036), (.040, .040), (0, .041)], iron("tinbox", "#7a776e", "#5a4a36", .38), (x - .84, y - .26, t + .014), n=36)  # a tin, on the corner that won't lie flat
    cup((x + .02, y + .33, t), rot=.8)
    cup((x - .14, y + .36, t), rot=2.2)
    tube([(x + .12, y - .30, t + .012), (x + .29, y - .33, t + .012)], .0036, plain("pencil", "#8a6a2c", .6), 6)
    K.bowl((x + 1.00, y + .26, t))
    # the lamp over it, on its hook
    lathe([(.005, 0), (.060, -.05), (.17, -.115), (.176, -.120), (.168, -.118), (.055, -.055), (.005, -.012)], iron("shade", "#3a4640", "#4a2c1a", .5), (x + .02, y + .10, 1.76), n=48)
    from sick import oil
    oil(x + .02, y + .10, 1.485, "tent", .95)
    for s in (-1, 1): tube([(x + .02 + s * .062, y + .10, 1.50), (x + .02 + s * .085, y + .10, 1.62), (x + .02 + s * .05, y + .10, 1.735)], .003, iron(), 5)
    tube([(x + .02, y + .10, 1.755), (x + .02, y + .10, 2.12)], .004, iron(), 5)
    R.bench((x + .02, y + .80, 0), 1.9, 0, .45)
    R.bench((x - .05, y - .86, 0), 1.75, 1.5, .45)


def hearth():
    """A range set into the old fireplace; the fire is behind its bars."""
    x, y = FIRE[0], FIRE[1]
    I = plain("range", "#161413", .42, .5, vary=.4, scale=9, bump=.2, dist=.003)
    st = plain("lintel", "#5b5146", .95, vary=.4, scale=5, bump=.6)
    beam((x - .78, Y1 - .16, 1.46), (x + .66, Y1 - .16, 1.46), .30, .24, R.OAK())
    for s in (-.72, .60): beam((x + s, Y1 - .16, 0), (x + s, Y1 - .16, 1.36), .20, .30, st)
    for a, b, z0, z1 in ((-.62, -.24, 0, .86), (.22, .50, 0, .86)): K.mesh("range", R._box(x + (a + b) / 2, y + .06, (z0 + z1) / 2, b - a, .40, z1 - z0), R.BOXF, I, soft=False)
    K.mesh("range", R._box(x - .06, y + .06, .875, 1.16, .44, .035), R.BOXF, I, soft=False)
    K.mesh("range", R._box(x, y + .06, .10, .46, .40, .20), R.BOXF, I, soft=False)
    K.mesh("rear", R._box(x, y + .235, .55, .46, .02, .70), R.BOXF, plain("sooted", "#14100e", .95, vary=.3), soft=False)
    for z in (.30, .40, .50): tube([(x - .24, y - .14, z), (x + .22, y - .14, z)], .009, I, 6)
    for i in range(22): K.lump((x + K.R.uniform(-.19, .18), y + K.R.uniform(-.06, .14), .26 + K.R.uniform(0, .10)), (.045, .04, .035), plain("emb", "#3a1408", .9, vary=.8, scale=30, bump=.3), .2, sub=3, group="embers")
    from yard import kettle
    kettle((x + .34, y + .02, .895), .82)
    R.crock((x - .42, y + .04, .893), .085, .14, "#3a4148", True)
    plank((x - .86, Y1 - .20, 1.62), (x + .74, Y1 - .20, 1.62), .26, .035, mat=R.OAK())
    for i, u in enumerate((-.66, -.44, .12, .48)): R.crock((x + u, Y1 - .20, 1.64), .050 + .008 * (i % 2), .11 + .03 * (i % 3), ("#7c6d57", "#3a4148", "#6b5a48", "#51463a")[i], i != 2)
    # stockings on a string; somebody has washed
    K.rope((x - .70, Y1 - .34, 1.52), (x + .62, Y1 - .34, 1.52), .004, .05)
    for u, c in ((-.42, "#5d5a50"), (-.30, "#5d5a50"), (.05, "#5d3a2c")): tube([(x + u, Y1 - .34, 1.49), (x + u, Y1 - .345, 1.24), (x + u - .03, Y1 - .38, 1.18), (x + u - .09, Y1 - .40, 1.17)], .030, K.cloth("wool" + c, c, "#2c211a", through=0), 10, taper=.75)


def dresser():
    """Their plates are still on it."""
    x = -1.28
    m = R.OAK()
    K.mesh("dresser", R._box(x, Y1 - .24, .42, 1.30, .42, .84), R.BOXF, m, soft=False)
    plank((x - .69, Y1 - .25, .86), (x + .69, Y1 - .25, .86), .48, .04, mat=m)
    for u in (-.32, .32):
        K.mesh("door", R._box(x + u, Y1 - .455, .40, .56, .02, .66), R.BOXF, R.BOARD(), soft=False)
        lathe([(0, 0), (.018, 0), (.014, .02), (0, .03)], iron(), (x + u * .35, Y1 - .468, .46), n=12, tilt=(90, 0, 0))
    to = R.shelf((x, Y1 - .01, .88), 1.30, (.40, .78), .19, "b", True, 1.10)
    china = plain("china", "#9a978c", .25, vary=.12, scale=6, bump=.03)
    for z, n, r_ in ((.40, 6, .098), (.78, 6, .090), (.02, 3, .10)):
        for i in range(n):
            if (z, i) in ((.40, 4), (.78, 1), (.78, 5)): continue  # and some are gone
            cx, cy, cz = to(-.54 + i * 1.08 / 5, .055, z + r_ + .004)
            with K.made() as it: lathe([(0, 0), (r_ * .62, .001), (r_ * .70, .010), (r_, .022), (r_ * .985, .025), (r_ * .68, .014), (0, .006)], china, n=40)
            K.turn(it, (cx, cy + .02, cz), (78, 0, 0))
    for i in range(4): tube([(x - .42 + .20 * i, Y1 - .20, 1.255), (x - .42 + .20 * i, Y1 - .20, 1.235)], .004, iron(), 5); cup((x - .42 + .20 * i, Y1 - .20, 1.150), rot=i * 1.2)


def room():
    R.shell(X0, X1, Y0, Y1, H + .1, 561, left=((2.35 - Y0, 3.05 - Y0, .98, 1.72),), step=.0125, tones=LIME, floor="flags", course=(.12, .21), wide=(.18, .44), rough=.008, joint=.007, relief=.36, wash=("#b4a88e", .95))
    R.behind(X0, X1, Y0 - .3, H)
    R.window("l", 2.70, .98, 1.72, .70, .46, 1, None, x=X0, splay=.05)
    R.joists(X0, X1, Y0, Y1, H, 8, .14)
    # a bed-warmer, a clock that has stopped, a coat that was left
    beam((X1 - .02, 2.35, 1.72), (X1 - .02, 3.15, 1.72), .10, .03, R.OAK())
    R.cloak((X1 - .04, 2.62, 1.72), .48, 1.12, "#3a3f36", "r", 21)
    lantern((X1 - .16, 3.02, 1.44), 1.05, "wall", hook=.20)
    R.straw(X0 + .2, X1 - .3, .8, 1.6, 40, .012, 3)
    lathe([(0, 0), (.15, 0), (.17, .01), (.17, .30), (.16, .31), (.15, .30), (.145, .02), (0, .02)], wood("pail", "#22170e", "#4a3421", "#74573a", along=2), (X0 + .42, 1.62, 0), n=36)


def build(deep=False, variant=""):
    K.seed(89)
    room()
    hearth()
    dresser()
    table()
    x, y, z = FIRE
    K.LIGHTS["fire"] = [(x - .08, y - .22, .44), (x + .10, y - .24, .42), (x, y - .20, .56)]


assert block
