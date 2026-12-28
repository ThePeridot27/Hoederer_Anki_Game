"""The sky over the camp: only what stands under it. The stars are put in afterwards (stars.py)."""
import sys, random
import rig as G
from rig import *
LATE = "late" in sys.argv
def main():
    G.start(); K.seed(61); r = random.Random(12)
    X, Y = np.meshgrid(np.linspace(-1, 1, 620), 1.2 + 120 * np.linspace(0, 1, 520) ** 2.0); X = X * (3 + Y * 1.0)
    gr = lambda x, y: .22 * K.fbm(x * .35, y * .30, 5, 7) + .9 * K.smooth(3, 13, np.abs(x) - .1 * y) + .012 * y
    Z = gr(X, Y); K.mesh("snow", np.stack([X, Y, Z], -1).reshape(-1, 3), K.grid_faces(620, 520), K.snowy("snow"), np.ones((620 * 520, 3)) * K.SNOW)
    C = K.cloth("tent", "#a08e6c", "#5f4e37", through=.6, seams=4)
    for x, y, s, a, lit in ((-4.6, 11.5, 1.15, .35, 1), (-1.5, 15.5, 1.0, -.1, 1), (3.4, 12.6, 1.2, -.42, 1), (7.4, 18, 1.1, -.5, 0), (-9.0, 18, 1.1, .5, 1)):
        n = 26; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)); h = 2.25 * s
        px, py = U * 1.75 * s, V * 1.9 * s; pz = h * (1 - np.abs(U) ** 1.08) - .10 * (1 - V ** 2) * np.sin(np.pi * np.abs(U)); c, q = math.cos(a), math.sin(a); z0 = float(gr(np.array(x), np.array(y)))
        K.sheet(np.stack([x + px * c - py * q, y + px * q + py * c, z0 + pz - .08], -1), C, sub=1)
        for v in (-1, 1): K.sheet(np.stack([x + (np.linspace(-1, 1, n)[None] * 1.75 * s * c - v * 1.9 * s * q) * np.ones((8, 1)), y + (np.linspace(-1, 1, n)[None] * 1.75 * s * q + v * 1.9 * s * c) * np.ones((8, 1)), z0 - .08 + np.linspace(0, 1, 8)[:, None] * h * (1 - np.abs(np.linspace(-1, 1, n))[None] ** 1.08)], -1), C, sub=0)
        K.log((x + 1.9 * s * q, y - 1.9 * s * c, z0), (x + 1.9 * s * q, y - 1.9 * s * c, z0 + h + .35), .04, cut=False)
        if lit: G.lamp((x, y, z0 + .8), 210 * s, WARM, .1)
    G.lamp((.9, 10.2, .75), 260 if not LATE else 520, EMBER, .2)
    for i in range(9): a = i * .7; K.split_log((.9 + .45 * math.cos(a), 10.2 + .45 * math.sin(a), .10), (.9 + .08 * math.cos(a), 10.2 + .08 * math.sin(a), .55), .05)
    for q in range(16): a = q * 2.4; rr = .26 * math.sqrt(q / 16); G.flame((.9 + rr * math.cos(a), 10.2 + rr * math.sin(a), .42 + .2 * (1 - rr)), .38, 9, None)
    c = 0
    while c < 120:
        y = 17 + 70 * r.random(); x = r.uniform(-1, 1) * (y * .95)
        K.plant((3 + c % 5, (9.0, 12.0, 14.0, 10.0, 15.0)[c % 5], .5), (x, y, float(gr(np.array(x), np.array(y))) - .3), r.uniform(0, 6.28), r.uniform(.34, .60)); c += 1
    for x, y, s in ((-8.0, 8.2, .8), (8.4, 8.6, .85)): K.plant((8, 14.0, .5), (x, y, float(gr(np.array(x), np.array(y))) - .2), r.uniform(0, 6), s)
    G.sun((-.4, -.2, .8), .55, MOON, 1.5); K.SCENE.render.film_transparent = True; K.SCENE.render.image_settings.color_mode = "RGBA"
    G.shoot("sky_ground" + ("_late" if LATE else ""), (0, -.2, 1.05), (0, 10, 4.35), 74, exposure=.6, world=(.03, .05, .10))
main()
