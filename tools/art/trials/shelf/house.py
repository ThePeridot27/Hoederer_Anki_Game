"""The house plan: a mind as a house in section, inked by hand. Rooms fill as topics are learned; empty ones stand dark."""
import math, os, sys
import numpy as np, cairocffi as cairo
LATE = "late" in sys.argv
W, H = 1280, 680; S = 2
rg = np.random.default_rng(4)
def noise(w, h, f, sd, oct=5):
    r = np.random.default_rng(sd); out = np.zeros((h, w), np.float32); amp = 1
    import cv2
    for o in range(oct):
        g = r.standard_normal((max(2, int(h * f / 700 * 2 ** o)) + 3, max(2, int(w * f / 700 * 2 ** o)) + 3)).astype(np.float32); out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); amp *= .55
    return out / 2
import cv2
w, h = W * S, H * S
n = noise(w, h, 5, 1); fine = noise(w, h, 120, 2, 3); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); e = np.minimum(np.minimum(xx, w - xx) / 260, np.minimum(yy, h - yy) / 200).clip(0, 1)
base = np.array((205, 187, 147), np.float32)[None, None] * (1 + .022 * n + .030 * fine + .020 * noise(w, h, 40, 6, 3))[..., None]
base *= (.62 + .38 * (e + .035 * n + .03 * noise(w, h, 30, 9, 4)).clip(0, 1) ** .55)[..., None]
stain = np.exp(-((np.hypot(xx - 420 * S, (yy - 560 * S)) - 74 * S + 5 * n) / 5) ** 2); base *= (1 - .10 * stain)[..., None]
paper = np.dstack([base.clip(0, 255).astype(np.uint8), np.full((h, w), 255, np.uint8)])[..., [2, 1, 0, 3]].copy()
sf = cairo.ImageSurface.create_for_data(paper, cairo.FORMAT_ARGB32, w, h, w * 4); c = cairo.Context(sf); c.scale(S, S); c.set_line_cap(cairo.LINE_CAP_ROUND)
INK = (.16, .10, .07)
def line(pts, wd=1.1, a=.9, col=INK, j=.45):
    P = [np.array(p, float) for p in pts]; Q = []
    for p, q in zip(P[:-1], P[1:]):
        m = max(2, int(np.linalg.norm(q - p) / 9)); d = q - p; nrm = np.array((-d[1], d[0])) / (np.linalg.norm(d) + 1e-6)
        for i in range(m): Q.append(p + d * i / m + nrm * rg.normal(0, j) * (0 < i))
    Q.append(P[-1])
    for i, (p, q) in enumerate(zip(Q[:-1], Q[1:])): c.set_line_width(wd * (1 + .35 * math.sin(i * .9 + rg.uniform(0, 1)))); c.set_source_rgba(*col, a * rg.uniform(.82, 1)); c.move_to(*p); c.line_to(*q); c.stroke()
def rect(x, y, ww, hh, wd=1.1, a=.9): line([(x, y), (x + ww, y), (x + ww, y + hh), (x, y + hh), (x, y)], wd, a)
def hatch(x, y, ww, hh, gap=4, ang=45, wd=.6, a=.55, col=INK):
    c.save(); c.rectangle(x, y, ww, hh); c.clip(); t = math.radians(ang); dx, dy = math.cos(t), math.sin(t); L = ww + hh
    for k in np.arange(-L, L, gap):
        px, py = x + ww / 2 - dy * k, y + hh / 2 + dx * k; line([(px - dx * L, py - dy * L), (px + dx * L, py + dy * L)], wd, a, col, .35)
    c.restore()
def wash(x, y, ww, hh, col, a):
    for k in range(5): c.set_source_rgba(*col, a / 5); o = rg.uniform(-1.5, 1.5, 4); c.rectangle(x + o[0] + k * .6, y + o[1] + k * .6, ww + o[2] - k * 1.2, hh + o[3] - k * 1.2); c.fill()
def glow(x, y, r, a):
    g = cairo.RadialGradient(x, y, 1, x, y, r); g.add_color_stop_rgba(0, 1, .74, .30, a); g.add_color_stop_rgba(1, 1, .70, .30, 0); c.set_source(g); c.arc(x, y, r, 0, 7); c.fill()
# --- things in rooms: x is the middle, y the floor
def bed(x, y): line([(x - 24, y), (x - 24, y - 20)], 1.6); line([(x + 24, y), (x + 24, y - 13)], 1.6); rect(x - 24, y - 10, 48, 4); line([(x - 22, y - 11), (x - 18, y - 16), (x - 9, y - 16), (x - 7, y - 11)]); line([(x - 7, y - 12), (x + 6, y - 15), (x + 23, y - 12)]); hatch(x - 5, y - 13, 27, 6, 3, 70, .5)
def table(x, y, lit=True):
    line([(x - 20, y - 15), (x + 20, y - 15)], 1.8); line([(x - 16, y - 15), (x - 18, y)]); line([(x + 16, y - 15), (x + 18, y)])
    line([(x - 4, y - 15), (x - 4, y - 21), (x + 4, y - 21), (x + 4, y - 15)]); line([(x, y - 21), (x, y - 27)], 1.0)
    line([(x + 8, y - 17), (x + 17, y - 19)], 1.4); line([(x - 17, y - 17), (x - 8, y - 16)], 1.4)
    if lit: glow(x, y - 26, 40, .55); c.set_source_rgba(.95, .55, .12, .95); c.arc(x, y - 27, 1.9, 0, 7); c.fill()
def shelf(x, y, hh=40):
    rect(x - 19, y - hh, 38, hh, 1.4)
    for k in range(1, int(hh / 11)):
        z = y - hh + k * 11; line([(x - 19, z), (x + 19, z)], 1.1); u = x - 17
        while u < x + 15: q = rg.uniform(2, 4.4); hb = rg.uniform(6, 9.5); c.set_source_rgba(*[(.45, .16, .10), (.20, .18, .16), (.38, .27, .15)][rg.integers(3)], .65); c.rectangle(u, z - hb, q - .7, hb); c.fill(); line([(u, z), (u, z - hb), (u + q - .7, z - hb), (u + q - .7, z)], .5, .8, j=.1); u += q
def chair(x, y, s=1): line([(x - 7 * s, y - 25), (x - 7 * s, y)]); line([(x - 7 * s, y - 11), (x + 7 * s, y - 11), (x + 7 * s, y)]); line([(x - 7 * s, y - 19), (x - 5 * s, y - 13)], .8)
def stove(x, y): rect(x - 11, y - 25, 22, 21, 1.4); line([(x - 8, y - 4), (x - 9, y)]); line([(x + 8, y - 4), (x + 9, y)]); rect(x - 6, y - 18, 12, 9); line([(x + 3, y - 25), (x + 3, y - 62)], 2.6, .8); glow(x, y - 13, 26, .6); c.set_source_rgba(.90, .38, .08, .9); c.rectangle(x - 5, y - 17, 10, 7); c.fill()
def window(x, y, ww=17, hh=25): rect(x - ww / 2, y - hh, ww, hh, 1.2); line([(x, y - hh), (x, y)], .8); line([(x - ww / 2, y - hh * .55), (x + ww / 2, y - hh * .55)], .8); hatch(x - ww / 2, y - hh, ww, hh, 3.2, 50, .5, .6)
def frame(x, y, a=12, b=15): rect(x - a / 2, y - b, a, b, 1.0); hatch(x - a / 2 + 2, y - b + 2, a - 4, b - 4, 2.4, 35, .4, .6)
def wardrobe(x, y): rect(x - 15, y - 45, 30, 45, 1.4); line([(x, y - 45), (x, y)], .9); line([(x - 17, y - 46), (x + 17, y - 46)], 2.0); c.arc(x - 2.6, y - 22, .9, 0, 7); c.arc(x + 2.6, y - 22, .9, 0, 7); c.fill()
def plant(x, y): line([(x - 5, y - 9), (x - 4, y), (x + 4, y), (x + 5, y - 9), (x - 5, y - 9)]); [line([(x, y - 9), (x + 11 * math.sin(k), y - 18 - 5 * math.cos(k * 1.3))], .9, .8, (.17, .22, .10)) for k in np.linspace(-1.3, 1.3, 9)]
def trunk(x, y): rect(x - 14, y - 11, 28, 11, 1.2); line([(x - 14, y - 11), (x - 10, y - 17), (x + 10, y - 17), (x + 14, y - 11)]); line([(x - 7, y - 16), (x - 7, y)], .7); line([(x + 7, y - 16), (x + 7, y)], .7)
def stairs(x0, y0, x1, y1, m=9):
    P = [(x0, y0)]; dx, dy = (x1 - x0) / m, (y1 - y0) / m
    for i in range(m): P += [(x0 + i * dx, y0 + (i + 1) * dy), (x0 + (i + 1) * dx, y0 + (i + 1) * dy)]
    line(P, 1.2, j=.15); line([(x0, y0 - 17), (x1, y1 - 17)], 1.0)
def empty(x, y, ww, hh, deep=True):  # nobody lives in it, and it is dark
    hatch(x, y, ww, hh, 3.4, 42, .75, .75); hatch(x, y, ww, hh, 3.8, -38, .7, .62); hatch(x, y + hh * .4, ww, hh * .6, 3.0, 8, .6, .5)
    if deep: c.set_source_rgba(.09, .05, .04, .42); c.rectangle(x, y, ww, hh); c.fill()
# --- the house: right half of the sheet
X0, X1, G = 742, 1206, 520
cols = [(X0, 902), (902, 1046), (1046, X1)]; fl = [(G - 82, G), (G - 160, G - 82), (G - 236, G - 160)]
hatch(X0 - 60, G, 560, 128, 6, 8, .5, .30); 
for k in range(150):  # ground
    x, y = rg.uniform(X0 - 60, X1 + 50), G + 3 + 120 * rg.random() ** 1.4; line([(x, y), (x + rg.uniform(4, 15), y + rg.uniform(-1, 1))], .7, .5)
line([(X0 - 84, G + 1), (X0, G)], 2.0); line([(X1, G), (X1 + 66, G - 1)], 2.0)
# bare trees and a measure
for bx, s in ((700, .95), (1248, .7)):
    def br(x, y, a, L, d):
        x2, y2 = x + L * math.cos(a), y - L * math.sin(a); line([(x, y), (x2, y2)], .5 + d * .55, .85)
        if d > 0: [br(x2, y2, a + q + rg.normal(0, .12), L * rg.uniform(.62, .80), d - 1) for q in ((-.42, .38) if d > 1 else (-.5, .1, .5))]
    br(bx, G, math.pi / 2, 42 * s, 5)
things = {(0, 0): lambda x, y, w_: (stove(x + 32, y), table(x + 92, y), chair(x + 124, y, -1), frame(x + 92, y - 44)),
          (1, 0): lambda x, y, w_: (stairs(x + 22, y, x + 92, y - 79), trunk(x + 118, y)),
          (2, 0): lambda x, y, w_: (shelf(x + 30, y, 55), table(x + 92, y), window(x + 134, y - 30)),
          (0, 1): lambda x, y, w_: (bed(x + 44, y), window(x + 100, y - 28), wardrobe(x + 138, y)),
          (1, 1): lambda x, y, w_: (shelf(x + 26, y, 55), chair(x + 62, y), stairs(x + 126, y, x + 66, y - 75, 8)),
          (2, 1): lambda x, y, w_: (table(x + 50, y), plant(x + 98, y), window(x + 132, y - 28), frame(x + 50, y - 42)),
          (0, 2): lambda x, y, w_: (window(x + 38, y - 24), table(x + 98, y), trunk(x + 142, y)),
          (1, 2): lambda x, y, w_: (bed(x + 70, y), frame(x + 70, y - 36), plant(x + 120, y)),
          (2, 2): lambda x, y, w_: (shelf(x + 34, y, 44), chair(x + 76, y), window(x + 126, y - 24))}
lived = {(0, 0), (1, 0), (2, 0), (0, 1)} if not LATE else {(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (0, 2), (2, 2)}
half = {(1, 1), (2, 1)} if not LATE else {(1, 2)}
for (i, j), put in things.items():
    x, x2 = cols[i]; y, y2 = fl[j]; ww, hh = x2 - x, y2 - y
    if (i, j) in lived: wash(x, y, ww, hh, (.98, .76, .36), .34); hatch(x + 2, y + 2, ww - 4, 9, 3, 6, .5, .5); put(x, y2 - 2, ww)
    elif (i, j) in half: hatch(x, y, ww, hh, 5, 42, .6, .45); wash(x, y, ww, hh, (.80, .62, .36), .10); put(x, y2 - 2, ww); hatch(x, y, ww, hh * .5, 4.4, -40, .5, .35)
    else: empty(x, y, ww, hh)
# walls and floors, thick, the way a section shows them
c.set_source_rgba(*INK, .93)
for x in (X0, X1): c.rectangle(x - 5, fl[2][0] - 3, 10, G - fl[2][0] + 6); c.fill()
for x in (902, 1046): c.rectangle(x - 2, fl[2][0], 4, G - fl[2][0]); c.fill()
for y in (G, G - 82, G - 160, G - 236): c.rectangle(X0 - 6, y - 2.5, X1 - X0 + 12, 5); c.fill()
for y2, x in ((G, 902), (G, 1046), (G - 82, 902), (G - 82, 1046), (G - 160, 902), (G - 160, 1046)): c.set_source_rgba(.82, .72, .52, 1); c.rectangle(x - 3, y2 - 37, 6, 34); c.fill(); line([(x - 3, y2 - 37), (x + 3, y2 - 37)], 1.2)
# roof, attic, chimney
top = G - 236; ridge = (974, top - 92)
c.move_to(X0 - 20, top); c.line_to(*ridge); c.line_to(X1 + 20, top); c.close_path(); c.save(); c.clip(); empty(X0, top - 92, X1 - X0, 92, True)
if LATE: glow(974, top - 26, 92, .75); 
c.restore(); table(974, top - 3, LATE); trunk(900, top - 3); trunk(1060, top - 3)
for d in range(0, 8, 2): line([(X0 - 24 + d, top + 2 - d), (ridge[0], ridge[1] - 4 - d)], 1.7); line([(X1 + 24 - d, top + 2 - d), (ridge[0], ridge[1] - 4 - d)], 1.7)
for s in (-1, 1):
    for k in range(27): t = k / 27; x = ridge[0] + s * (X1 + 20 - ridge[0]) * t; y = ridge[1] + 92 * t; line([(x, y - 9), (x + s * 5, y - 5)], .9)
rect(838, top - 122, 20, 66, 1.6); hatch(838, top - 122, 20, 66, 4, 0, .7); line([(834, top - 123), (862, top - 123)], 2.4)
for k in range(5): P = [(848 + 16 * math.sin(q * .55 + k * .3) * q / 10 + q * 2.4, top - 126 - q * 6 - k * 1.5) for q in range(12)]; line(P, .8, .42)
# below ground: the cellar nobody has been down to
for i, (a, b) in enumerate(((X0 + 26, 868), (892, 1056), (1080, X1 - 26))):
    y0_, y1_ = G + 14, G + 96; r_ = (b - a) / 2
    c.save(); c.move_to(a, y1_); c.line_to(a, y0_ + 26); c.curve_to(a, y0_, b, y0_, b, y0_ + 26); c.line_to(b, y1_); c.close_path(); c.clip(); empty(a, y0_, b - a, y1_ - y0_)
    if i == 1: glow(a + r_, y1_ - 26, 34, .20)
    c.restore(); P = [(a, y1_), (a, y0_ + 26)] + [((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * a + 3 * (1 - t) * t * t * b + t ** 3 * b, (1 - t) ** 3 * (y0_ + 26) + 3 * (1 - t) ** 2 * t * y0_ + 3 * (1 - t) * t * t * y0_ + t ** 3 * (y0_ + 26)) for t in np.linspace(0, 1, 12)] + [(b, y1_), (a, y1_)]; line(P, 2.0)
c.set_source_rgba(.95, .93, .85, .72)
for ex in (1131, 1141): c.arc(ex, G + 62, 1.2, 0, 7); c.fill()  # two points of light, in the last one
c.set_source_rgba(*INK, .9); c.select_font_face("IM FELL English SC", 0, 0)
sf.write_to_png(os.environ.get("OUT", "out") + f"/house{'_late' if LATE else ''}.png"); print("house", LATE)
