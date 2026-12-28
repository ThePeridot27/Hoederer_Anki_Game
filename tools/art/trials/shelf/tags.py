"""The tag lines: a hospital tent in winter, a cord for every topic, a paper tag for every card. Red ones first."""
import sys, random
import rig as G
from rig import *
LATE = "late" in sys.argv
def main():
    G.start(); K.seed(21); r = random.Random(8)
    C = K.cloth("tent", "#9a8867", "#5a4a34", through=.42, seams=5, frost=.0)
    n, m = 80, 46  # the tent: a ridge along y, walls that lean
    prof = [(-2.5, 0), (-2.35, 1.25), (-1.9, 1.75), (0, 2.75), (1.9, 1.75), (2.35, 1.25), (2.5, 0)]
    s = np.linspace(0, len(prof) - 1, n); px = np.interp(s, range(len(prof)), [p[0] for p in prof]); pz = np.interp(s, range(len(prof)), [p[1] for p in prof])
    ys = np.linspace(-1.5, 6.2, m)
    P = np.zeros((m, n, 3)); P[..., 0] = px; P[..., 1] = ys[:, None]; P[..., 2] = pz
    sag = .07 * np.sin((ys[:, None] + 1.5) / 7.7 * math.pi * 4) ** 2
    P[..., 2] -= sag * np.interp(pz, (0, 1.2, 2.75), (0, .6, 1.4)); P[..., 0] += .05 * K.fbm(P[..., 1] * .9, P[..., 2] * 1.1, 4, 3)
    K.sheet(P, C, sub=1)
    V, Z = np.meshgrid(np.linspace(-2.5, 2.5, 60), np.linspace(0, 1, 40)); top = np.interp(V, [p[0] for p in prof], [p[1] for p in prof])
    K.sheet(np.stack([V, 6.2 + .06 * np.sin(V * 9) * Z, top * Z], -1), C, sub=1)
    for y in (1.0, 3.5, 6.0):
        K.log((0, y, 0), (0, y, 2.74), .045, cut=False) if y > 5 else None
        for a, b in zip(prof[:-1], prof[1:]): K.tube([(a[0] * .985, y, a[1] - .03), (b[0] * .985, y, b[1] - .03)], .022, K.wood("pole", "#1d140d", "#4b3623", "#7a5c3c", along=2), 8)
    U, W = np.meshgrid(np.linspace(-2.6, 2.6, 200), np.linspace(-1.5, 6.3, 260))
    K.mesh("earth", np.stack([U, W, .03 * K.fbm(U * 1.4, W * 1.4, 5, 9)], -1).reshape(-1, 3), K.grid_faces(200, 260), K.painted("earth", .95, grain=30, bump=.6), (np.array(K.hexc("#3a2f24")) * (1 + .5 * K.fbm(U * 2, W * 2, 5, 4)[..., None])).clip(0, 1).reshape(-1, 3))
    for x, y in ((-1.75, 2.2), (-1.75, 4.4), (1.75, 2.2), (1.75, 4.4)): R.cot((x, y, 0), 1.8, .72, .42, 90 if x > 0 else -90, slept=True)
    pap = [K.plain("tag%d" % i, c, .88, vary=.18, scale=30) for i, c in enumerate(("#cdbd96", "#bdaa80", "#d5c8a4"))]
    red = K.plain("tagred", "#c42a18", .8, vary=.25, scale=30); amb = K.plain("tagamb", "#b9812c", .85, vary=.22, scale=30); done = K.plain("tagdone", "#5f5a4e", .9, vary=.2)
    ink = K.plain("ink", "#241a14", .9)
    lines = [(1.05, 1.98), (1.6, 2.12), (2.35, 2.05), (3.0, 2.18), (3.7, 2.10), (4.5, 2.20), (5.3, 2.12)]
    for li, (y, z) in enumerate(lines):
        half = 1.62; sagm = .13
        K.rope((-half, y, z), (half, y, z), .0055, sagm)
        x = -half + .10
        while x < half - .06:
            t = (x + half) / (2 * half); zz = z - sagm * 4 * t * (1 - t)
            st = r.choice((3, 3, 2, 2, 2, 1, 1)); w, h = .082 * r.uniform(.92, 1.08), .155 * r.uniform(.92, 1.08); L = r.uniform(.025, .10)
            tw = r.uniform(-38, 38); fin = LATE and r.random() < .55
            if not (LATE and li < 2 and abs(x) < .7 and r.random() < .7):
                mat = done if fin else red if st == 3 else amb if st == 2 else pap[r.randrange(3)]
                with K.made() as it:
                    K.mesh("tag", [(-w / 2, 0, -h), (w / 2, 0, -h), (w / 2, 0, -.022), (w / 2 - .018, 0, 0), (-w / 2 + .018, 0, 0), (-w / 2, 0, -.022)] , [(0, 1, 2), (0, 2, 5), (5, 2, 3), (5, 3, 4)], mat, soft=False)
                    if not fin:
                        for q in range(4): K.mesh("ln", [(-w * .36, -.0008, -.045 - q * .020), (w * (.36 if q < 3 else .05), -.0008, -.045 - q * .020), (w * (.36 if q < 3 else .05), -.0008, -.049 - q * .020), (-w * .36, -.0008, -.049 - q * .020)], [(0, 1, 2, 3)], ink if st != 3 else pap[0], soft=False)
                    K.tube([(0, 0, -.012), (.002, .001, L)], .0014, K.plain("string", "#8f7f5e", .95), 5)
                K.turn(it, (x, y, zz - L), (r.uniform(-5, 5), 0, tw))
            x += r.uniform(.075, .15)
    K.lantern((-.95, 1.55, 1.16), 1.15, "tent", hook=.6); K.lantern((1.05, 3.4, 1.28), 1.1, "tent", hook=.6); K.lantern((-.5, 5.2, 1.34), 1.0, "tent", hook=.6)
    G.flames(2.6 if not LATE else 3.0)
    G.sun((.7, .1, .9), 1.3 if not LATE else 2.4, MOON if not LATE else (1, .74, .52), 4); G.lamp((0, -.9, 1.9), 12, WARM, .4)
    G.shoot("tags" + ("_late" if LATE else ""), (0, -.62, 1.50), (0, 4, 1.55), 70, exposure=.75, dof=(2.2, 5.6))
main()
