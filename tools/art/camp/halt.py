"""A night's halt on the march: the same fire, the same canvas, black pines all round."""
import math

import numpy as np

import kit as K
import yard
from kit import crate, fbm, lantern, log, lump, mesh, plain, plank, plant, smooth, tube, wood
from yard import FIRE  # noqa: F401  (shoot.py reads it)

CROPS = dict(yard.CROPS, out=(.795, .430, .885, .620))

CAM = yard.CAM
SIZE = yard.SIZE
FACING = 205.0
ORDER = ["sky", "glowE", "glowW", "sunE", "sunN", "sunW", "moon", "fire1", "fire2", "fire3", "tent", "post", "wall"]


def rise(X, Y):
    """The forest floor beyond the clearing."""
    return (.35 * smooth(12, 26, Y) + 21 * smooth(34, 190, Y) + 9 * smooth(11, 60, np.abs(X + 1)) * smooth(6, 40, Y)
            + (.30 * fbm(X * .16, Y * .16, 4, 91) + 1.6 * fbm(X * .035, Y * .035, 3, 92)) * smooth(15, 30, Y))


def ground(deep=False):
    g = K.Ground(-10.5, 11.0, 2.7, 17.0, step=.0125, sd=61, swell=.10)
    g.Z += (.22 * smooth(3.4, 7.5, np.abs(g.X)) * (1 + .5 * fbm(g.X * .5, g.Y * .5, 3, 63)) + .18 * smooth(12.5, 16.5, g.Y)).astype(np.float32)
    if deep:
        for x, y, r in ((FIRE[0], FIRE[1], 1.5), (4.3, 5.4, 1.5), (-.1, 7.6, 1.0)): g.hollow(x, y, r, r, -.10)
        g.Z += .12
        g.hollow(FIRE[0], FIRE[1], .62, .62, .30)
        return g
    fx, fy = FIRE
    g.path([(-10.4, 8.0), (-7.6, 7.0), (-4.4, 6.5), (-.6, 6.7)], .60, .11, .45)  # where they came in
    g.rut([(-10.4, 7.7), (-7.6, 6.75), (-3.8, 6.0), (.8, 5.2), (3.6, 5.2)], deep=.055)
    g.path([(1.4, 9.4), (.4, 12.2), (-.2, 16.9)], .46, .09, .35)  # and where they look out
    g.path([(fx + 1.0, fy + .5), (4.0, 8.4), (4.7, 8.0)], .36, .08, .35)
    g.path([(-2.4, 7.9), (-.9, 7.4), (.6, 7.3)], .45, .08, .5)
    for a, b, c in ((fx, fy, 2.0), (-2.4, 7.7, .8)):
        k = smooth(c * 1.15, c * .55, np.hypot(g.X - a, g.Y - b) * (1 + .25 * fbm(g.X * .9, g.Y * .9, 3, 71)))
        g.worn = np.maximum(g.worn, k.astype(np.float32))
        g.dirt = np.maximum(g.dirt, (k * .5).astype(np.float32))
        g.Z -= (.07 * k).astype(np.float32)
    g.milling(fx, fy, 2.1, 74, .05)
    g.milling(-2.3, 7.7, .8, 24, .04)
    for off in (-.3, -.1, .12, .3): g.walk([(-10.4, 8.0 + off), (-7.6, 7.0 + off), (-4.4, 6.5 + off), (-.6, 6.7 + off)], deep=.07)
    for off in (-.18, .1): g.walk([(1.4 + off, 9.4), (.4 + off, 12.2), (-.2 + off, 16.9)], deep=.08)
    g.walk([(.2, 2.6), (.4, 4.0), (1.0, 5.8)], deep=.10)
    g.walk([(-1.6, 2.6), (-1.3, 4.6), (-1.9, 6.6)], deep=.11)
    g.walk([(3.4, 2.7), (2.8, 4.2), (2.4, 5.6)], deep=.11)
    g.walk([(-5.0, 11.6), (-3.0, 12.2), (-.6, 12.6)], deep=.13)
    g.thaw(fx, fy, .62, 1.25, floor=-.13)
    return g


def woods(variant="", side=1, sd=14, near=((5.30, 8.45, .19, .012), (-6.95, 6.2, .23, -.015)), lamp=True):
    """side: -1 for the same clearing seen the other way about; near: trunks close by, bare to above one's head."""
    kinds = [(3, 13.0, .34), (4, 15.0, .28), (6, 11.0, .40), (8, 17.0, .30), (9, 8.0, .45)]
    # the floor
    ys = np.concatenate([np.linspace(5, 60, 400), np.linspace(60.5, 230, 190)])
    T, Y = np.meshgrid(np.linspace(-1.25, 1.25, 620), ys)
    X = T * (Y + 8)
    level = .22 * smooth(3.4, 7.5, np.abs(X)) * (1 + .5 * fbm(X * .5, Y * .5, 3, 63)) + .18 * smooth(12.5, 16.5, Y) + .10 * fbm(X * .45, Y * .45, 3, 61)
    inside = smooth(-10.9, -10.2, X) * smooth(11.4, 10.7, X) * smooth(17.4, 16.6, Y)
    Z = rise(X, Y) + level - .45 * inside + .02 * (1 - inside)
    d = np.clip(.30 * smooth(.1, .5, fbm(X * .9, Y * .9, 4, 93)) * smooth(17, 24, Y), 0, 1)[..., None]
    mesh("floor", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(X.shape[1], X.shape[0]), K.snowy("snow"), (K.SNOW * (1 - d) + np.array(K.hexc("#3a3328")) * d).reshape(-1, 3))
    # those that stand round the clearing are placed, the rest grow as they like
    for k, x, y, s in ((3, -8.6, 13.0, 1.0), (1, -6.0, 15.6, 1.05), (0, -10.6, 9.6, 1.0), (2, -4.6, 18.6, 1.1), (4, -4.9, 13.6, .8), (0, 5.6, 14.6, 1.0), (3, 8.4, 12.6, 1.0), (1, 10.6, 9.4, 1.0), (4, 7.2, 15.4, .75), (2, 5.0, 19.6, 1.0),
                       (1, -12.5, 14.5, 1.1), (0, 12.2, 14.4, 1.1), (3, -4.4, 24.0, 1.0)):
        plant(kinds[(k + (side < 0)) % 5], (x * side, y, float(rise(np.array(x * side), np.array(y))) - .05), K.R.uniform(0, 6.28), s)
    rg = np.random.default_rng(sd)
    n = 0
    while n < 330:
        y = float(20 + 175 * rg.random() ** 1.35)
        x = float(rg.uniform(-1.02, 1.02) * (y + 7))
        way = abs(x - (-.2 - 3.2 * math.sin((y - 17) / 17.0))) if y < 80 else 99
        if way < 3.2 + .085 * y or fbm(np.array([x * .03]), np.array([y * .03]), 3, 95)[0] < -.22: continue
        plant(kinds[int(rg.integers(5))], (x, y, float(rise(np.array(x), np.array(y))) - .1), rg.uniform(0, 6.28), rg.uniform(.75, 1.2))
        n += 1
    for x, y, r_, lean in near:
        log((x, y, -.3), (x + lean * 9, y, 9.5), r_, bark="#3a2f26", cut=False, root=.3 + float(K.THE_GROUND.field(np.array([[x]]), np.array([[y]]))[0, 0]) if K.THE_GROUND else None)
        if K.THE_GROUND: K.heaped(x, y, r_, K.THE_GROUND.field, sd=int(abs(x) * 10))
        for i in range(15):
            a, z = K.R.uniform(0, 6.283), 1.5 + i * .32 + K.R.uniform(-.1, .1)
            L = K.R.uniform(.18, .75)
            tube([(x + r_ * .8 * math.cos(a), y + r_ * .8 * math.sin(a), z), (x + (r_ + L * .5) * math.cos(a), y + (r_ + L * .5) * math.sin(a), z - .05), (x + (r_ + L) * math.cos(a + .1), y + (r_ + L) * math.sin(a + .1), z - .16 * L)], .014, wood("twig", "#1d1712", "#362c23", "#57493a", along=2), 6, taper=.2)
    if not lamp: return
    if variant != "out1":  # the pair's lantern: gone with them when they are on the road
        lantern((4.96, 8.18, 1.50), 1.40, "post", hook=.16)
    tube([(5.14, 8.34, 1.96), (4.98, 8.20, 2.00), (4.96, 8.18, 1.94)], .007, K.iron(), 6)


def baggage():
    """What twenty-six people carry, put down for a night."""
    from kit import cloth, sack
    for i, (x, y, r_) in enumerate(((-1.25, 10.3, .3), (-.75, 10.55, 1.1), (2.95, 9.7, .2), (3.35, 9.45, 2.0), (-3.2, 9.9, .8))): sack((x, y, 0), (.21, .17, .23), r_, col="#6f5f46")
    for i, (x, y, a) in enumerate(((-1.55, 9.75, 20), (3.7, 10.2, 70), (-.35, 10.15, 140))):  # blankets rolled and strapped
        with K.made() as it:
            K.lathe([(0, -.26), (.075, -.26), (.088, -.23), (.090, 0), (.088, .23), (.075, .26), (0, .26)], cloth("wool" + str(i), ("#5d3a2c", "#4a4a3c", "#3d3f46")[i], "#2c211a", through=0), n=26, wob=.06)
            for z in (-.14, .14): K.lathe([(.091, z - .012), (.096, z - .010), (.096, z + .010), (.091, z + .012)], plain("strap", "#2a1c12", .6), n=26)
        K.turn(it, (x, y, .10), (90, 0, a))
    crate((-3.35, 5.55, 0), (.56, .40, .34), .2)
    # spears leant against a tree
    m = wood("haft", "#4a3018", "#85602f", "#b48c50", along=2)
    for i in range(5): tube([(4.45 + i * .13, 13.1, .1), (4.62 + i * .10, 14.0, 2.2)], .015, m, 8)


def build(deep=False, variant=""):
    K.seed(51)
    g = ground(deep)
    g.build(lod=[(0, 1), (5.2, 2), (9.5, 3)])
    K.THE_GROUND = g
    yard.stores(shelves=False)
    yard.fire(variant)
    yard.seats(deep, variant)
    K.seed(52)
    yard.loaded()
    yard.block_and_axe(deep)
    K.seed(53)
    baggage()
    near = [o for o in K.SCENE.objects if o.type == "MESH" and o.name.split(".")[0] not in ("ground", "split")]
    yard.snow_on(near, g, deep, (-7.2, 8.4, 4.2, 14.8))
    if variant.startswith("kit_"): yard.bought(variant[4:])
    woods(variant)

