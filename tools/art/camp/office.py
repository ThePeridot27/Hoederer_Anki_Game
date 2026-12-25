"""The factor's office: a stove, a desk, ten years of account books, and a door that has to stand open."""
import math

import numpy as np

import kit as K
import rooms as R
from kit import beam, block, crate, cup, iron, lathe, plain, plank, sack, tube, wood
from sick import oil

CAM = {"at": (.0, -.45, 1.50), "yaw": 3.0, "fov": 80.0, "horizon": .51}
SIZE = (2240, 1052)
FACING = 196.0
INDOORS = True
FIRE = (-1.62, 3.62, .30)
FLAME = .30
ORDER = ["sky", "glowW", "sunN", "moon", "fire1", "fire2", "fire3", "tent", "wall"]
SUNS = {"glowW": (236, 20), "sunN": (204, 20), "moon": (206, 28)}
X0, X1, Y0, Y1, H = -2.75, 2.75, -1.3, 4.55, 2.50
LIME = ("#6a6252", "#93866f", "#a99c84")


def stove():
    """Cast iron, round, its little door open."""
    I = plain("castiron", "#191716", .48, .55, vary=.45, scale=9, bump=.25, dist=.003)
    x, y = FIRE[0], FIRE[1] + .06
    lathe([(0, .10), (.23, .10), (.25, .13), (.245, .20), (.27, .24), (.275, .62), (.25, .68), (.285, .71), (.285, .735), (.20, .75), (.12, .80), (.105, .82), (0, .82)], I, (x, y, 0), n=52)
    for a in (.6, 2.5, 4.4): tube([(x + .20 * math.cos(a), y + .20 * math.sin(a), .13), (x + .27 * math.cos(a), y + .27 * math.sin(a), .04), (x + .29 * math.cos(a), y + .29 * math.sin(a), 0)], .022, I, 8)
    tube([(x, y, .80), (x, y, 1.62), (x + .02, y + .10, 1.76), (x + .02, y + .80, 1.86)], .068, plain("pipe", "#211d1a", .62, .4, vary=.5, scale=6, bump=.2, dist=.003), 20)
    for z in (.98, 1.40): lathe([(.069, 0), (.076, .005), (.076, .02), (.069, .025)], I, (x, y, z), n=24)
    # the mouth: a dark hole with a glow in it, a plate folded back
    mx, my = x + .04, y - .262
    K.mesh("mouth", [(mx - .095, my - .012, .30), (mx + .095, my - .012, .30), (mx + .095, my - .012, .50), (mx - .095, my - .012, .50)], [(0, 1, 2, 3)], plain("glow", "#5a1c08", .9, vary=.6, scale=30, bump=0), soft=False, group="embers")
    plank((mx + .11, my - .03, .30), (mx + .11, my - .03, .50), .02, .20, mat=I)
    for i in range(6): lathe([(0, 0), (.011, 0), (.008, .008), (0, .010)], I, (x + .27 * math.cos(-2.3 + i * .32), y + .27 * math.sin(-2.3 + i * .32), .655), n=8, tilt=(90, 0, 0))
    R.crock((x - .02, y - .02, .82), .075, .13, "#3a4148", True)
    # what it burns: ore dust pressed in bricks, a scuttle, a shovel
    lathe([(0, 0), (.13, 0), (.17, .26), (.175, .265), (.165, .262), (.125, .02), (0, .02)], iron("tin", "#5b5a56", "#6b5138", .45), (x + .62, y + .18, 0), n=34)
    for i in range(9): K.lump((x + .62 + K.R.uniform(-.08, .08), y + .18 + K.R.uniform(-.08, .08), .21 + K.R.uniform(0, .05)), (.045, .04, .035), plain("coal", "#0c0b0b", .4, vary=.3, scale=20, bump=.3), .2, sub=3)


def open_door():
    """Outside: the yard, white. The iron that holds the door says ONE HUNDREDWEIGHT."""
    w, h, c = 1.02, 2.04, 1.38
    m, I = R.OAK(), iron()
    for s in (-1, 1): beam((c + s * (w / 2 + .07), Y1 - .02, 0), (c + s * (w / 2 + .07), Y1 - .02, h + .08), .15, .30, m)
    beam((c - w / 2 - .18, Y1 - .02, h + .12), (c + w / 2 + .18, Y1 - .02, h + .12), .17, .32, m)
    beam((c - w / 2, Y1 + .02, .03), (c + w / 2, Y1 + .02, .03), .34, .06, m)  # the sill
    q = lambda v, z, d=0.0: (c + w / 2 - .02 + d, Y1 - .10 - v, z)  # noqa: E731  opened inwards against the wall on the right
    for k in range(5): plank(q((k + .5) * w / 5, .04), q((k + .5) * w / 5, h - .03), w / 5 - .006, .045, up=(1, 0, 0), mat=wood("green", "#1c2a26", "#2f463f", "#5c6f60", along=2, wear=.7))
    for z in (.42, 1.62): plank(q(.03, z, -.03), q(w - .10, z, -.03), .07, .012, up=(1, 0, 0), mat=I)
    lathe([(0, 0), (.024, 0), (.018, .02), (.026, .045), (0, .06)], I, q(w - .10, 1.02, -.03), n=14, tilt=(0, -90, 0))
    # the hundredweight
    W = iron("weight", "#2d2b29", "#6a4024", .7)
    wx, wy = c + w / 2 - .22, Y1 - 1.24
    lathe([(0, 0), (.140, 0), (.150, .012), (.150, .20), (.140, .225), (.075, .25), (.045, .26), (0, .262)], W, (wx, wy, 0), n=44)
    tube([(wx - .055, wy, .255), (wx - .055, wy, .325), (wx - .03, wy, .36), (wx + .03, wy, .36), (wx + .055, wy, .325), (wx + .055, wy, .255)], .014, W, 10)
    lathe([(.150, 0), (.1545, .004), (.1545, .030), (.150, .034)], W, (wx, wy, .095), n=44)
    # snow has come in over the sill
    U, V = np.meshgrid(np.linspace(-1, 1, 70), np.linspace(0, 1, 60))
    X, Y = c + U * (w / 2 - .02), Y1 + .15 - V * .95
    Z = .035 * np.clip(1 - V * (1.0 + .5 * K.fbm(U * 2, V * 2, 3, 5)), 0, 1) ** 1.4 + .002 + (Y > Y1 - .13) * .055 * K.smooth(Y1 - .14, Y1 - .08, Y)
    keep = Z > .004
    K.mesh("snow", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(70, 60, keep[:-1, :-1]), K.snowy("snow"), np.tile(K.SNOW * .92, (70 * 60, 1)))
    K.OPENINGS.append({"at": (c, Y1 + .30, h / 2 + .06), "into": (0, -1, 0), "w": w, "h": h - .1})


def desk():
    x, y, t = -.02, 2.62, .782
    R.table((x, y, 0), 1.74, .80, .775, 0, 4, trestle=False)
    R.tome((x - .06, y - .12, t), -2, 1.34, True, 88, "#26303b")
    R.quill((x + .28, y - .08, t + .032), 214, 32)
    lathe([(0, 0), (.028, 0), (.032, .012), (.026, .036), (.014, .042), (.015, .050), (.010, .050), (0, .038)], plain("inkpot", "#20242a", .25, vary=.2), (x + .38, y + .08, t), n=24)
    oil(x + .60, y + .16, t, "tent", 1.15)
    cup((x - .44, y - .22, t), rot=2.4)
    for i in range(4): R.book((x - .62 + .01 * i, y + .10, t + .046 * i), .046, .19, .27, ("#26303b", "#3d2519", "#26303b", "#2a302c")[i], rot=88 + 7 * math.sin(i * 2), flat=True)
    for i in range(3): R.paper((x + .60 + .03 * i, y - .20 - .01 * i, t + .001 + .004 * i), .20, .28, -8 + 11 * i, 90 + i, .006, lambda U, V: .7 * (np.sin(V * 50) > .5) * (np.abs(U) < .75) * (np.abs(V) < .8))
    tube([(x + .16, y - .27, t + .005), (x + .31, y - .30, t + .005)], .0038, plain("pencil", "#8a6a2c", .6), 6)
    R.stool((x - .35, y - .95, 0), .45, 10)


def books():
    """Ten years of them, on boards from wall to wall, all of one kind."""
    zs = (.92, 1.30, 1.68, 2.04)
    to = R.shelf((-.28, Y1 - .01, 0), 1.75, zs, .27, "b", True, 2.30)
    r = np.random.default_rng(17)
    for j, z in enumerate(zs[:3]):
        u = -.84
        while u < .80:
            w = r.uniform(.036, .052)
            if j == 2 and u > .35: break
            R.book(to(u + w / 2, .15, z), w, .17, .27 + r.uniform(-.008, .008), ("#26303b", "#2a302c", "#3d2519")[int(r.random() * 2.4)], rot=r.uniform(-1.5, 1.5), lean=float(r.choice((0, 0, 0, 0, 0, 4))))
            u += w + .004
    R.crock(to(.55, .14, 1.68), .06, .14, "#6b5a48", True)
    R.bottle(to(.72, .14, 1.68), .035, .20, "#4a2c12")
    for i in range(4): R.crock(to(-.70 + .20 * i, .15, 2.04), .055, .12 + .02 * (i % 2), ("#7c6d57", "#51463a")[i % 2], True)
    crate(to(-.45, .20, 0), (.60, .36, .44), 0)
    crate(to(.42, .20, 0), (.56, .36, .40), .04)
    K.sack(to(.42, .20, .40), (.20, .16, .22), .4)
    # a map of the workings, and a calendar with its days struck out
    p = R.paper((0, 0, 0), .74, .54, 0, 66, .004, R.chart, "#b8ab8a", 200)
    K.turn(p, (X0 + .03, 2.55, 1.62), (90, 0, 90))


def boards(x1, high=1.16):
    """Painted boards as high as a chair's back, the green of every office there is."""
    m = [wood("paint" + str(i), a, b, c_, along=2, wear=.55, rough=.62) for i, (a, b, c_) in enumerate((("#1f2b26", "#34473c", "#5f7263"), ("#22302a", "#384d41", "#657a69"), ("#1c2823", "#304339", "#586b5c")))]
    def run(at, n, up):
        for k in range(n):
            a = at(k)
            plank((*a, .03), (*a, high), .118, .018, up=up, mat=m[K.R.randrange(3)])
    run(lambda k: (X0 + .06 + k * .122, Y1 - .035), int((x1 - X0 - .06) / .122), (0, 1, 0))
    run(lambda k: (X0 + .035, Y1 - .10 - k * .122), int((Y1 - .2) / .122), (1, 0, 0))
    run(lambda k: (X1 - .035, Y1 - .10 - k * .122), int((Y1 - .2) / .122), (1, 0, 0))
    r = m[0]
    beam((X0, Y1 - .045, high + .02), (x1, Y1 - .045, high + .02), .05, .045, r)
    for x in (X0 + .045, X1 - .045): beam((x, Y1, high + .02), (x, 0, high + .02), .045, .05, r)


def room():
    c, w, h = 1.38, 1.02, 2.04
    R.shell(X0, X1, Y0, Y1, H + .1, 521, back=((c - w / 2 - X0, c + w / 2 - X0, 0, h),), step=.0125, tones=LIME, floor="boards", course=(.12, .21), wide=(.18, .44), rough=.008, joint=.007, relief=.34, wash=("#a19d8b", .92))
    boards(c - w / 2 - .20)
    R.behind(X0, X1, Y0 - .3, H)
    R.joists(X0, X1, Y0, Y1, H, 7, .15)
    for a, b in (((c - 2.3, 0), (c - w / 2, H + 1)), ((c + w / 2, 0), (c + 2.3, H + 1))): K.mesh("outer", [(a[0], Y1 + .34, a[1] - .2), (b[0], Y1 + .34, a[1] - .2), (b[0], Y1 + .34, b[1]), (a[0], Y1 + .34, b[1])], [(0, 1, 2, 3)], plain("inside", "#0a0807", vary=.1, bump=0), soft=False)
    K.mesh("outer", [(c - w, Y1 + .34, h + .02), (c + w, Y1 + .34, h + .02), (c + w, Y1 + .34, H + 1), (c - w, Y1 + .34, H + 1)], [(0, 1, 2, 3)], plain("inside", "#0a0807", vary=.1, bump=0), soft=False)
    plank((X0 + .02, .9, 1.78), (X0 + .02, 1.75, 1.78), .10, .03, up=(0, .01, 1), mat=R.OAK())
    R.cloak((-2.60, 1.30, 1.78), .46, 1.10, "#33383a", "l", 9) if False else None


def yard_():
    """What is seen of it: trodden snow, a wall, the back of the storehouse, a hill."""
    import houses as Hs
    X, Y = np.meshgrid(np.linspace(-9, 14, 300), np.linspace(Y1 + .12, 26, 260))
    Z = -.02 + .06 * K.fbm(X * .8, Y * .8, 4, 31) - .05 * K.smooth(.7, .2, np.abs(X - 1.5 - .1 * (Y - 5)))
    K.mesh("floor", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(300, 260), K.snowy("snow"), (K.SNOW * (1 - .22 * K.smooth(.8, .1, np.abs(X - 1.5 - .1 * (Y - 5)))[..., None])).reshape(-1, 3))
    K.wall((-6, 13.2), (12, 12.4), 2.2, -.1, step=.03, sd=540, dust=.4, tones=Hs.GRANITE)
    Hs.cottage((3.4, 17.5), (8.6, 17.2), .4, 4.6, 2.6, 2.0, 550, .6, ((2.2, .74, .85, 1.66),), (), (), (.8,), .035)
    K.sledge((2.35, 7.6, .02), rot=.5, L=2.2, W=.72, load=lambda: sack((-.3, 0, .30), (.26, .2, .24), .5))
    big = [o for o in K.SCENE.objects if o.name.split(".")[0] in ("wall", "roof") and o.bound_box and min((o.matrix_world @ K.Vector(b)).y for b in o.bound_box) > 9]
    K.settle(big, -6, 12.5, 11, 24, .04, .26, .2, ground=None, steep=1.5, sd=3, thin=.75, floor=.3)
    Hs.mountain(7, y0=120, high=420)


def build(deep=False, variant=""):
    K.seed(83)
    room()
    stove()
    open_door()
    books()
    desk()
    x, y, z = FIRE
    K.LIGHTS["fire"] = [(x + .03, y - .30, .40), (x + .06, y - .33, .36), (x + .04, y - .28, .46)]
    yard_()


assert block
