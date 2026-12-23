"""The finished picture: the figure, the light on it, and the page behind."""
import sys, time, os
import fig
from cloth import *

FONT = '/tmp/clerk_fonts/'


def fonts():
    """The game's own typeface, unpacked so that it can be drawn with (needs fonttools and brotli)."""
    from fontTools.ttLib import TTFont
    here = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(FONT, exist_ok=True)
    for w in (500, 700):
        if not os.path.exists(f'{FONT}bc{w}.ttf'):
            f = TTFont(os.path.join(here, '../../../../addon/web/fonts', f'barlow-condensed-latin-{w}-normal.woff2'))
            f.flavor = None
            f.save(f'{FONT}bc{w}.ttf')


fonts()
W, H = 3600, 5000


def big_blur(im, r):
    """Wide blurs are done small."""
    f = max(1, int(r / 6))
    h, w = im.shape[:2]
    s = cv2.resize(im, (max(2, w // f), max(2, h // f)), interpolation=cv2.INTER_AREA)
    s = cv2.GaussianBlur(s, (0, 0), r / f)
    return cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR)


def light(pg, flick=1.0):
    """One warm lamp at the left, evening at the right, and depth towards the ground."""
    k, a = pg.k, pg.a
    yy, xx = np.mgrid[0:pg.h, 0:pg.w].astype(F) / k
    R = pg.rgb
    # shade gathers away from the lamp and towards the feet
    g = np.clip((xx - 1500) / 1700, 0, 1) * .5 + np.clip((yy - 1700) / 3000, 0, 1) * .55
    g = np.clip(g + noise(a.shape, 0, 0, 420 * k, 9) * .05, 0, 1)[..., None]
    R *= 1 - g * (1 - np.array([.60, .55, .68], F))
    # the lantern
    d = np.sqrt((xx - 560) ** 2 + ((yy - 1880) * .92) ** 2)
    glow = np.exp(-(d / 760) ** 2)[..., None] * flick
    near = np.clip((d - 150) / 260, 0, 1)[..., None]      # the lantern itself is bright enough
    R *= 1 + glow * near * np.array([.50, .24, .0], F)
    wide = np.exp(-(d / 1700) ** 2)[..., None]
    R *= 1 + wide * np.array([.13, .05, -.05], F)
    lum = R.mean(-1, keepdims=True)
    R += glow * near * np.array([1., .55, .18], F) * .07 * np.clip(lum * 2, .2, 1)
    # edges: warm towards the lamp, cool at the back
    def edge(dx, dy, r):
        M = np.float32([[1, 0, dx * k], [0, 1, dy * k]])
        m = np.clip(a - cv2.warpAffine(a, M, (pg.w, pg.h)), 0, 1)
        return cv2.GaussianBlur(m, (0, 0), max(r * k, .4)) * a
    cool = edge(-13, 5, 2.2) * np.clip((xx - 1500) / 900, 0, 1)
    R += cool[..., None] * np.array([.34, .38, .46], F) * .62
    warm = edge(12, -2, 2.2) * np.exp(-(d / 1250) ** 2)
    R += warm[..., None] * np.array([.95, .55, .20], F) * .7
    # a breath of colour that wanders, as paint does
    n1, n2 = noise(a.shape, 0, 0, 260 * k, 11), noise(a.shape, 0, 0, 34 * k, 12, stretch=3, angle=.9)
    R *= 1 + (n1[..., None] * np.array([.018, .004, -.014], F) + (n2 * .012)[..., None])
    hi = R > .80      # bright colours bend over instead of burning out
    R[hi] = .80 + .20 * np.tanh((R[hi] - .80) / .26)
    np.clip(R, 0, 1, out=R)


def text(pg, s, x, y, h, col, font='bc700.ttf', alpha=1., track=0, right=False):
    from PIL import ImageFont
    f = ImageFont.truetype(FONT + font, 200)
    adv = [f.getlength(c) for c in s]
    asc = f.getbbox('H'); cap = asc[3] - asc[1]
    q = h / cap
    total = sum(adv) * q + track * (len(s) - 1)
    if right:
        x -= total
    for c, a in zip(s, adv):
        if c != ' ':
            l, t, r, b = f.getbbox(c)
            X0, X1, Y0, Y1 = x + (l - 4) * q, x + (r + 4) * q, y + (t - 4 - asc[1]) * q, y + (b + 4 - asc[1]) * q
            glyph(pg, c, [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], col, alpha, font=FONT + font, size=200 if h < 300 else 900)
        x += a * q + track
    return x


def rect(pg, x, y, w, h, col, alpha=1.):
    pg.lay(pg.fill([np.array([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], float)]), col, alpha)


def ridge(seed, x0, x1, base, peaks, rough=26):
    """A skyline through given peaks, broken up the way rock is."""
    r = np.random.default_rng(seed)
    P = [np.array(p, float) for p in peaks]
    for amp in (rough * 2.2, rough * 1.1, rough * .5, rough * .25):
        out = [P[0]]
        for a, b in zip(P, P[1:]):
            m = (a + b) / 2 + np.array([r.normal(0, amp * .5), r.normal(0, amp)])
            out += [m, b]
        P = out
    P = np.array(P)
    P = P[np.argsort(P[:, 0])]
    return np.r_[P, [(x1, base)], [(x0, base)]], P


def page(k):
    bg = Page(W, H, k)
    rect(bg, 0, 0, W, H, hexc('e4dfd5'))
    yy, xx = np.mgrid[0:bg.h, 0:bg.w].astype(F) / k
    v = np.clip(1 - np.sqrt(((xx - 1700) / 2700) ** 2 + ((yy - 1800) / 3300) ** 2), 0, 1)[..., None]
    bg.rgb[:] = mix(hexc('c9c3ba'), hexc('efebe2'), v ** .7)
    # his animal's name, very large and very pale
    # moon
    bg.lay(soft(bg, ell(1790, 1130, 1010, 1010), 60), hexc('f4e3bf'), .5)
    bg.lay(bg.fill([ell(1790, 1130, 930, 930)]), hexc('d9b98a'), .55)
    bg.pen(ell(1790, 1130, 985, 985), 5, hexc('a98a62'), smooth=False, prof=lambda t: t * 0 + 1, alpha=.8)
    for i in range(60):
        a = i / 60 * 2 * np.pi
        r1 = 1012 if i % 5 else 1036
        bg.pen([(1790 + np.cos(a) * 996, 1130 + np.sin(a) * 996), (1790 + np.cos(a) * r1, 1130 + np.sin(a) * r1)], 4, hexc('a98a62'), smooth=False, a=.05, b=.05, alpha=.8)
    for c, x, w in (('P', 120, 0), ('O', 736, 0), ('L', 2440, 0), ('H', 2904, 0)):
        text(bg, c, x, 330, 900, hexc('bfb5a6'), alpha=.5)
    # the three-headed mountain, then nearer ridges
    far, line = ridge(3, -40, 3640, 4000, [(-40, 2700), (420, 2450), (800, 2520), (1150, 2130), (1400, 2230), (1560, 1960), (1700, 2080), (1840, 1700), (1990, 1930), (2130, 1860), (2350, 2220), (2700, 2350), (3050, 2240), (3640, 2620)])
    got = bg.fill([far])
    bg.lay(got, bg.gradient(got, ((0, 1700), (0, 3300), [hexc('a79f99'), hexc('b9b1a9'), hexc('d8d2c9')])))
    bg.clip(got)
    r = np.random.default_rng(6)
    # rock and snow: streaks that run down from the ridge, one way on each face
    x0, y0, m = got
    yy2, xx2 = np.mgrid[0:m.shape[0], 0:m.shape[1]].astype(F)
    X = (xx2 + x0) / k
    top = np.interp(X[0], line[:, 0], line[:, 1]).astype(F)
    smooth = cv2.GaussianBlur(top.reshape(1, -1), (0, 0), 46 * k).ravel()
    slope = np.gradient(smooth) * k
    D = np.maximum((yy2 + y0) / k - top[None, :], 0)
    lit = np.clip(.5 - slope * .8, 0, 1)[None, :]        # faces that climb to the right catch the lamp
    n = noise(m.shape, x0, y0, 34 * k, 21, stretch=5, angle=1.12) * lit + noise(m.shape, x0, y0, 34 * k, 22, stretch=5, angle=-1.12 + math.pi) * (1 - lit)
    n = n + .55 * noise(m.shape, x0, y0, 120 * k, 23) + .35 * noise(m.shape, x0, y0, 12 * k, 24)
    rock = step(n, .15 + D / 900 * .5 - lit * .1, .22)
    fade = np.clip(1 - D / 1150, 0, 1) ** .8
    snowc = mix(hexc('cfcad0'), hexc('f3eee4'), lit[..., None])
    rockc = mix(hexc('837b80'), hexc('a1968c'), lit[..., None])
    c = snowc + (rockc - snowc) * rock[..., None]
    c = mix(hexc('cdc6bc'), c, (fade * .92)[..., None])
    bg.lay((x0, y0, m), c)
    bg.pen(line, 5, hexc('8d8482'), smooth=False, a=.01, b=.01, alpha=.7)
    bg.unclip()
    near, line2 = ridge(9, -40, 3640, 4300, [(-40, 3150), (500, 2980), (1100, 3180), (1700, 3060), (2400, 3170), (3000, 2920), (3640, 3080)], 20)
    got = bg.fill([near])
    bg.lay(got, bg.gradient(got, ((0, 2900), (0, 4100), [hexc('8f8a86'), hexc('b5aea6'), hexc('e0dad0')])))
    # firs along the near ridge
    for i in range(170):
        x = r.uniform(-20, 3620)
        y = np.interp(x, line2[:, 0], line2[:, 1]) + r.uniform(4, 90)
        h_ = r.uniform(60, 150)
        P = [(x, y - h_)]
        for j in range(5):
            u = (j + 1) / 5
            P += [(x + h_ * .20 * u, y - h_ * (1 - u)), (x + h_ * .11 * u, y - h_ * (1 - u) - 3)]
        Q = [(2 * x - a, b) for a, b in P[::-1]]
        bg.lay(bg.fill([np.array(P + Q, float)]), mix(hexc('6f6a68'), hexc('a59e97'), np.clip((y - 2950) / 420, 0, 1)), .9)
    # snow he stands on
    snow = [(-60, 4180, 1), (600, 4060), (1500, 4120), (2400, 4040), (3660, 4160, 1), (3660, 5060, 1), (-60, 5060, 1)]
    got = bg.fill([curve(snow, True)])
    bg.lay(got, bg.gradient(got, ((0, 4040), (0, 5000), [hexc('efebe3'), hexc('dcd6cd'), hexc('c3bcb5')])))
    # lamplight on the ground and in the air
    bg.lay(soft(bg, ell(700, 1880, 420, 420), 170), hexc('ffd591'), .55)
    bg.lay(soft(bg, ell(900, 4560, 900, 150), 120), hexc('ffd9a0'), .5)
    return bg


def under(bg):
    """His shadow, falling away from the lamp."""
    for x, y, rx, ry, al in ((1120, 4660, 330, 46, .62), (1960, 4775, 340, 44, .66), (2300, 4770, 900, 90, .32), (1500, 4730, 760, 80, .28)):
        bg.lay(soft(bg, ell(x, y, rx, ry), 26 if al > .5 else 60), hexc('4c3f48'), al)


def flakes(pg, n, seed, t=0., front=False):
    """Falling snow. Each flake fades in and out over the loop, so the end meets the beginning."""
    r = np.random.default_rng(seed)
    for i in range(n):
        x, y, p = r.uniform(-200, W), r.uniform(-200, H), r.uniform()
        s = r.choice([5, 7, 9, 13, 22], p=[.4, .25, .2, .1, .05]) * (1.15 if front else 1)
        al = r.uniform(.55, .95) if s < 20 else .5
        if MOVING:
            u = (p + t) % 1
            x, y, al = x + (u - .5) * (500 + s * 14), y + (u - .5) * (900 + s * 30), al * min(1, 3.2 * math.sin(math.pi * u) ** 2)
        if front and 1400 < x < 2080 and 280 < y < 1000:
            continue
        pg.lay(soft(pg, ell(x, y, s, s * .92), s * (.25 if s < 12 else .5)), hexc('ffffff'), al)


def sparks(pg, t=0.):
    r = np.random.default_rng(12)
    for i in range(46):
        a, d, p = r.uniform(0, 6.28), abs(r.normal(0, 330)) + 110, r.uniform()
        x, y = 560 + np.cos(a) * d, 1860 + np.sin(a) * d * 1.1 - 120
        s, al = r.uniform(3, 8), 1.
        if MOVING:
            u = (p + t) % 1
            x, y, al = x + 60 * math.sin(6.28 * (u + p)) + 60 * u, y - 420 * (u - .5), math.sin(math.pi * u) ** 1.5
        pg.lay(soft(pg, ell(x, y, s * 3, s * 3), 8), hexc('ffa63c'), .4 * al)
        pg.lay(pg.fill([ell(x, y, s, s)]), hexc('fff0c4'), .95 * al)


MOVING = False


def print_marks(pg):
    ink = hexc('352a2b')
    rect(pg, 150, 4560, 14, 290, WINE)
    text(pg, 'ZALAK', 200, 4560, 132, ink, track=6)
    text(pg, 'EDIBLE DORMOUSE  /  GLIS GLIS  /  POLH', 204, 4728, 38, ink, 'bc500.ttf', track=5)
    text(pg, 'CLERK OF THE COMPANY.  PLACEHOLDER DESIGN 01', 204, 4800, 38, hexc('6d5f5c'), 'bc500.ttf', track=5)
    text(pg, 'A SPARED LIFE', 3450, 4800, 38, hexc('6d5f5c'), 'bc500.ttf', track=5, right=True)
    x = 3450
    r = np.random.default_rng(2)
    for i in range(34):
        w = r.choice([4, 7, 12])
        x -= w + r.choice([5, 8])
        rect(pg, x, 4690, w, 76, ink)
    for x, y in ((150, 150), (3450, 150)):
        pg.pen([(x - 34, y), (x + 34, y)], 4, ink, a=.02, b=.02); pg.pen([(x, y - 34), (x, y + 34)], 4, ink, a=.02, b=.02)


def finish(pg, bg, t=0., flick=1.0):
    """Put the lit figure on the page and let the lantern bloom."""
    light(pg, flick)
    k = bg.k
    flakes(bg, 130, 12, t)
    sparks(bg, t)
    a = pg.a[..., None]
    bg.rgb = pg.rgb * a + bg.rgb * (1 - a)
    yy, xx = np.mgrid[0:bg.h, 0:bg.w].astype(F) / k
    d = np.sqrt((xx - 570) ** 2 + (yy - 1885) ** 2)
    b = (np.exp(-(d / 210) ** 2) * .17 + np.exp(-(d / 560) ** 2) * .19)[..., None] * flick
    bg.rgb = 1 - (1 - bg.rgb) * (1 - b * np.array([1., .72, .34], F))
    flakes(bg, 46, 31, t, front=True)
    c = np.clip(bg.rgb, 0, 1)
    c = c * .86 + (c * c * (3 - 2 * c)) * .14
    c *= 1 + (np.random.default_rng(1).normal(0, .010, bg.a.shape).astype(F))[..., None]
    bg.rgb = np.clip(c, 0, 1)
    return bg


def make(k, out, crops=()):
    t = time.time()
    pg = Page(W, H, k)
    fig.draw(pg)
    bg = page(k)
    under(bg)
    print_marks(bg)
    bg.a[:] = 1
    finish(pg, bg)
    bg.save(out, q=94)
    for box, name in crops:
        bg.save(name, box=box, q=94)
    print(round(time.time() - t, 1), 's')
    return bg


if __name__ == '__main__':
    k = float(sys.argv[1]) if len(sys.argv) > 1 else .28
    crops = []
    for a in sys.argv[3:]:
        n, b = a.split('=')
        crops.append(([int(v) for v in b.split(',')], n))
    make(k, sys.argv[2] if len(sys.argv) > 2 else '/tmp/poster.jpg', crops)
