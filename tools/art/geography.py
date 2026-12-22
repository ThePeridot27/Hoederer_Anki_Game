"""Where things lie on the campaign map, in map units (1000 x 640, y down): the same numbers as addon/web/js/map.js."""
import math
import re

TILT = math.radians(38)      # the camera leans this far from straight down, so mountains and towers stand up
CT, ST = math.cos(TILT), math.sin(TILT)
SHEET = (-34, -30, 1034, 670)  # the parchment
FORT, RING = (214, 508), 84
P = [(262, 404), (452, 262), (560, 214), (640, 272), (702, 362), (802, 420), (870, 338), (826, 236), (884, 168), (930, 116), (958, 70), (980, 42)]
RIVERS = [("M-60 452 C20 448 30 440 64 430 C120 418 170 452 236 418 S330 380 398 410 S520 452 600 420 S690 380 742 392 S860 452 994 430 S1060 420 1100 424", 1.0),
          ("M712 -60 C706 0 704 10 700 30 C690 110 720 160 700 230 S660 320 708 372 S760 470 740 632 S738 690 744 730", 0.72)]
# chains of mountains: (half width, points along the crest)
RANGES = [
    (44, [(-40, 380), (30, 330), (90, 262), (160, 214), (240, 178), (320, 152), (390, 112), (470, 82), (560, 60), (650, 36), (760, 26), (850, 44), (920, 20)]),
    (34, [(320, 262), (372, 214), (430, 186), (500, 158), (590, 142), (672, 118), (742, 142), (800, 112), (852, 96), (900, 60)]),
    (30, [(632, 196), (664, 214), (690, 236)]), (30, [(748, 352), (776, 312), (776, 262), (768, 214), (800, 178)]),
    (36, [(914, 262), (944, 300), (930, 372), (968, 430), (1040, 470)]), (34, [(950, 180), (985, 150), (1010, 100), (1044, 60)]),
    (34, [(520, 606), (572, 566), (640, 588), (700, 640)]), (32, [(790, 640), (826, 560), (858, 604)]), (34, [(-30, 520), (30, 572), (66, 640), (120, 690)]),
    (24, [(560, 330), (600, 312), (640, 322)]), (26, [(20, 410), (70, 392), (116, 372)]), (22, [(430, 500), (470, 520), (506, 498)]),
]
WOODS = [(300, 330, 120, 66, 210), (180, 330, 90, 56, 120), (420, 360, 84, 40, 84), (560, 338, 80, 44, 90), (620, 188, 60, 36, 50), (830, 300, 50, 38, 44), (110, 520, 56, 56, 70), (486, 560, 60, 44, 74),
         (880, 520, 66, 48, 60), (620, 498, 66, 40, 70), (780, 240, 50, 38, 44), (985, 344, 36, 50, 34), (520, 296, 44, 30, 36), (300, 236, 90, 40, 70), (700, 520, 50, 60, 50), (930, 300, 50, 40, 40),
         (60, 460, 40, 40, 34), (150, 420, 60, 24, 40), (460, 190, 60, 30, 44), (680, 170, 40, 40, 30), (540, 480, 50, 40, 40), (840, 480, 40, 40, 30)]
FLAT = [  # (kind, ...): ground kept level for what is written or built on it
    ("rect", 70, -30, 356, 78, 84), ("disc", 930, 560, 50, 52), ("rect", 430, 596, 570, 622, 44), ("rect", 150, 596, 280, 622, 40), ("disc", 214, 508, 116, 30), ("disc", 330, 540, 70, 30),
    ("disc", 474, 276, 48, 40), ("disc", 250, 262, 40, 52)]


def bez(a, b, c, d, t):
    u = 1 - t
    return tuple(u ** 3 * a[k] + 3 * u * u * t * b[k] + 3 * u * t * t * c[k] + t ** 3 * d[k] for k in (0, 1))


def svg_points(d, n=26):
    """The points of a path made of M, C and S."""
    tok = re.findall(r"[MCS]|-?[\d.]+", d)
    pts, i, cmd, cur, ctl = [], 0, None, None, None
    while i < len(tok):
        if tok[i] in "MCS":
            cmd = tok[i]
            i += 1
        take = lambda k: [(float(tok[i + 2 * q]), float(tok[i + 2 * q + 1])) for q in range(k)]
        if cmd == "M":
            cur = take(1)[0]
            i += 2
            pts.append(cur)
        else:
            if cmd == "C":
                c1, c2, e = take(3)
                i += 6
            else:
                c2, e = take(2)
                i += 4
                c1 = (2 * cur[0] - ctl[0], 2 * cur[1] - ctl[1])
            pts += [bez(cur, c1, c2, e, k / n) for k in range(1, n + 1)]
            cur, ctl = e, c2
    return pts


def leg_points(leg, n=40):
    """The road of leg 1.. as in map.js: a gentle bend, left and right by turns."""
    a, b = P[leg - 1], P[leg]
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = math.hypot(dx, dy) or 1
    s = 1 if leg % 2 else -1
    c = ((a[0] + b[0]) / 2 - dy / l * 24 * s, (a[1] + b[1]) / 2 + dx / l * 24 * s)
    return [((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1]) for t in [k / n for k in range(n + 1)]]


ROADS = [leg_points(k) for k in range(1, len(P))]
