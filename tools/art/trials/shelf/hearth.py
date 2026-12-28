"""Reading aloud: the hall in the evening. The more pages, the more of them have come to listen."""
import sys, random
import rig as G
from rig import *
import hall
LATE = "late" in sys.argv
def person(x, y, h, m, seated=True, hood=False, turn=0.0, horn=0):
    """Only good for its shadow."""
    top = h
    K.lathe([(0, 0), (.24, 0), (.25, .10 * h), (.20, .45 * h), (.225, .66 * h), (.20, .76 * h), (.075, .82 * h), (.055, .85 * h), (0, .85 * h)], m, (x, y, 0), n=26, sq=1.0)
    K.lump((x, y, .925 * h + .02), (.092, .098, .118), m, .03, sub=4)
    if hood: K.lathe([(0, .82 * h), (.16, .80 * h), (.15, .90 * h), (.12, 1.0 * h + .03), (.03, 1.06 * h + .03), (0, 1.06 * h + .03)], m, (x, y, 0), n=20)
    for s in ((-1, 1) if horn else ()):
        K.tube([(x + .0, y + s * .07, .98 * h + .03), (x, y + s * .15, 1.03 * h + .05), (x - .03, y + s * .19, 1.12 * h + .06), (x - .02, y + s * (.17 if horn == 1 else .24), 1.20 * h + .05)], .020, m, 8, taper=.25)
def main():
    G.start(); K.seed(31)
    hall.build(False)
    fx, fy, fz = hall.FIRE
    print("fire", hall.FIRE, "lights", K.LIGHTS.get("fire"))
    for q in range(26 if not LATE else 46):
        a = q * 2.4; r_ = .30 * math.sqrt((q % 13) / 13); h = (.20 + .26 * (1 - r_ / .32)) * (1.0 if not LATE else 1.45) * (.7 + .5 * ((q * 7) % 5) / 5)
        G.flame((fx + r_ * math.cos(a) * .8, fy + r_ * math.sin(a), .22 + h * .36), h, 7, None)
    G.lamp((fx - .35, fy, .80), 900 if not LATE else 1300, (1, .50, .20), .05)
    G.flames(1.5)
    m = K.plain("shade", "#2a211b", .95, vary=.2)
    G.lamp((0, -.6, 2.4), 10, (.6, .7, 1), .5)
    print("cam", hall.CAM)
    return m
m = main()
people = [(-2.75, 5.0, 1.42, 0, 1), (-2.55, 6.9, 1.36, 1, 0)] + ([(-2.6, 7.5, 1.26, 0, 2), (-2.4, 4.3, 1.18, 0, 0), (-1.9, 8.6, 1.72, 0, 1), (-2.7, 9.6, 1.78, 1, 0), (-2.0, 6.0, .98, 0, 0), (-1.7, 10.6, 1.80, 0, 2)] if LATE else [])
before = set(o.name for o in K.SCENE.objects)
for x, y, h, hd, hn in people: person(x, y, h, m, hood=bool(hd), horn=hn)
for o in K.SCENE.objects:
    if o.name not in before: o.visible_camera = False  # nobody is drawn: only what the fire makes of them
G.shoot("hearth" + ("_late" if LATE else ""), (1.95, 1.9, 1.62), (-4.2, 7.2, 1.45), 70, exposure=.45, world=(.01, .015, .03))
