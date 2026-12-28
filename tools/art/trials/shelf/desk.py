"""Ilse's desk: one sits where she sits."""
import sys
import rig as G, sick
from rig import *
LATE = "late" in sys.argv
def main():
    G.start(); K.seed(43)
    sick.room(); sick.desk(); sick.bed()
    for k in ("ribbon", "glass", "herbs", "satchel", "wax", "bell", "slips") + (("lamp", "kettle", "board", "pins") if LATE else ()): sick.bought(k)
    if LATE:
        x, y, t = 1.18, 3.98, .766
        K.FLAMES.append({"group": "tent", "at": (x - .60, y - .085, t + .073 + .165 * .86), "size": .036, "kind": "candle"})
        for i in range(5): R.book((x - .98 + .01 * (i % 2), y - .02, t - .766 + .0 + i * .045), .043, .17, .24, R.LEATHER[i], rot=8 - 7 * i, flat=True)
        sick.today("day2")
    from yard import beyond
    beyond()
    G.flames(2.2)
    if LATE: G.sun((-.25, 1, .42), 3.2, (1, .72, .46), 1.2)
    else: G.sun((-.25, 1, .55), 1.6, MOON, 1.5)
    G.hide(G.lamp((.5, .6, 1.9), 5, (.8, .75, .9), .5)); G.hide(G.area((1.2, 3.2, 2.3), (1.2, 4.3, 1.5), 7, WARM, 1.8, .2))
    G.shoot("desk" + ("_late" if LATE else ""), (.62, 1.45, 1.42), (.66, 4.2, 1.16), 72, world=(.03, .05, .10) if not LATE else (.34, .30, .32), exposure=.8)
main()
