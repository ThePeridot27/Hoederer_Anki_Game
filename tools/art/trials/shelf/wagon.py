"""The book wagon: her shelves on wheels. Out of the back one sees the road already travelled."""
import sys, random
import rig as G
from rig import *
LATE = "late" in sys.argv
def main():
    G.start(); K.seed(17); r = random.Random(4)
    C = K.cloth("cover", "#a08e6c", "#5f4e37", through=.40, seams=6); W = K.wood("wag", "#1c120b", "#4a301d", "#7b5a3a", along=1, rough=.7); Wx = K.wood("wagx", "#1c120b", "#4a301d", "#7b5a3a", along=0, rough=.7); Wz = K.wood("wagz", "#1c120b", "#4a301d", "#7b5a3a", along=2, rough=.7)
    y0, y1, hw, side = -1.4, 3.3, 1.16, .95
    a = np.linspace(0, math.pi, 60); prof = np.concatenate([np.stack([np.full(12, hw + .02), np.linspace(.35, side, 12)], -1), np.stack([(hw + .02) * np.cos(a), side + 1.18 * np.sin(a) ** .9], -1), np.stack([np.full(12, -hw - .02), np.linspace(side, .35, 12)], -1)])
    ys = np.linspace(y0, y1, 70); P = np.zeros((70, len(prof), 3)); P[..., 0], P[..., 2], P[..., 1] = prof[:, 0], prof[:, 1], ys[:, None]
    P[..., 2] -= .045 * np.sin((ys[:, None] - y0) / 1.175 * math.pi) ** 2 * K.smooth(1.0, 1.9, prof[:, 1]); P[..., 0] += .02 * K.fbm(P[..., 1] * 2, P[..., 2] * 2, 4, 3)
    K.sheet(P, C, sub=1)
    for y in np.arange(y0, y1 + .01, 1.175): K.tube([((hw - .02) * math.cos(t), y, side + 1.13 * math.sin(t) ** .9) for t in np.linspace(0, math.pi, 26)], .020, W, 10)
    # the cover drawn together at the back, so that a round opening is left
    n = 90; t = np.linspace(0, 2 * math.pi, n); A, S = np.meshgrid(t, np.linspace(0, 1, 16))
    ox, oz = .80 * np.cos(A), 1.30 + .66 * np.sin(A); ex = np.clip(1.55 * np.cos(A), -hw, hw); ez = np.clip(1.30 + 1.2 * np.sin(A), .3, 2.2)
    K.sheet(np.stack([ox + (ex - ox) * S, y1 + .02 + .05 * np.sin(A * 22) * (1 - S) - .06 * S, oz + (ez - oz) * S], -1), C, sub=1)
    K.tube([(.80 * math.cos(q), y1 + .02, 1.30 + .66 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 50)], .010, K.plain("hemp", "#8a7448", .95), 6)
    for i in range(12): x = -hw + .1 + i * (2 * hw - .1) / 11.5; K.plank((x, y0, .35), (x, y1 + .1, .35), .19, .035, mat=W)
    K.plank((-hw, y1 + .05, .56), (hw, y1 + .05, .56), .34, .035, up=(0, 1, 0), mat=Wx)
    # shelves on both sides, with a bar across each so nothing falls out on the road
    for s, side_ in ((-1, "l"), (1, "r")):
        to = R.shelf((s * (hw - .03), 1.15, .36), 3.7, (.10, .48, .84), .27, side_, posts=True, h=1.12)
        for j, z in enumerate((.10, .48, .84)):
            for k, u in enumerate((-1.80, -.9, 0, .92)):
                (R.books)(to, u + .03, u + (.84 if (j + k) % 3 else .50), z, 10 * j + k + (50 if s > 0 else 0), (.17, .27), .04, face=90 if s < 0 else -90)
                if not (j + k) % 3:
                    for q in range(3): (R.bottle if q % 2 else R.crock)(to(u + .60 + .10 * q, .12, z), .034, .15)
            K.tube([to(-1.84, .285, z + .10), to(1.84, .285, z + .10)], .006, K.plain("hemp", "#8a7448", .95), 6)
    # what one sits by: a chest with a lamp and an open book
    K.crate((-.62, 1.28, .37), (.50, .40, .34), 8); R.tome((-.62, 1.24, .725), 16, .85, True, 4, "#43201b"); K.crate((.62, 1.72, .37), (.46, .40, .30), -12); R.candle((.55, 1.70, .685), .07, .018, "wall", True, .036); K.cup((.72, 1.66, .685), rot=.4)
    for i in range(6): R.book((.34 + .02 * (i % 2), .98 + .015 * i, .375 + i * .038), .036, .15, .22, R.LEATHER[i], rot=-20 + 9 * i, flat=True)
    K.sack((-.45, 2.35, .37), (.24, .20, .26)); K.lantern((.05, 1.55, 1.52), 1.2, "tent", hook=.36, tilt=(0, 5, 0))
    R.herbs((-.42, 2.2, 1.98), 12, .24, 6, "#5c5a34"); R.herbs((.40, 2.35, 1.98), 12, .24, 7, "#4b5236")
    # the road behind: two ruts and hoofprints in snow, firs on either side, hills
    way = lambda y: 1.9 * np.sin(np.clip(y - 6, 0, None) / 15.0) * K.smooth(6, 22, y)
    T, Y = np.meshgrid(np.linspace(-1, 1, 520), 3.6 + 170 * np.linspace(0, 1, 640) ** 2.1); X = T * (3.2 + Y * .95)
    d = X - way(Y); Z = -.95 + .012 * Y + .10 * K.fbm(X * .5, Y * .35, 4, 8) + 1.1 * K.smooth(2.6, 12, np.abs(d)) * (1 + .4 * K.fbm(X * .1, Y * .06, 3, 5)) + .05 * np.clip(np.abs(X) - 12, 0, None)
    rut = np.exp(-((np.abs(d) - .72) / .10) ** 2); mid = np.exp(-(d / .34) ** 2) * (K.fbm(X * 3.2, Y * 2.2, 3, 6) > .05); Z -= .10 * rut + .045 * mid
    dirt = np.clip(.55 * rut + .30 * mid, 0, 1)[..., None]
    K.mesh("road", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(520, 640), K.snowy("snow"), (K.SNOW * (1 - dirt) + np.array(K.hexc("#4a4034")) * dirt).reshape(-1, 3))
    c = 0
    while c < 230:
        y = 8 + 150 * r.random() ** 1.6; x = r.uniform(-1, 1) * (y * .8 + 6)
        if abs(x - float(way(np.array(y)))) < 3.0 + .03 * y or (LATE and y < 60 and x > 0 and r.random() < .8): continue
        K.plant((3 + c % 5, (9.0, 12.0, 14.0, 10.0, 15.0)[c % 5], .45), (x, y, -.95 + .012 * y + (1.0 if abs(x) > 8 else .4) - .3), r.uniform(0, 6.28), r.uniform(.7, 1.1)); c += 1
    from houses import mountain
    mountain(9 if not LATE else 4, -700, 700, 260, 1100, 300, group="far")
    G.flames(2.2)
    if LATE: G.sun((-.55, .8, .16), 3.4, (1, .55, .28), 1.2); sky = (.42, .26, .24)
    else: G.sun((.6, .7, .5), .9, MOON, 1.2); sky = (.055, .085, .17)
    G.lamp((0, -.6, 1.6), 5, WARM, .3)
    G.shoot("wagon" + ("_late" if LATE else ""), (0, -.75, 1.36), (0, 3.2, 1.16), 72, world=sky, exposure=.7)
main()
