"""Things made of thread, fur and leather."""
from ink import *
from head import lockshape, ell, soft, INK, LINE

WINE = hexc('86202f'); WINE_D = hexc('4d1420'); WINE_D2 = hexc('2b0d18'); WINE_L = hexc('b23a42')
CREAM = hexc('eadfca')
# a carnation, worked stitch by stitch; read from the fringe upwards
FLOWER = """
.#.#...#.#.#...#.#.
####..#######..####
.####.#######.####.
.#####.#####.#####.
..####.#####.####..
..#####.###.#####..
...####.###.####...
....####.#.####....
.....#########.....
......##...##......
......#######......
.......#####.......
........###........
.........#.........
..##.....#.....##..
.####....#....####.
..####...#...####..
....###..#..###....
......##.#.##......
........###........
.........#.........
""".strip().split('\n')[::-1]
SAW = ["#..#..#..#..#..#..#", ".##.##.##.##.##.##.", "#..#..#..#..#..#..#"]


def knit(pg, spine, w, cols=19, seed=0, folds=(), tube=False, flower=None, drop=None, lw=5, end=True, start=False, pitch=None, bands=(), base=None, flip=1, tone=0., n=90, edge=True, spine_smooth=True):
    """A knitted band. w: half width at points spread evenly along the way. flower: stitch rows at which a motif starts (counted from the end)."""
    line = resample(curve(spine, n=24), n) if spine_smooth else resample(np.array(spine, float), n)
    t = np.linspace(0, 1, n)
    h = np.interp(t, np.linspace(0, 1, len(w)), w)
    h = cv2.GaussianBlur(h.reshape(-1, 1).astype(F), (0, 0), 2.5, borderType=cv2.BORDER_REPLICATE).ravel()
    nn = normals(line) * flip
    poly = np.r_[line + nn * h[:, None], (line - nn * h[:, None])[::-1]]
    got = pg.fill([poly])
    if got is None:
        return
    if drop:
        pg.cast(got, *drop)
    b = WINE if base is None else base
    b = mix(b, WINE_D, tone)
    W = float(np.mean(h))
    H = pg.relief(got, [(W * (.95 if tube else .45), .8 if tube else .55)], folds)
    c, L = pg.shade(got, H, b, dark=mix(WINE_D, WINE_D2, tone * .5), dark2=WINE_D2, lit=WINE_L, at=(.1, .5, .94), soft=(.07, .06, .08), bumpy=.02, wob=50)
    pg.lay(got, c)
    pg.clip(got)
    # stitches
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    pitch = pitch or 2 * W / cols * .92
    rows = int(seg[-1] / pitch)
    ts = (np.arange(rows) + .5) / rows * seg[-1]
    X = np.c_[np.interp(ts, seg, line[:, 0]), np.interp(ts, seg, line[:, 1])]
    N = np.c_[np.interp(ts, seg, nn[:, 0]), np.interp(ts, seg, nn[:, 1])]
    T = np.c_[N[:, 1], -N[:, 0]] * -flip
    hh = np.interp(ts, seg, h)
    v = (np.arange(cols) + .5) / cols * 2 - 1
    if tube:
        v = np.sin(v * np.pi / 2 * .96)
    leaves, pale = [], []
    motif = {}
    if flower is not None:
        for f0 in flower:
            for k, row in enumerate(FLOWER):
                motif[f0 + k] = row
    for f0 in bands:
        for k, row in enumerate(SAW):
            motif[f0 + k] = row
    dv = 1 / cols
    cosv = np.sqrt(np.maximum(1 - v * v, .06)) if tube else np.ones(cols)
    for i in range(rows):
        row = motif.get(rows - 1 - i)
        a = pitch * .62
        for j in range(cols):
            for sg in (-1, 1):
                q = hh[i] * dv * cosv[j]
                cx = X[i] + N[i] * (hh[i] * v[j] + sg * q * .5)
                d = T[i] * a + N[i] * (sg * q * .42)
                p = N[i] * q * .46
                leaf = np.array([cx - d, cx - d * .3 + p, cx + d * .55 + p * .9, cx + d, cx + d * .55 - p * .9, cx - d * .3 - p])
                (pale if row and j < len(row) and row[j] == '#' else leaves).append(leaf)
    s = pg.s
    g = pg.fill(leaves)
    if g is not None:
        gap = pg.crop(g, (got[0], got[1], got[2].shape[1], got[2].shape[0]))
        if pale:
            gp = pg.crop(pg.fill(pale), (got[0], got[1], got[2].shape[1], got[2].shape[0]))
            pg.lay((got[0], got[1], gp), np.clip(c * 0 + CREAM * (.42 + .62 * np.clip(L, 0, 1))[..., None], 0, 1))
            gap = np.maximum(gap, gp)
        pg.lay((got[0], got[1], 1 - gap), np.array([.55, .45, .52], F), .85, mode='mul')
        hi = np.clip(gap - np.roll(np.roll(gap, max(1, int(2.2 * s)), 0), max(1, int(1.6 * s)), 1), 0, 1)
        pg.lay((got[0], got[1], hi * np.clip(L, 0, 1)), np.array([.30, .17, .15], F), .6, mode='add')
    for f in folds:
        if f[2] < 0:
            pg.pen(f[0], 5, WINE_D2, a=.3, b=.5, alpha=.8)
    pg.unclip()
    if edge:
        for sg in (1, -1):
            e = line + nn * (h * sg)[:, None]
            heavy = 1.2 if (nn[n // 2] * sg) @ pg.light[:2] < 0 else .8
            pg.pen(e, lw * heavy, LINE, a=.02, b=.02, lo=.6, smooth=False)
    if end:
        fringe(pg, line[-1], nn[-1], (line[-1] - line[-4]) / np.linalg.norm(line[-1] - line[-4]), h[-1], seed, W * 1.05)
    return got, line, nn, h


def fringe(pg, p, n, t, h, seed=0, length=110, count=20):
    r = np.random.default_rng(seed + 5)
    order = list(range(count))
    r.shuffle(order)
    for i in order:
        v = (i + .5) / count * 2 - 1
        a = p + n * h * v - t * 6
        L = length * r.uniform(.8, 1.15)
        sw = r.uniform(-.25, .25)
        b = a + t * L * .5 + n * L * sw * .5
        c = a + t * L + n * L * sw + np.array([0, L * .12])
        wd = h / count * 2.5
        q = lockshape([a, b, c], wd, root=.55, peak=.7, tip=2.4)[2]
        g = pg.fill([q])
        pg.lay(g, pg.gradient(g, (a, c, [mix(WINE, WINE_D, r.uniform(0, .5)), mix(WINE_L, WINE, r.uniform(.1, .8))])) if g else WINE)
        pg.pen([a, b, c], 2.2, WINE_D2, alpha=.6)
        pg.outline(q, 2.6, col=LINE)
        k = pg.fill([ell(*(a + t * 13), wd * .52, wd * .42)])
        pg.lay(k, WINE_L if v < .1 else WINE)
        pg.pen(ell(*(a + t * 13), wd * .52, wd * .42), 2.4, LINE, smooth=False, prof=lambda t: t * 0 + 1)


def fur(pg, pts, base, seed=0, size=60, w=17, way=(0, 1), drop=None, edge=True, dark=None, tips=None, dens=1.0, puff=70, spread=.5, folds=()):
    """Fleece or fur: a lit shape covered in short tapering tufts, longer at the rim."""
    r = np.random.default_rng(seed + 70)
    line = curve(pts, True)
    got = pg.fill([line])
    if got is None:
        return
    if drop:
        pg.cast(got, *drop)
    base = np.asarray(base, F)
    dark = base * np.array([.62, .54, .56], F) if dark is None else dark
    tips = np.clip(base * 1.12 + .03, 0, 1) if tips is None else tips
    H = pg.relief(got, puff, folds)
    c, L = pg.shade(got, H, base, dark=dark, at=(.05, .5, .97), soft=(.1, .1, .1), bumpy=.03)
    pg.lay(got, c)
    q = resample(np.r_[line, line[:1]], int(np.linalg.norm(np.diff(line, axis=0), axis=1).sum() / (w * .62)))
    nn = normals(q)
    if np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1]) > 0:
        nn = -nn
    way = np.array(way, float)
    x, y, m = got
    A = np.sum(m) / pg.s ** 2
    inner = []
    lo, hi = line.min(0), line.max(0)
    k = 0
    want = int(np.prod(hi - lo) / (size * w) * 1.6 * dens)
    while k < want:
        k += 1
        p = r.uniform(lo, hi)
        u = pg.to([p])[0]
        i, j = int(u[1]) - y, int(u[0]) - x
        if 0 <= i < m.shape[0] and 0 <= j < m.shape[1] and m[i, j] > .5:
            inner.append((p, L[i, j], k))
    inner.sort(key=lambda q: -q[0][1])
    pg.clip(got)
    for p, l, kk in inner:
        r = np.random.default_rng(kk + seed * 9999)
        d = way + r.normal(0, spread, 2)
        d /= np.linalg.norm(d) + 1e-6
        S = size * r.uniform(.6, 1.15)
        sh = lockshape([p, p + d * S * .5 + r.normal(0, 5, 2), p + d * S + r.normal(0, 8, 2)], w * r.uniform(.6, 1.1), root=.4, peak=.4, n=14)[2]
        col = mix(mix(dark, base, np.clip(l * 1.3, 0, 1)), tips, np.clip((l - .55) * 2, 0, 1) * r.uniform(0, 1))
        if r.random() < .25:
            col = col * .84
        pg.lay(pg.fill([sh]), col, .9)
    pg.unclip()
    r = np.random.default_rng(seed + 71)
    if edge:
        for i in range(len(q) - 1):
            d = nn[i] * .75 + way * .55 + r.normal(0, .2, 2)
            d /= np.linalg.norm(d) + 1e-6
            S = size * r.uniform(.45, .95)
            p = q[i] - nn[i] * w * .9
            sh = lockshape([p, p + d * S * .55, p + d * S + way * 6], w * 1.35, root=.8, peak=.3, n=12)[2]
            side = -(nn[i] @ pg.light[:2])
            col = mix(tips, dark, np.clip(.45 + side * .8, 0, 1))
            pg.lay(pg.fill([sh]), col)
            tip = np.array([p + d * S * .35 + np.array([-d[1], d[0]]) * w * .45, p + d * S * .7 + np.array([-d[1], d[0]]) * w * .3, p + d * S + way * 6])
            pg.pen(tip, 3.2 if side > 0 else 2.2, LINE, a=.6, b=.2, alpha=.75)
    return got


def brass(pg, pts, w=3, seed=0, col=hexc('b28a48'), puff=7, smooth=False, n=8):
    return pg.part(pts, col, puff, w=w, seed=seed, smooth=smooth, dark=hexc('6d4a26'), dark2=hexc('38231a'), lit=hexc('f3dc9a'), at=(.2, .55, .86), bumpy=.02, col=LINE)


def strap(pg, spine, w, col=hexc('4b2f25'), seed=0, drop=(6, 12, 7, (.55, .45, .5), .9), lw=3.6, stitch=True, holes=None, puff=10):
    line = resample(curve(spine), 60)
    poly = ribbon(line, np.full(60, w / 2))
    got, _ = pg.part(poly, col, puff, w=lw, smooth=False, drop=drop, seed=seed, col=LINE, bumpy=.03, lit=mix(col, hexc('b98a68'), .45), at=(.12, .45, .9))
    if stitch:
        nn = normals(line)
        for sg in (1, -1):
            e = resample(line + nn * sg * w * .36, int(np.linalg.norm(np.diff(line, axis=0), axis=1).sum() / 9))
            for i in range(0, len(e) - 1, 2):
                pg.pen([e[i], e[i + 1]], 2.2, hexc('a37c58'), alpha=.7, smooth=False, a=.1, b=.1, lo=.6)
    if holes:
        for t in holes:
            p = line[int(t * 59)]
            pg.lay(pg.fill([ell(*p, w * .09, w * .09)]), LINE)
    return line


def buckle(pg, x, y, w, h, rot=0, seed=0, bar=8):
    with pg.push(x, y, 1, rot):
        o = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
        pg.cast(pg.fill([np.array(o, float)]), 4, 8, 4, (.5, .4, .45), .7)
        for q in (((-w / 2, -h / 2), (w / 2, -h / 2)), ((w / 2, -h / 2), (w / 2, h / 2)), ((w / 2, h / 2), (-w / 2, h / 2)), ((-w / 2, h / 2), (-w / 2, -h / 2)), ((-w * .1, -h / 2), (-w * .1, h / 2))):
            brass(pg, ribbon(np.linspace(q[0], q[1], 10), np.full(10, bar / 2)), 2.4, puff=bar * .5)
        brass(pg, ribbon(np.linspace((-w * .1, 0), (w * .56, 0), 10), np.full(10, bar * .32)), 2, puff=bar * .3)


def glyph(pg, ch, quad, col, alpha=1., font='/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc', index=0, size=220, mode='over'):
    """Set a character or a word into a four-cornered place on the page (corners clockwise from top left)."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(font, size, index=index)
    l, t, r, b = f.getbbox(ch)
    im = Image.new('L', (r - l + 8, b - t + 8), 0)
    ImageDraw.Draw(im).text((4 - l, 4 - t), ch, font=f, fill=255)
    a = np.asarray(im)
    q = pg.to(np.array(quad, float)).astype(np.float32)
    x0, y0 = np.maximum(np.floor(q.min(0)).astype(int) - 2, 0)
    x1, y1 = np.ceil(q.max(0)).astype(int) + 2
    x1, y1 = min(x1, pg.w), min(y1, pg.h)
    if x1 <= x0 or y1 <= y0:
        return
    k = max(1, int(a.shape[1] / max(np.linalg.norm(q[1] - q[0]), 1)))
    if k > 1:
        a = cv2.resize(a, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA)
    src = np.array([[0, 0], [a.shape[1], 0], [a.shape[1], a.shape[0]], [0, a.shape[0]]], np.float32)
    M = cv2.getPerspectiveTransform(src, q - np.array([x0, y0], np.float32))
    m = cv2.warpPerspective(a, M, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_AREA).astype(F) / 255
    pg.lay((int(x0), int(y0), m), col, alpha, mode=mode)


SKIN, SKIN_D, SKIN_D2, SKIN_L = hexc('f3d6c2'), hexc('d49a88'), hexc('a8685f'), hexc('fff0e2')


def finger(pg, spine, w, cut=.5, seed=0, nail=None, glove=None, drop=(5, 9, 6, (.5, .4, .45), .8), ink=.25):
    """A finger in a half glove: leather to the middle joint, skin after it, a clerk's ink on the tip."""
    L = resample(curve(spine), 40)
    t = np.linspace(0, 1, 40)
    nn = normals(L)
    h = w / 2 * np.interp(t, [0, .3, .52, .75, .93, 1], [1, 1.0, 1.04, .92, .72, .3])
    tip = L[-1] + (L[-1] - L[-3]) * .6
    n0 = max(0, int(40 * cut) - 5)      # the skin starts just under the edge of the glove
    poly = np.r_[(L + nn * h[:, None])[n0:], [tip], (L - nn * h[:, None])[n0:][::-1]]
    pg.part(poly, SKIN, w * .5, smooth=False, w=4, drop=drop, dark=SKIN_D, dark2=SKIN_D2, lit=SKIN_L, at=(.0, .4, .97), col=hexc('5a2a28'), grain=.3)
    if ink:
        g = soft(pg, ell(*L[37], w * .34, w * .3), 5)
        pg.clip(pg.fill([poly])); pg.lay(g, hexc('2b2a44'), ink); pg.unclip()
    if nail:
        k, s = nail
        p = L[36] + nn[36] * s * w
        d = L[37] - L[34]; d = d / np.linalg.norm(d)
        o = np.array([p + d * np.cos(a) * w * .26 + nn[36] * np.sin(a) * w * .19 for a in np.linspace(0, 2 * np.pi, 24)])
        pg.lay(pg.fill([o]), hexc('f8dccd')); pg.pen(o, 2.4, hexc('9a5a50'), smooth=False, prof=lambda t: t * 0 + 1, alpha=.8)
    n = int(40 * cut)
    if n > 3:
        g0 = hexc('3f2b26') if glove is None else glove
        hh = h * 1.12 * np.interp(t, [0, .05, .14, 1], [.62, .9, 1, 1])
        P = np.r_[(L + nn * hh[:, None])[:n], (L - nn * hh[:, None])[:n][::-1]]
        got = pg.fill([P])
        pg.lay(got, g0)
        pg.clip(got)
        sg = 1 if nn[n // 2] @ pg.light[:2] < 0 else -1      # the side away from the lamp
        for f, al in ((.95, .45), (.62, .6)):
            pg.lay(pg.fill([np.r_[(L + nn * (hh * 1.2 * sg)[:, None])[:n], (L + nn * (hh * (1 - f) * sg)[:, None])[:n][::-1]]]), hexc('1a1014'), al)
        pg.pen((L - nn * (hh * .48 * sg)[:, None])[2:n - 3], w * .17, hexc('80604f'), a=.4, b=.5, smooth=False, alpha=.75)
        k = max(2, int(n * .55))
        pg.pen([L[k] + nn[k] * hh[k], L[k + 1], L[k] - nn[k] * hh[k]], 3.4, hexc('160c10'), alpha=.7)
        pg.unclip()
        pg.outline(P, 4, col=LINE)
        pg.pen([L[n - 3] + nn[n - 3] * h[n - 3], L[n - 3] - nn[n - 3] * h[n - 3]], 3, hexc('a37c58'), alpha=.6)
