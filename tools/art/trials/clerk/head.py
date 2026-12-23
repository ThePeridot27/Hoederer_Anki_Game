"""His head. Drawn in its own units: chin to crown is 1000, eyes near y = 70, three quarters to the left."""
from ink import *

SKIN = hexc('f6dcc9'); SKIN_D = hexc('dda593'); SKIN_D2 = hexc('b97a72'); SKIN_L = hexc('fff1e3')
HAIR = hexc('553529'); HAIR_D = hexc('341d1c'); HAIR_D2 = hexc('1f1116'); HAIR_L = hexc('a06a48')
LINE = hexc('2a1617'); BURG = hexc('7a1f30')

FACE = [(-262, -120), (-266, -20), (-250, 58), (-256, 118), (-243, 196), (-206, 284), (-150, 356), (-96, 402), (-62, 412), (-20, 404), (68, 364), (182, 280), (246, 190), (296, 50), (330, -80), (320, -330), (40, -470), (-210, -330)]


def lockshape(spine, w, root=.55, peak=.38, skew=0.0, n=60, tip=1.25):
    line = resample(curve(spine), n)
    t = np.linspace(0, 1, n)
    up = root + (1 - root) * np.sin(np.clip(t / peak, 0, 1) * np.pi / 2)
    dn = np.clip((1 - t) / (1 - peak), 0, 1) ** (1 / tip)
    h = w / 2 * np.minimum(up, 1) * np.where(t < peak, 1, dn)
    nn = normals(line)
    return line, h, np.r_[line + nn * (h * (1 + skew))[:, None], (line - nn * (h * (1 - skew))[:, None])[::-1]]


def lock(pg, spine, w, seed=0, root=.55, peak=.38, skew=0., tone=0., shine=(.24, .42), cast=None, strands=3, tipcol=None, lw=4.2, tip=1.25, fade=.16, notch=True):
    """A lock of hair: one tapered shape that grows out of the hair under it, a band of light, a few strands and ink."""
    r = np.random.default_rng(seed + 900)
    line, h, poly = lockshape(spine, w, root, peak, skew, tip=tip)
    got = pg.fill([poly])
    if got is None:
        return
    L0 = pg.to(line)
    d = L0[int(len(line) * max(fade, .02)) + 1] - L0[0]
    yy, xx = np.mgrid[0:got[2].shape[0], 0:got[2].shape[1]].astype(F)
    t = ((xx + got[0] - L0[0, 0]) * d[0] + (yy + got[1] - L0[0, 1]) * d[1]) / (d @ d + 1e-6)
    got = (got[0], got[1], got[2] * step(t, .55, .5).astype(F)) if fade else got
    if cast:
        pg.cast(got, *cast)
    base = mix(HAIR, HAIR_D, max(tone, 0)) if tone >= 0 else mix(HAIR, HAIR_L, -tone)
    tipc = mix(base, hexc('8f5a3c'), .30) if tipcol is None else tipcol
    g = pg.gradient(got, (line[0], line[-1], [base, base, base, tipc]))
    H = pg.relief(pg.fill([poly]), [(w * .55, .8)], [])
    H = H[:got[2].shape[0], :got[2].shape[1]]
    g = g * (1 + np.clip((60 - float(line[int(len(line) * .6)][0])) / 500, -.12, .28) * np.array([1.0, .82, .6], F))
    c, _ = pg.shade(got, H, g, dark=g * np.array([.60, .53, .62], F), dark2=g * np.array([.40, .33, .45], F), lit=np.clip(g * 1.25 + .02, 0, 1), at=(.05, .44, .95), soft=(.06, .06, .05), bumpy=.012, wob=60)
    pg.lay(got, c)
    pg.clip(got)
    nn = normals(line)
    n = len(line)
    for i in range(strands):
        v = r.uniform(-.8, .8)
        a, b = sorted(r.uniform(.1, 1, 2))
        if b - a < .35:
            b = min(a + .5, 1)
        ia, ib = int(a * n), max(int(b * n) - 1, int(a * n) + 4)
        q = line[ia:ib] + nn[ia:ib] * (h[ia:ib] * v)[:, None]
        if len(q) > 3:
            pg.pen(q, w=r.uniform(2, 5), col=HAIR_D2, a=.5, b=.5, alpha=r.uniform(.35, .8), smooth=False)
    if shine:
        for i in range(int(2 + w / 20)):
            v = r.uniform(-.8, .45)
            a = shine[0] + r.uniform(-.03, .05)
            b = shine[1] + r.uniform(-.10, .06)
            ia, ib = int(a * n), int(b * n)
            q = line[ia:ib] + nn[ia:ib] * (h[ia:ib] * v)[:, None]
            if len(q) > 3:
                pg.pen(q, w=r.uniform(3, 9), col=mix(hexc('9a6a4c'), hexc('e0b08a'), r.uniform(0, .7)), a=.5, b=.5, alpha=r.uniform(.4, .85), smooth=False)
    pg.unclip()
    k = int(n * (fade + .05))
    for sgn in (1, -1):
        edge = (line + nn * (h * (1 + skew * sgn) * sgn)[:, None])[k:]
        dark = 1.25 if (nn[n // 2] * sgn) @ pg.light[:2] < 0 else .8
        pg.pen(edge, lw * dark, LINE, a=.35, b=.06, lo=.0, smooth=False)


def ear(pg, x, y, rot, s=1., flip=False, seed=0):
    """A dormouse's ear: thin, round, bare inside, a soft tuft at the base."""
    with pg.push(x, y, s, rot, flip):
        out = [(-70, 60), (-112, -40), (-104, -150), (-40, -222), (40, -214), (98, -140), (104, -40), (70, 60)]
        fur, furd = hexc('6d4a3b'), hexc('452b28')
        pg.part(out, fur, 60, w=5.5, dark=furd, seed=seed, col=LINE)
        inn = [(-46, 50), (-88, -40), (-82, -138), (-30, -200), (34, -193), (80, -128), (82, -40), (46, 50)]
        got = pg.fill([curve(inn, True)])
        g = pg.gradient(got, ((0, -190), (0, 60), [hexc('d9a08c'), hexc('b26f66'), hexc('5d3433')]))
        pg.lay(got, g)
        pg.clip(got)
        pg.lay(pg.fill([curve([(-90, -200), (20, -210), (-20, -120), (-34, 60), (-110, 60)], True)]), hexc('8a4c4c'), .55)
        pg.pen([(20, -150), (34, -80), (20, 10)], 8, hexc('e8b8a2'), alpha=.6)
        pg.pen([(-20, -160), (-10, -80), (-14, 30)], 4, hexc('8a4c4c'), alpha=.6)
        pg.unclip()
        r = np.random.default_rng(seed)
        for i in range(15):
            a = -62 + i * 9
            L = r.uniform(70, 150)
            pg.lay(pg.fill([lockshape([(a, 78), (a * .8 + r.uniform(-6, 6), 78 - L * .5), (a * .55 + r.uniform(-14, 14), 78 - L)], r.uniform(15, 24))[2]]), mix(hexc('caa88f'), hexc('7a5444'), r.uniform(0, .9)), .95)


def ell(x, y, rx, ry):
    a = np.linspace(0, 2 * np.pi, 60 if rx < 250 else 360)
    return np.c_[x + np.cos(a) * rx, y + np.sin(a) * ry]


def soft(pg, poly, r):
    g = pg.fill([poly], pad=int(3 * r * pg.s) + 2)
    return (g[0], g[1], cv2.GaussianBlur(g[2], (0, 0), max(r * pg.s, .3))) if g else None


INK = hexc('1c0f14')


OPEN = 1.0     # how far the eyes are open


def eye(pg, near=True):
    """One eye, from the corner by the nose outwards (the far eye runs the other way)."""
    if near:
        up = [(0, 30, 1), (16, 6), (52, -22), (104, -28), (150, -12), (180, 16, 1)]
        lo = [(180, 16, 1), (164, 38), (126, 50), (78, 50), (32, 42), (0, 30, 1)]
        ix, iy, rx, ry = 90, 10, 40, 47
    else:
        up = [(0, 16, 1), (12, -8), (44, -28), (84, -26), (112, 0), (122, 28, 1)]
        lo = [(122, 28, 1), (102, 42), (68, 48), (36, 44), (12, 32), (0, 16, 1)]
        ix, iy, rx, ry = 60, 10, 33, 46
    U, D = curve(up), curve(lo)
    if OPEN < 1:
        U = U + (resample(D[::-1], len(U)) - U) * (1 - OPEN) * .94
    white = pg.fill([np.r_[U, D]])
    pg.lay(white, hexc('ece2df'))
    pg.clip(white)
    ir = pg.fill([ell(ix, iy, rx, ry)])
    pg.lay(ir, pg.gradient(ir, ((0, iy - ry), (0, iy + ry), [hexc('0f2a24'), hexc('1c4d3c'), hexc('33805a'), hexc('86c584')])))
    pg.clip(ir)
    r = np.random.default_rng(4)
    for i in range(24):
        t = r.uniform(0, 2 * np.pi)
        q = [(ix + np.cos(t) * rx * .5, iy + np.sin(t) * ry * .5), (ix + np.cos(t) * rx * .9, iy + np.sin(t) * ry * .9)]
        pg.pen(q, 3, hexc('b9eaa8') if np.sin(t) > .1 else hexc('123c30'), alpha=.4, smooth=False)
    pg.lay(pg.fill([ell(ix, iy + ry * .55, rx * .6, ry * .28)]), hexc('cdf0ae'), .45)
    pg.lay(pg.fill([ell(ix, iy - 1, rx * .38, ry * .42)]), hexc('0a1a18'))
    pg.unclip()
    pg.pen(ell(ix, iy, rx - 1, ry - 1), 6, hexc('0d211d'), smooth=False, prof=lambda t: .55 + .45 * np.sin(t * 2 * np.pi + 3.6))
    pg.lay(pg.fill([np.r_[U + np.array([0, -6]), (U + np.array([2, 19]))[::-1]]]), hexc('4d3550'), .55)
    pg.unclip()
    if OPEN > .6:
        pg.lay(pg.fill([ell(ix - rx * .45, iy - ry * .2, rx * .22, ry * .16)]), hexc('ffffff'))
        pg.lay(pg.fill([ell(ix + rx * .45, iy + ry * .4, rx * .11, ry * .08)]), hexc('f2ffe8'), .9)
    n = len(U)
    t = np.linspace(0, 1, n)
    nn = normals(U)
    s = -1 if nn[n // 2, 1] > 0 else 1
    if near:
        th = np.interp(t, [0, .15, .45, .75, .93, 1], [3, 7, 13, 17, 13, 7])
        top = U + nn * s * th[:, None]
        pg.lay(pg.fill([np.r_[U + np.array([0, 3]), top[::-1]]]), INK)
        pg.lay(pg.fill([curve([(150, -26, 1), (178, -8), (207, 16, 1), (190, 22), (178, 24, 1), (168, 4)], True)]), INK)
        pg.pen([(182, 18), (160, 42), (120, 54), (84, 55)], 6, hexc('45201f'), a=.15, b=.8, alpha=.95)
        pg.pen([(26, -22), (70, -52), (124, -54), (178, -30)], 4.4, hexc('83473c'), a=.4, b=.4, alpha=.85)
    else:
        th = np.interp(t, [0, .1, .3, .6, .9, 1], [8, 13, 15, 12, 6, 3])
        top = U + nn * s * th[:, None]
        pg.lay(pg.fill([np.r_[U + np.array([0, 3]), top[::-1]]]), INK)
        pg.lay(pg.fill([curve([(12, -16, 1), (-6, -2), (-16, 16, 1), (-2, 20), (5, 20, 1)], True)]), INK)
        pg.pen([(4, 22), (24, 44), (56, 53), (80, 52)], 5.4, hexc('45201f'), a=.2, b=.7, alpha=.95)
        pg.pen([(4, -30), (38, -54), (82, -52), (112, -26)], 4.2, hexc('83473c'), a=.4, b=.4, alpha=.85)


def face(pg):
    got, line = pg.part(FACE, SKIN, [(70, .2)], ink=False, dark=SKIN_D, dark2=SKIN_D2, lit=SKIN_L, at=(-.5, .3, 1.2), bumpy=.0, grain=.25)
    pg.clip(got)
    for x, y, rx, ry, al in ((-190, 200, 46, 24, .26), (140, 198, 70, 28, .26), (-122, 196, 26, 24, .34), (-70, 372, 50, 24, .16)):
        pg.lay(soft(pg, ell(x, y, rx, ry), 20), hexc('ee9c88'), al)
    pg.lay(pg.fill([curve([(345, -120, 1), (276, 40), (214, 160), (134, 272), (44, 350), (-50, 414, 1), (90, 420), (300, 300), (400, 60)], True)]), SKIN_D, .85)
    pg.lay(pg.fill([curve([(-112, 120, 1), (-100, 180), (-88, 210), (-114, 222, 1), (-102, 198), (-122, 160)], True)]), SKIN_D, .75)
    pg.lay(pg.fill([curve([(-124, 318, 1), (-94, 326), (-60, 318, 1), (-92, 335)], True)]), SKIN_D, .85)
    pg.lay(pg.fill([curve([(-112, 30, 1), (-90, 60), (-104, 112, 1), (-64, 62), (-50, 4, 1), (-80, 10)], True)]), SKIN_D, .5)
    pg.lay(pg.fill([curve([(-140, 40, 1), (-122, 56), (-126, 90, 1), (-140, 66)], True)]), SKIN_D, .3)
    pg.unclip()
    pg.outline(curve(FACE, True), 5.2, col=hexc('5a2a28'), heavy=.5)
    pg.pen([(-138, 193), (-129, 208), (-113, 213)], 6, hexc('6b3330'), a=.5, b=.5)
    pg.pen([(-124, 84), (-138, 140), (-143, 182)], 3.4, hexc('b97a72'), a=.7, b=.3, alpha=.8)
    pg.pen([(-142, 286), (-116, 291), (-92, 287), (-58, 289), (-32, 280)], 6, hexc('6b2a2c'), a=.25, b=.35)
    pg.pen([(-116, 309), (-94, 313), (-74, 309)], 4.2, hexc('b97a72'), a=.5, b=.5, alpha=.9)
    pg.lay(pg.fill([curve([(-124, 293, 1), (-92, 291), (-50, 293, 1), (-90, 303)], True)]), hexc('e39a8c'), .5)
    with pg.push(0, 62, 1.0, 2):
        eye(pg, True)
    with pg.push(-240, 70, .98, -1):
        eye(pg, False)
    brow = lambda t: np.interp(t, [0, .06, .3, .65, 1], [.45, .85, 1, .8, .04])
    pg.pen([(-10, -20), (44, -34), (116, -44), (208, -14)], 22, hexc('3a201d'), prof=brow)
    pg.pen([(-100, -16), (-142, -32), (-192, -38), (-246, -12)], 20, hexc('3a201d'), prof=brow)
    pg.pen([(-4, -22), (52, -36), (122, -44)], 4, hexc('7a4a38'), a=.4, b=.6, alpha=.6)
    # the dark ring a dormouse has round its eyes, kept to a tired shade
    pg.pen([(24, 130), (80, 142), (136, 130)], 9, hexc('b9776c'), a=.5, b=.5, alpha=.5, blur=2.5)
    pg.pen([(-216, 128), (-184, 138), (-146, 130)], 8, hexc('b9776c'), a=.5, b=.5, alpha=.5, blur=2.5)
    return got


BACK = [  # behind the head: spine, width, tone. The wind comes from the left.
    ([(150, -560), (390, -450), (500, -220), (520, 40), (660, 170)], 200, .5),
    ([(150, -520), (400, -330), (490, -20), (490, 200), (620, 330)], 210, .55),
    ([(120, -500), (360, -220), (410, 90), (410, 320), (520, 470)], 210, .65),
    ([(100, -400), (270, -120), (300, 180), (300, 400), (370, 540)], 230, .75),
    ([(60, -400), (180, -100), (180, 200), (170, 420), (170, 540)], 230, .85),
    ([(-20, -500), (-250, -330), (-318, -90), (-306, 120), (-262, 290)], 160, .7),
]
TOP = [  # over the face, from the back of the head to the front
    ([(130, -600), (300, -690), (460, -620), (570, -470), (700, -440)], 170, .1, {}),
    ([(130, -600), (370, -640), (520, -480), (580, -290), (710, -200)], 190, .15, {}),
    ([(130, -590), (380, -560), (510, -340), (545, -90), (680, 20)], 200, .15, {}),
    ([(130, -640), (0, -735), (-170, -705), (-290, -590), (-390, -575)], 150, .1, {}),
    ([(110, -640), (-60, -690), (-245, -590), (-350, -400), (-440, -330)], 170, .1, {}),
    ([(110, -590), (370, -500), (455, -240), (445, 40), (530, 200)], 195, .1, {}),
    ([(80, -620), (-120, -630), (-285, -470), (-340, -240), (-400, -110)], 170, .05, {}),
    ([(100, -580), (325, -470), (392, -230), (370, 40), (300, 236)], 175, .05, {}),
    ([(60, -590), (-120, -550), (-265, -370), (-312, -130), (-330, 60)], 160, .0, {}),
    ([(80, -560), (258, -460), (322, -250), (302, -50), (244, 88)], 155, 0, {}),
    ([(40, -560), (-90, -490), (-205, -310), (-258, -120), (-246, 40)], 150, 0, {}),
    ([(50, -540), (180, -430), (228, -250), (200, -90), (134, 0)], 145, -.05, {}),
    ([(30, -530), (-40, -430), (-125, -270), (-172, -110), (-214, -14)], 140, -.05, {}),
    ([(30, -520), (90, -400), (110, -240), (70, -90), (8, 8)], 120, -.08, {}),
    ([(25, -515), (0, -400), (-50, -230), (-78, -60), (-46, 90)], 112, -.1, {}),
]
CAP = [(-318, -140), (-352, -330), (-270, -540), (-110, -684), (70, -748), (260, -712), (420, -540), (470, -260), (420, -60), (300, -250), (40, -380), (-200, -280)]


def back_hair(pg):
    for i, (sp, w, t) in enumerate(BACK):
        lock(pg, sp, w, seed=40 + i, tone=t, shine=None, root=.8, strands=5, fade=0)


def top_hair(pg, n0=0, n1=99):
    for i, (sp, w, t, kw) in enumerate(TOP):
        if n0 <= i < n1:
            lock(pg, sp, w, seed=i, tone=t, cast=(9, 18, 9, (.62, .46, .5), .9) if i > 5 else None, root=.5, peak=.42, strands=5, **kw)


def cap(pg):
    pg.part(CAP, HAIR, 150, w=5, dark=HAIR_D, dark2=HAIR_D2, col=LINE, bumpy=.01, at=(.1, .42, 1.1))
    r = np.random.default_rng(11)
    pg.clip(pg.fill([curve(CAP, True)]))
    for i in range(46):   # strands running out from the crown
        a = r.uniform(-3.05, .35)
        c, s = math.cos(a), math.sin(a)
        R = r.uniform(120, 460)
        R0 = r.uniform(10, 120)
        x, y = 150, -590
        pg.pen([(x + c * R0, y + s * R0 * .4), (x + c * (R0 + R) * .6, y + s * (R0 + R) * .35 + 20), (x + c * (R0 + R), y + s * (R0 + R) * .5 + R * .32)], r.uniform(2, 5), HAIR_D2 if r.random() < .75 else hexc('9a6a4c'), a=.5, b=.5, alpha=r.uniform(.3, .6))
    pg.unclip()


def flyaways(pg):
    for sp in ([(120, -650), (110, -760), (20, -830)], [(150, -650), (230, -760), (350, -790)], [(500, -330), (620, -330), (740, -390)], [(-330, -330), (-420, -250), (-500, -250)],
               [(-70, -300), (-128, -120), (-88, 40)], [(330, -300), (372, -60), (300, 110)], [(500, 0), (590, 90), (700, 100)]):
        pg.pen(sp, 10, LINE, a=.1, b=.9)
        pg.pen(sp, 5, HAIR, a=.1, b=.9)


def head(pg, hair=None):
    """hair: a bend that belongs to the hair alone, on top of the one the head has."""
    whole = pg.bend
    loose = whole if hair is None else (lambda q: hair(whole(q) if whole else q))
    # the shadow of the whole head on the scarf
    pg.cast(pg.fill([curve(FACE, True), curve([(-262, 290), (100, 380), (520, 470), (640, 200), (300, 0)], True)]), 10, 60, 30, (.5, .4, .48), .85)
    pg.bend = loose
    back_hair(pg)
    pg.bend = whole
    face(pg)
    cap(pg)
    ear(pg, -206, -575, -26, .95, seed=1)
    pg.bend = loose
    top_hair(pg, 0, 3)
    pg.bend = whole
    ear(pg, 352, -572, 30, 1.08, seed=2)
    pg.bend = loose
    top_hair(pg, 3)
    flyaways(pg)
    pg.bend = whole


if __name__ == '__main__':
    import time
    t = time.time()
    pg = Page(1500, 1500, .75)
    with pg.push(640, 900):
        head(pg)
    pg.save('/tmp/head.jpg', (.86, .85, .83))
    print(round(time.time() - t, 1), 's')
