"""The clerk, small. Units: he is about 2.75 high. In his own space he faces -y, up is z, his right is -x."""
import sys
from cel import *

# ---- colours: five, and brass ----
HIP, LIFT = .74, .13      # where the legs begin, and how much longer they are than the body was drawn for
HAIR, HAIR_S, HAIR_L = '#4d352c', '#2c1d1e', '#7d5a45'
FUR, FUR_S, FUR_L = '#7a6253', '#4e3d39', '#bfa88f'
SKIN, SKIN_S = '#f7dccb', '#dba593'
WINE, WINE_S = '#a12a3c', '#691828'
COAT, COAT_S = '#8d7f66', '#5c5147'
CREAM, CREAM_S = '#e9dfca', '#b3a08e'
DARK, DARK_S = '#3b3335', '#262024'
BOOT, BOOT_S = '#5b4032', '#3a2725'
STEEL, STEEL_S = '#dfe3e6', '#98a0ab'
BRASS, BRASS_S = '#d0a656', '#8a6233'

HC = np.array([0, .0, 2.085]); HR = np.array([.430, .432, .432])          # the skull


def dirs(a, e): return np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], -1)


def skull(a, e, extra=0.):
    """Surface of the head: round above, below the cheekbones a jaw with corners and a chin that has some width."""
    a, e = np.asarray(a, float), np.asarray(e, float); d = dirs(a, e); h = np.sin(e); c = np.cos(e) + 1e-9; front = np.clip(np.cos(a) * 1.6 + .55, 0, 1); front = front * front * (3 - 2 * front)
    jaw = np.interp(-h, [-1, 0, .22, .44, .62, .78, .91, .97, 1.0], [0, .985, .950, .885, .775, .610, .415, .24, .0]) / np.where(h < 0, c, 1); jaw = np.where(h < 0, jaw, 1.); jaw = np.minimum(jaw, 1.9)
    k = 1 + (jaw - 1) * front; P = d * HR * (1 + np.asarray(extra, float)[..., None]); P[..., 0] *= k * (1 - .04 * np.clip(-h, 0, 1)); P[..., 1] *= np.where(np.cos(a) > 0, k * (1 - .045 * (1 - np.clip(-h, 0, 1))), k)
    P[..., 2] *= 1 + .085 * np.clip(-h, 0, 1) ** 1.5 * front
    P[..., 1] -= .022 * front * np.exp(-((h + .82) / .22) ** 2) * np.clip(np.cos(a), 0, 1) ** 2          # the chin comes forward a little
    return HC + P


def lock(sc, mat, a, e, w, th=.075, lift=(.05, .10, .06), flick=0., n=26, group='lock', sharp=1.0, twist=0., peak=.35, xf=None, sway=None):
    """One lock of hair lying on the head: a, e = angle and height at three points along it (degrees)."""
    A = np.radians(a); E = np.radians(e); t = np.linspace(0, 1, n)
    q = lambda P: P[0] * (1 - t) ** 2 + 2 * (P[1] * 2 - (P[0] + P[2]) / 2) * t * (1 - t) + P[2] * t ** 2
    aa, ee = q(A), q(E); L = np.interp(t, [0, .5, 1], lift) + flick * t ** 3
    P = np.stack([skull(aa[i], ee[i], L[i]) for i in range(n)]); O = unit((P - HC) / HR)
    if sway is not None: P = P + np.outer(t ** 2, sway)
    T = unit(np.gradient(P, axis=0)); S = unit(np.cross(T, O)); O2 = np.cross(S, T)
    prof = np.minimum(1, (.45 + .55 * np.sin(np.clip(t / peak, 0, 1) * np.pi / 2))) * np.where(t < peak, 1, np.clip((1 - t) / (1 - peak), 0, 1) ** (.62 / sharp)) + 1e-4
    ang = np.linspace(0, 2 * np.pi, 18, endpoint=False); c, s = np.cos(ang), np.sin(ang)
    W, Hh = w * prof, th * prof ** .8
    G = P[:, None] + S[:, None] * (c[None, :, None] * W[:, None, None]) + O2[:, None] * ((np.sign(s) * np.abs(s) ** .8)[None, :, None] * Hh[:, None, None])
    cen = P[:, None]
    sc.grid(G, mat, group, closed_u=True, xf=xf, normals=lambda Q, N: N * (1 if (N * (Q - cen)).sum() > 0 else -1) * .55 + unit(Q - HC) * .45)


def blob(sc, c, r, mat, group, xf=None, n=20, m=28, R=None, **kw):
    e, a = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, n), np.linspace(0, 2 * np.pi, m, endpoint=False), indexing='ij')
    P = np.stack([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)], -1) * np.asarray(r)
    if R is not None: P = P @ R.T
    sc.grid(P + np.asarray(c), mat, group, closed_u=True, xf=xf, **kw)


def patch(sc, up, lo, mat, group, lift, xf, n=28, m=8):
    """A flat shape laid on the face, between an upper and a lower edge given as (across, height) in degrees."""
    U, L = spline([(x, y, 0) for x, y in up], n), spline([(x, y, 0) for x, y in lo], n); t = np.linspace(0, 1, m)[:, None, None]
    Q = np.radians(U[None] * (1 - t) + L[None] * t); P = skull(Q[..., 0], Q[..., 1], lift)
    sc.grid(P, mat, group, xf=xf, cast=False, normals=lambda P, N: unit(P - HC))


def clump(sc, mat, pts, w, th=.06, group='hair', n=30, peak=.40, tip=.55, root=.55, xf=None, sway=None, cast=True):
    """A thick strand that may wave and hook. pts: (angle, height, lift) in degrees and head radii."""
    P0 = np.stack([skull(np.radians(a), np.radians(e), l) for a, e, l in pts]); P = spline(P0, n); t = np.linspace(0, 1, n)
    if sway is not None: P = P + np.outer(t ** 2, sway) * .7
    O = unit((P - HC) / HR); T = unit(np.gradient(P, axis=0)); S = unit(np.cross(T, O)); O2 = np.cross(S, T)
    prof = np.where(t < peak, root + (1 - root) * np.sin(np.clip(t / peak, 0, 1) * np.pi / 2), np.clip((1 - t) / (1 - peak), 0, 1) ** tip) + 1e-4
    ang = np.linspace(0, 2 * np.pi, 18, endpoint=False); c, s_ = np.cos(ang), np.sin(ang); G = P[:, None] + S[:, None] * (c[None, :, None] * (w * prof)[:, None, None]) + O2[:, None] * ((np.sign(s_) * np.abs(s_) ** .8)[None, :, None] * (th * prof ** .8)[:, None, None]); cen = P[:, None]
    sc.grid(G, mat, group, closed_u=True, xf=xf, cast=cast, normals=lambda Q, N: N * (1 if (N * (Q - cen)).sum() > 0 else -1) * .62 + unit(Q - HC) * .38)


def flatpatch(sc, x, U, L, mat, group, lift, xf, m=7):
    """A flat shape on the face given as columns: across x, from L up to U (degrees)."""
    t = np.linspace(0, 1, m)[:, None]; A = np.radians(np.broadcast_to(x, (m, len(x)))); E = np.radians(U[None] * (1 - t) + np.minimum(L, U)[None] * t)
    sc.grid(skull(A, E, lift), mat, group, xf=xf, cast=False, normals=lambda P, N: unit(P - HC))


def ear(sc, sd, xf):
    """A dormouse's ear: thin, round, set wide on the head."""
    base = skull(np.radians(52 * sd), np.radians(50), .15); up_ = unit(np.array([.60 * sd, .06, .80])); fw = unit(np.array([.42 * sd, -1., .10])); fw = unit(fw - up_ * (fw @ up_)); sdv = np.cross(up_, fw)
    r = np.linspace(0, 1, 12)[:, None]; th = np.linspace(0, 2 * np.pi, 44, endpoint=False)[None]; W, Hh = .122, .146; X = r * np.cos(th) * W * (1 - .08 * np.sin(th)) * (1 - .42 * np.clip(-np.sin(th), 0, 1) ** .8); Z = r * np.sin(th) * Hh; Y = -.050 * (1 - r ** 2) * np.ones_like(th)
    G = base + up_ * .158 + sdv * X[..., None] + up_ * Z[..., None] + fw * Y[..., None]
    def inner(u, v, b, s_): k = v > .74; b[k] = hexc(FUR); s_[k] = hexc(FUR_S); k = (v < .74) & (v > .64); b[k] = hexc('#9c6d61'); s_[k] = hexc('#6f4844')
    sg = lambda P, N: N * (1 if (N * fw).sum() > 0 else -1)
    sc.grid(G, Mat('#b98578', '#855650', th=.0, paint=inner), 'ear%d' % sd, closed_u=True, xf=xf, cast=False, normals=sg)
    sc.grid(G - fw * .026 * (1 - r[..., None] ** 4), Mat(FUR, FUR_S, th=.05), 'ear%d' % sd, closed_u=True, xf=xf, cast=False, normals=lambda P, N: -sg(P, N))



def head(sc, xf, open_=1., look=(0, 0), sway=(0, 0, 0), brow=0., smile=1.):
    def jawline(u, v, b, s_):
        a, e = np.abs(u * 360 - 180), v * 180 - 90; k = a > np.interp(e, [-90, -72, -60, -48, -36, -24, -12], [8, 34, 50, 61, 68, 72, 75]); b[k] = hexc(SKIN_S); s_[k] = hexc('#b97f73')
    skin = Mat(SKIN, SKIN_S, th=-.42, paint=jawline, recv=lambda u, v: (u * 360 - 180 < 34) | (v * 180 - 90 > 20))      # curls shade the brow, not the temple
    e, a = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 90), np.linspace(-np.pi, np.pi, 110, endpoint=False), indexing='ij')
    sc.grid(skull(a, e), skin, 'skin', closed_u=True, xf=xf, cast=False, normals=lambda P, N: unit((P - HC) / HR))
    sc.grid(HC + (skull(a, e) - HC) * .86, skin, 'skin', closed_u=True, xf=xf)      # inside: only throws the shadow
    flat = lambda c: Mat(c, c, lit=False, recv=False); two = lambda c, s: Mat(c, s, lit=False, recv=True); LASH = '#26181a'
    cur = lambda pts: (lambda P: (lambda x: np.interp(x, P[:, 0], P[:, 1])))(spline([(x, y, 0) for x, y in pts], 80))
    # ---- eyes: still large, but level and lidded; the iris is cut above and below ----
    for sd in (-1, 1):
        cx, cy, w, h = 24.0 * sd, -13.5, 11.6, 9.0; o = np.clip(open_, 0, 1); X = lambda q: cx + sd * q * w
        lidU = cur([(-1.0, -.16), (-.66, .46), (-.05, .66), (.58, .62), (1.04, .22)]); lidL = cur([(-1.0, -.16), (-.60, -.80), (.05, -.98), (.62, -.80), (1.04, .22)])
        up = lambda q: cy + h * (lidL(q) + (lidU(q) - lidL(q)) * o); lo = lambda q: cy + h * lidL(q)
        if o > .2:
            q = np.linspace(-1, 1.04, 50); flatpatch(sc, X(q), up(q), lo(q), two('#f8f0ea', '#dfc9c1'), 'skin', .004, xf)
            ix, iy = .02 + look[0] * sd / w, .02 + look[1] / h
            def disc(rx, ry, dx, dy, col, lift, two_=None):
                q = np.linspace(ix + dx - rx, ix + dx + rx, 44); s_ = np.sqrt(np.clip(1 - ((q - ix - dx) / rx) ** 2, 0, 1)); q = np.clip(q, -.99, 1.03); U = np.minimum(cy + h * (iy + dy + ry * s_), up(q)); L_ = np.maximum(cy + h * (iy + dy - ry * s_), lo(q) + .3); flatpatch(sc, X(q), np.maximum(U, L_), L_, flat(col), 'skin', lift, xf)
            disc(.62, 1.06, 0, .06, '#20392f', .007); disc(.50, .90, 0, .0, '#4a7a5d', .010); disc(.40, .40, 0, -.50, '#8ab98a', .012); disc(.235, .42, 0, .06, '#13201c', .014); disc(.140, .215, -.22 * sd - .05, .36, '#ffffff', .017)
        q = np.linspace(-1.08, 1.30, 60); Q = np.clip(q, -1, 1.04); T0 = np.interp(q, [-1.08, -.7, .0, .70, 1.05, 1.24], [.3, 1.8, 2.9, 3.2, 2.0, .2]); drop = np.clip(q - 1.04, 0, 1) * -5.
        flatpatch(sc, X(q), up(Q) + T0 + drop, up(Q) - .5 + drop, flat(LASH), 'skin', .015, xf)
        q = np.linspace(-.15, 1.0, 24); flatpatch(sc, X(q), lo(q) + .5, lo(q) + .2 - 1.1 * np.sin((q + .15) / 1.15 * np.pi) ** .7, flat('#6d3f3b'), 'skin', .012, xf)
        # ---- brows: straight, strong, close to the eye ----
        q = np.linspace(-1.12, 1.36, 60); mid = cy + 13.6 + brow + 1.7 * np.sin((q + 1.08) * 1.05) - 1.6 * np.clip(q - .55, 0, 1); tk = np.interp(q, [-1.12, -1.02, -.7, .1, .8, 1.36], [.7, 1.7, 2.45, 2.35, 1.5, .08]); flatpatch(sc, X(q), mid + tk, mid - tk, flat(HAIR_S), 'skin', .012, xf)
    # ---- nose, mouth, moles ----
    q = np.linspace(0, 1, 20); flatpatch(sc, -.6 + 3.2 * q, -27.6 + 1.5 * np.sin(q * np.pi), -27.6 - .5 * np.sin(q * np.pi), flat('#c98f7e'), 'skin', .010, xf)
    q = np.linspace(-1, 1, 50); m = -39.0 + smile * (1.5 * np.abs(q) ** 1.8 + .7 * q); tk = np.interp(np.abs(q), [0, .6, .9, 1], [.72, .80, .72, .1]); flatpatch(sc, q * 10.5 + .8, m + tk, m - tk, flat('#7a3d3b'), 'skin', .010, xf)
    for x, y, r in ((-12.0, -28.0, .85), (15.5, -44.0, .85)): t = np.linspace(-1, 1, 20); c = np.sqrt(np.clip(1 - t * t, 0, 1)); flatpatch(sc, x + t * r * 1.15, y + c * r, y - c * r, flat('#9a6656'), 'skin', .011, xf)
    # ---- hair: short at the sides, thick waves on top, dark between them ----
    def band(u, v, n, dark): x, top = np.cos(2 * np.pi * u), np.sin(2 * np.pi * u) > 0; lo = .27 + .075 * np.abs(x - .1); return top & (v > lo) & (v < lo + .070 * np.clip(1.15 - np.abs(x), 0, 1)) & ~dark, hexc(HAIR_L)
    def under(u, v, b, s_): k = (v > .42) | (np.abs(u * 360 - 180) > 115); b[k] = hexc(HAIR); s_[k] = hexc(HAIR_S)      # dark only behind the fringe and at the sides
    hm, hb, hd = Mat(HAIR, HAIR_S, th=.10), Mat(HAIR, HAIR_S, th=.10, spec=band), Mat(HAIR_S, '#20151a', th=-.2, paint=under, recv=False); k = dict(xf=xf, sway=np.asarray(sway, float))
    n, m = 34, 80; aa = np.linspace(-np.pi, np.pi, m, endpoint=False); lowe = np.radians(np.interp(np.degrees(np.abs(aa)), [0, 30, 46, 54, 60, 70, 84, 104, 130, 180], [44, 42, 32, 10, -14, -26, -22, -30, -46, -52]))
    v = np.linspace(0, 1, n)[:, None]; E = lowe[None] * (1 - v) + np.pi / 2 * v; A = np.broadcast_to(aa, E.shape)
    sc.grid(skull(A, E, .03 + .07 * np.clip(np.sin(E), 0, 1) ** .8), hd, 'hair', closed_u=True, xf=xf, cast=False, normals=lambda P, N: unit(P - HC))
    r = np.random.default_rng(12)
    # sides and back: short, laid down and back, ending in points
    for sd in (-1, 1):
        for a, e, dl, w in ((57, 32, -.1, .062), (60, 12, .0, .060), (63, -8, .1, .052), (74, 34, .3, .076), (78, 14, .3, .076), (80, -6, .2, .066), (90, 24, .5, .080), (94, 4, .5, .078), (100, 36, 1, .088), (106, 18, 1, .088), (110, 2, 1, .084), (126, 34, 1, .092), (132, 14, 1, .092), (138, -4, 1, .088), (148, 26, 1, .100), (152, 4, 1, .098), (156, -16, .8, .094), (168, 14, .6, .100), (172, -8, .5, .098), (176, -26, .3, .092), (140, -26, .8, .088), (118, -14, .8, .084), (160, -32, .4, .088)):
            j = r.uniform(-3, 3); clump(sc, hm, [(sd * a, e + 10, .045), (sd * (a + 3 * dl), e + 1, .085), (sd * (a + 7 * dl + j), e - 10, .083), (sd * (a + 10 * dl + j), e - 21, .050)], w, .032, peak=.45, tip=.8, cast=False, **k)
    # crown and top: big S-shaped waves that break the outline
    for pts, w in (
            ([(150, 74, .16), (156, 56, .27), (146, 42, .25), (156, 30, .18), (172, 25, .22)], .125), ([(-150, 74, .16), (-144, 56, .28), (-155, 42, .25), (-145, 30, .18), (-128, 25, .23)], .120),
            ([(180, 80, .18), (172, 58, .30), (184, 42, .28), (176, 26, .19), (164, 18, .19)], .135), ([(-176, 78, .17), (-166, 50, .27), (-176, 34, .25), (-168, 18, .17), (-158, 10, .16)], .125), ([(140, 60, .16), (132, 42, .25), (142, 27, .22), (134, 12, .13), (124, 6, .12)], .110), ([(-138, 60, .16), (-130, 42, .25), (-140, 27, .22), (-132, 12, .13), (-122, 6, .12)], .110),
            ([(108, 74, .16), (112, 57, .28), (101, 43, .26), (110, 30, .17), (126, 26, .21)], .118), ([(-104, 72, .16), (-108, 55, .27), (-97, 42, .25), (-107, 29, .16), (-123, 25, .20)], .116),
            ([(76, 74, .17), (82, 57, .30), (70, 43, .27), (78, 31, .17), (92, 28, .19)], .112), ([(-74, 74, .17), (-80, 57, .29), (-67, 43, .26), (-76, 31, .16), (-90, 28, .19)], .110),
            ([(-165, 84, .20), (-50, 82, .37), (-14, 68, .36), (-30, 57, .30), (-24, 50, .31)], .118), ([(165, 84, .20), (64, 80, .38), (42, 66, .38), (58, 55, .32), (74, 51, .36)], .118), ([(-120, 82, .20), (-92, 70, .35), (-68, 60, .33), (-84, 50, .28), (-102, 48, .33)], .108),
            ([(120, 82, .22), (112, 70, .37), (94, 60, .34), (108, 52, .30), (124, 52, .37)], .100)):
        clump(sc, hm, pts, w, .070, peak=.45, tip=.75, cast=abs(pts[1][0]) > 100, **k)
    for pts, w in (([(20, 78, .30), (-6, 74, .42), (-26, 72, .43), (-34, 66, .37)], .040), ([(60, 78, .30), (84, 72, .43), (104, 66, .45), (100, 60, .39)], .038), ([(-100, 64, .26), (-116, 56, .37), (-130, 50, .37), (-124, 45, .30)], .036)):
        clump(sc, hm, pts, w, .024, peak=.4, tip=.8, cast=False, **k)
    for pts, w in (([(-70, 86, .30), (-48, 74, .36), (-37, 62, .33), (-42, 50, .25)], .100), ([(40, 88, .34), (16, 81, .40), (3, 70, .385), (9, 59, .30)], .098), ([(52, 82, .33), (40, 72, .39), (32, 62, .36), (38, 52, .28)], .085)):
        clump(sc, hm, pts, w, .060, peak=.45, tip=.75, cast=False, **k)
    # the fringe: curls that hook over the forehead, longest on his left
    for pts, w in (
            ([(-58, 60, .17), (-52, 44, .235), (-60, 28, .21), (-60, 14, .14), (-50, 6, .11)], .098),
            ([(-40, 64, .19), (-32, 48, .26), (-42, 32, .245), (-40, 19, .18), (-29, 13, .16)], .102),
            ([(-20, 68, .20), (-10, 52, .275), (-21, 37, .265), (-18, 25, .20), (-7, 20, .18)], .100),
            ([(10, 68, .20), (2, 53, .28), (14, 38, .275), (14, 23, .21), (3, 15, .19)], .100),
            ([(48, 64, .19), (56, 46, .26), (46, 30, .25), (49, 14, .175), (38, 5, .16)], .104),
            ([(26, 66, .21), (38, 50, .285), (27, 34, .28), (32, 17, .205), (20, 7, .19)], .106)):
        clump(sc, hb, pts, w, .062, peak=.42, tip=.80, cast=pts[0][0] < 45, **k)
    clump(sc, hb, [(66, 60, .17), (60, 42, .235), (68, 26, .21), (64, 10, .13), (54, 4, .11)], .096, .062, peak=.42, tip=.80, cast=False, **k)
    for sd in (-1, 1): ear(sc, sd, xf)


def brush_tail(sc, L, r, tilt=0.):
    """A dormouse's tail: thick, soft, paler underneath."""
    n = len(L); t = np.linspace(0, 1, n); R_ = r * np.interp(t, [0, .10, .28, .52, .74, .90, 1], [.36, .54, .86, 1.0, .92, .60, .16]); T = unit(np.gradient(L, axis=0)); Z = np.array([0, 0, 1.]); S = unit(np.cross(T, Z + 1e-3)); O = np.cross(S, T)
    base = Mat(FUR, FUR_S, th=.02); pale = Mat(FUR_L, '#9b877a', th=.02); sc.grid(tube(L, R_ * .92, 26, up=O, caps=True), base, 'tail_', closed_u=True)
    rr = np.random.default_rng(4); rows = 11; _tip(sc, L, R_, S, O, T, base)
    for i in range(rows):
        f = .04 + .80 * i / (rows - 1); j = int(f * (n - 1)); m = 9; ph = (i % 2) * .5
        for q in range(m):
            th = 2 * np.pi * (q + ph) / m; d = S[j] * np.cos(th) + O[j] * np.sin(th); ln = (R_[j] * 1.55 + .05) * rr.uniform(.85, 1.2); p0 = L[j] + d * R_[j] * .62; j2 = min(n - 1, j + 6); dr = unit(T[j2] + d * (.50 - .26 * f))
            P = spline(np.stack([p0, p0 + dr * ln * .5 + d * .020, p0 + dr * ln + d * .004]), 12); w = R_[j] * .44; tt = np.linspace(0, 1, 12); pr = np.where(tt < .35, .7 + .3 * tt / .35, np.clip((1 - tt) / .65, 0, 1) ** .8) + 1e-3
            G = tube(P, w * pr, 10, up=d, flat=.40, caps=False); sc.grid(G, base, 'tail_', closed_u=True, normals=lambda Q, N, j=j, d=d: 0 * N + d)


def _tip(sc, L, R_, S, O, T, base):
    """The end of the plume: a few long tufts that close to one soft point."""
    for q, (f, ln, sp) in enumerate(((.70, .40, .9), (.74, .36, -.9), (.78, .36, .5), (.80, .33, -.5), (.84, .33, .15), (.84, .30, -.15))):
        j = int(f * (len(L) - 1)); w_ = R_[int(.70 * (len(L) - 1))]; side = S[j] * sp * .0 + O[j] * sp; p0 = L[j] + side * w_ * .42; e = L[-1] + T[-1] * (.10 - .10 * abs(sp)) + side * w_ * .22
        P = spline(np.stack([p0, (p0 + e) / 2 + side * w_ * .20, e]), 16); tt = np.linspace(0, 1, 16); G = tube(P, w_ * .62 * np.where(tt < .3, .8 + .2 * tt / .3, np.clip((1 - tt) / .7, 0, 1) ** .9) + 1e-3, 14, up=S[j], flat=.75, caps=False); sc.grid(G, base, 'tail_', closed_u=True, normals=lambda Q, N, P=P: N * (1 if (N * (Q - P[:, None])).sum() > 0 else -1))


def scarf(sc, xf, tails=()):
    def creases(k):
        def paint(u, v, b, s_):      # u runs round the roll, v round the neck (0 = front)
            for c0, amp, ph, w0, lo, hi in k:
                x = v - .5; t = np.clip((x - lo) / (hi - lo), 0, 1); c = c0 + amp * np.sin(x * 6.28 + ph); q = (x > lo) & (x < hi) & (np.abs((u - c + .5) % 1 - .5) < w0 * np.sin(t * np.pi)); b[q] = hexc(WINE_S); s_[q] = hexc('#4b101d')
        return paint
    # two thick turns, the upper one high enough to cover the mouth
    def turn(z, rx, ry, r, tilt, seed, grp, front, k):
        a = np.linspace(-np.pi, np.pi, 84, endpoint=False); th = np.linspace(0, 2 * np.pi, 22, endpoint=False)
        fr = .5 + .5 * np.cos(a); R = r * (1 + front * fr) * (1 + .035 * np.sin(5 * a + seed))
        C = np.stack([np.sin(a) * rx, -np.cos(a) * ry, z + tilt * fr + .012 * np.sin(3 * a + seed)], -1); O = np.stack([np.sin(a), -np.cos(a), 0 * a], -1)
        # folds: shallow channels that wind slowly round the roll
        G = np.zeros((84, 22, 3))
        for j, t in enumerate(th):
            f = 1 - .055 * np.exp(-((np.angle(np.exp(1j * (t - .55 - .55 * np.sin(a + seed)))) / .20) ** 2)) - .05 * np.exp(-((np.angle(np.exp(1j * (t + .35 - .5 * np.cos(a * 1 + seed)))) / .18) ** 2))
            G[:, j] = C + O * (np.cos(t) * R * f * .92)[:, None] + np.array([0, 0, 1]) * (np.sin(t) * R * f * 1.05)[:, None]
        sc.grid(G, Mat(WINE, WINE_S, th=.05, paint=creases(k)), grp, closed_u=True, closed_v=True, xf=xf, normals=lambda P, N: N * (1 if (N * (P - C[:, None])).sum() > 0 else -1))
    turn(1.385, .255, .235, .155, -.045, .4, 'scarf1', .16, [(.09, .06, .3, .016, -.20, .10), (.96, .05, 1.8, .013, -.05, .24)])
    turn(1.520, .262, .262, .114, -.075, 2.1, 'scarf2', .16, [(.10, .07, 2.6, .017, -.06, .26), (.02, .06, .4, .014, -.28, .02)])
    for i, (L, w) in enumerate(tails):
        n = len(L); t = np.linspace(0, 1, n)
        def stripes(u, v, b, s):
            for lo, hi in ((.80, .835), (.86, .895)): k = (v > lo) & (v < hi); b[k] = hexc(CREAM); s[k] = hexc(CREAM_S)
        G = tube(L, w * (.72 + .28 * np.minimum(1, t * 2.2)), 18, up=(0, 1, .15), flat=.20, caps=False, power=.8)
        sc.grid(G, Mat(WINE, WINE_S, th=.0, paint=stripes), 'tail%d' % i, closed_u=True)
        T = unit(L[-1] - L[-3]); S = unit(np.cross(T, [0, 1, .15]))
        for j in range(6):
            o = L[-1] + S * w * (-.80 + j * .32); sc.grid(tube(np.stack([o - T * .02, o + T * .05, o + T * .115 + S * .01 * (j - 2.5)]), [w * .15, w * .15, w * .09], 8, up=(0, 1, .15)), Mat(WINE, WINE_S), 'fr%d%d' % (i, j), closed_u=True)


def limb(sc, a, b, c, r, mat, group, n=22, up=(0, 1, 0), caps=True):
    out = b - (a + c) / 2; b = b - out * .22 * min(1, np.linalg.norm(out) / .2); L = spline([a, a * .5 + b * .5 + out * .10, b, b * .5 + c * .5 + out * .08, c], n)
    sc.grid(tube(L, np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r), 20, up=up, caps=caps), mat, group, closed_u=True); return L


def two_bone(a, c, l1, l2, pole):
    d = c - a; D = min(np.linalg.norm(d), (l1 + l2) * .998); u = unit(d); x = (l1 ** 2 - l2 ** 2 + D ** 2) / (2 * D); h = np.sqrt(max(l1 ** 2 - x ** 2, 0)); p = np.asarray(pole, float); p = unit(p - u * (p @ u))
    return a + u * x + p * h, a + u * D


REST = dict(root=(0, .02, -.055), hip=-14., spine=-20., lean=7., side=0., head=(-1, 0, -8),
            footR=(-.23, .17, -42), footL=(.17, -.20, 8), handR=(-.45, .06, .95), handL=(.25, -.36, 1.06), blade=(-.60, .72, -.35), edge=(0, 0, 1.), open=1., squash=0.)


def build(p, tails=None, hem=(0, 0), twist=0., sway=(0, 0, 0), yaw=0.):
    p = {**REST, **p}; sc = Scene(); Z = np.array([0, 0, 1.]); X = np.array([1., 0, 0])
    Y = rot(Z, yaw); root = Y @ np.array(p['root'], float)
    Rh = Y @ rot(Z, p['hip']); Rt = Y @ rot(Z, p['spine']) @ rot(X, p['lean']) @ rot(np.array([0, 1., 0]), p['side'])
    hipc = root + np.array([0, 0, HIP + LIFT]); tor = lambda q: hipc + Rt @ (np.asarray(q, float) - np.array([0, 0, HIP]))
    txf = (Rt, hipc - Rt @ np.array([0, 0, HIP]))
    neck = tor((0, .0, 1.50)); hx, hy, hz = p['head']; Rhd = Y @ rot(Z, hz) @ rot(X, hx) @ rot(np.array([0, 1., 0]), hy); hxf = (Rhd, neck - Rhd @ np.array([0, 0, 1.50]))
    # ---- legs and boots ----
    tm, bm = Mat(DARK, DARK_S, th=.10), Mat(BOOT, BOOT_S, th=.10)
    LEGS = []
    for nm, sd in (('footR', -1), ('footL', 1)):
        fx, fy, turn = p[nm][:3]; fz = p[nm][3] if len(p[nm]) > 3 else 0.; heel = p[nm][4] if len(p[nm]) > 4 else 0.
        Rz_ = Y @ rot(Z, turn); Rf = Rz_ @ rot(X, heel); pv = np.array([0, -.15, 0]); base = Y @ np.array([fx, fy, 0]) + np.array([0, 0, fz]) + Rz_ @ pv - Rf @ pv; ank = base + Rf @ np.array([0, .03, .155])
        hp = hipc + Rh @ np.array([.115 * sd, 0, -.03]); kn, an = two_bone(hp, ank, .385, .385, Rf @ np.array([0, -1., .1]))
        limb(sc, hp, kn, an, [.122, .114, .100, .094, .088], tm, 'leg' + nm); LEGS += [(hp, kn, .122, .100), (kn, an, .100, .125)]
        # boot: shaft with a turned top, then the foot
        s0 = an + (kn - an) * .62; sc.grid(tube(np.stack([an - (kn - an) * .1, an + (kn - an) * .2, s0]), [.098, .104, .122], 22, caps=False), bm, 'shaft' + nm, closed_u=True)
        sc.grid(tube(np.stack([s0 - (kn - an) * .10, s0, s0 + (kn - an) * .05]), [.128, .134, .130], 22, caps=True), Mat('#76563f', '#4d352b'), 'cuffb' + nm, closed_u=True)
        ft = np.stack([ank + Rf @ np.array(q, float) for q in ((0, .055, -.07), (0, -.02, -.055), (0, -.12, -.082), (0, -.20, -.092))]); sc.grid(tube(ft, [.088, .100, .097, .078], 22, up=Rf @ np.array([0, 0, 1.]), flat=.80), bm, 'foot' + nm, closed_u=True)
        so = np.stack([ank + Rf @ np.array(q, float) for q in ((0, .062, -.135), (0, -.08, -.135), (0, -.21, -.135))]); sc.grid(tube(so, [.090, .104, .086], 22, up=Rf @ np.array([0, 0, 1.]), flat=.22), Mat('#2b1f20', '#1d1517'), 'sole' + nm, closed_u=True)
    # ---- coat ----
    trim = lambda lo, hi: None
    def skirt_paint(u, v, b, s):
        k = (v > .885) & (v < .925); b[k] = hexc(CREAM); s[k] = hexc(CREAM_S)
        k = ((u < .022) | (u > .978)); b[k] = hexc(COAT_S); s[k] = hexc('#443b36')
    n, m = 22, 74; v = np.linspace(0, 1, n); gap = .36; a = np.linspace(gap, 2 * np.pi - gap, m); G = np.zeros((n, m, 3)); hx_, hy_ = hem
    for i, t in enumerate(v):
        op = gap * (1 - .55 * t * 0) * (.35 + .95 * t); aa = np.linspace(op, 2 * np.pi - op, m); rx, ry = np.interp(t, [0, .25, 1], [.215, .285, .43]), np.interp(t, [0, .25, 1], [.170, .235, .40])
        w = 1 + .045 * t * np.sin(aa * 7 + .6) ; Q = np.stack([np.sin(aa) * rx * w, -np.cos(aa) * ry * w, np.minimum(.92, .92 - (.64 + .19 * np.clip(-np.cos(aa) * .5 + .5, 0, 1) ** 2) * t)], -1)
        q = (Q - np.array([0, 0, .92])) @ (Rt * (1 - t) + rot(Z, twist * t) @ Rh * t).T; G[i] = hipc + Rt @ np.array([0, 0, .18]) + q + np.array([hx_, hy_, 0.02 * abs(hx_)]) * t ** 1.6
    axis = hipc * [1, 1, 0]
    for _ in range(5):               # the cloth lies on the legs, never in them
        for A_, B_, ra, rb in LEGS:
            d_ = B_ - A_; tt = np.clip(((G - A_) @ d_) / (d_ @ d_), 0, 1.1); c_ = A_ + tt[..., None] * d_; o_ = G - c_; dist = np.linalg.norm(o_, axis=-1); need = ra + (rb - ra) * tt + .042
            rad = unit(G * [1, 1, 0] - axis); side_ = unit(o_ * [1, 1, 0]); out_ = unit(rad + .8 * side_ * np.clip((side_ * rad).sum(-1) * 1.5, 0, 1)[..., None]); G = G + out_ * np.clip(need - dist, 0, None)[..., None]
        G[2:-1] = G[2:-1] * .7 + .3 * (G[1:-2] + G[3:]) / 2; G[1:, 1:-1] = G[1:, 1:-1] * .7 + .3 * (G[1:, :-2] + G[1:, 2:]) / 2
    for _ in range(4): G[2:-1] = G[2:-1] * .5 + .25 * (G[1:-2] + G[3:]); G[2:, 1:-1] = G[2:, 1:-1] * .5 + .25 * (G[2:, :-2] + G[2:, 2:])
    sc.grid(G, Mat(COAT, COAT_S, th=.08, paint=skirt_paint, back=(WINE_S, '#430f1c')), 'skirt', normals=lambda P, N: N * (1 if (N * (P - P.mean(1, keepdims=True))).sum() > 0 else -1))
    def body_paint(u, v, b, s):
        k = np.abs(u - .25) < .012; b[k] = hexc(COAT_S); s[k] = hexc('#443b36')
    zz = np.array([.86, .95, 1.06, 1.20, 1.33, 1.42, 1.47]); r = np.array([.222, .212, .228, .264, .280, .225, .12]); L = np.stack([0 * zz, 0 * zz, zz], -1); L2 = spline(L, 26); rr = np.interp(L2[:, 2], zz, r)
    ang = np.linspace(0, 2 * np.pi, 40, endpoint=False); B = L2[:, None] + np.stack([np.cos(ang)[None] * rr[:, None], -np.sin(ang)[None] * rr[:, None] * .80, 0 * rr[:, None] * ang[None]], -1)
    sc.grid(B, Mat(COAT, COAT_S, th=.08, paint=body_paint), 'torso', closed_u=True, xf=txf, normals=lambda P, N: N * (1 if (N * (P - L2[:, None])).sum() > 0 else -1))
    def ring(z, rx, ry, h, d, mat, g, tilt=0.):
        q = np.linspace(0, 2 * np.pi, 48, endpoint=False); th = np.linspace(0, 2 * np.pi, 10, endpoint=False); C = np.stack([np.cos(q) * rx, -np.sin(q) * ry, z + tilt * np.cos(q)], -1); O = unit(np.stack([np.cos(q) / rx, -np.sin(q) / ry, 0 * q], -1))
        sg = lambda x: np.sign(x) * np.abs(x) ** .5
        sc.grid(C[:, None] + O[:, None] * (sg(np.cos(th)) * d)[None, :, None] + Z * (sg(np.sin(th)) * h)[None, :, None], mat, g, closed_u=True, closed_v=True, xf=txf, normals=lambda P, N: N * (1 if (N * (P - C[:, None])).sum() > 0 else -1))
    ring(.93, .222, .180, .038, .016, Mat(BOOT, BOOT_S), 'belt')
    bk = np.array([[(x, -.212 - .012 * (1 - abs(x) * 0), z) for x in np.linspace(-.052, .052, 6)] for z in np.linspace(.885, .975, 6)]); sc.grid(bk, Mat(BRASS, BRASS_S, th=-1), 'buckle', xf=txf, normals=lambda P, N: 0 * N + np.array([0, -1., 0]))
    bk = np.array([[(x, -.226, z) for x in np.linspace(-.026, .026, 4)] for z in np.linspace(.908, .952, 4)]); sc.grid(bk, Mat(BOOT, BOOT_S, th=-1), 'buckle2', xf=txf, cast=False, normals=lambda P, N: 0 * N + np.array([0, -1., 0]))
    # a strap across the chest and the pouch it carries
    lea = Mat(BOOT, BOOT_S, th=.05); br = lambda z: np.interp(z, zz, r)
    q = np.linspace(0, 2 * np.pi, 60, endpoint=False); z = 1.17 + .235 * np.sin(q + 2.35 + 0.); C = np.stack([np.cos(q) * (br(z) + .008), -np.sin(q) * (br(z) * .80 + .008), z], -1); O = unit(C * [1, 1.4, 0]); Tn = unit(np.roll(C, -1, 0) - np.roll(C, 1, 0)); Wd = np.cross(Tn, O)
    th = np.linspace(0, 2 * np.pi, 10, endpoint=False); sg = lambda x: np.sign(x) * np.abs(x) ** .5
    sc.grid(C[:, None] + O[:, None] * (sg(np.cos(th)) * .012)[None, :, None] + Wd[:, None] * (sg(np.sin(th)) * .030)[None, :, None], lea, 'strap', closed_u=True, closed_v=True, xf=txf, normals=lambda P, N: N * (1 if (N * (P - C[:, None])).sum() > 0 else -1))
    def box(c, sx, sy, sz, R, mat, g):
        e, a = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 26), np.linspace(0, 2 * np.pi, 48, endpoint=False), indexing='ij'); w = lambda x: np.sign(x) * np.abs(x) ** .32
        sc.grid(np.stack([w(np.cos(a)) * w(np.cos(e)) * sx, w(np.sin(a)) * w(np.cos(e)) * sy, w(np.sin(e)) * sz], -1) @ R.T + c, mat, g, closed_u=True, xf=txf)
    Rp = rot(Z, 62); pc = np.array([.255, -.055, .84]); box(pc, .098, .046, .088, Rp, lea, 'pouch'); box(pc + Rp @ np.array([0, -.012, .036]), .104, .046, .050, Rp, Mat('#76563f', '#4d352b', th=.05), 'flap'); blob(sc, pc + Rp @ np.array([0, -.062, -.006]), (.017,) * 3, Mat(BRASS, BRASS_S), 'stud', xf=txf, n=8, m=10)
    # ---- arms ----
    cm, gm = Mat(COAT, COAT_S, th=.08), Mat(DARK, DARK_S, th=.08); out = {}
    for nm, sd in (('handR', -1), ('handL', 1)):
        sh = tor((.262 * sd, .0, 1.325)); h = root + Y @ rot(Z, p['spine']) @ np.array(p[nm], float) if len(p[nm]) < 4 else root + Y @ np.array(p[nm][:3], float)
        el, wr = two_bone(sh, h, .30, .29, Rt @ np.array([.75 * sd, .75, -.35])); limb(sc, sh, el, wr, [.108, .102, .091, .092, .094], cm, 'arm' + nm)
        d = unit(wr - el); sd_ = unit(np.cross(d, [0, 0, 1.])); up_ = np.cross(sd_, d)
        sc.grid(tube(np.stack([wr - d * .055, wr - d * .052, wr + d * .004, wr + d * .007]), [.098, .112, .117, .104], 24, caps=False), Mat(WINE, WINE_S), 'cuff' + nm, closed_u=True)
        c = wr + d * .085; sc.grid(tube(np.stack([wr - d * .01, wr + d * .03, wr + d * .09, wr + d * .135]), [.066, .076, .086, .066], 20), gm, 'hand' + nm, closed_u=True)
        blob(sc, c + sd_ * -.055 * sd + up_ * .035 + d * -.005, (.034, .034, .046), gm, 'thumb' + nm, n=10, m=14); out[nm] = (c + d * .005, d)
    # ---- the blade ----
    c, _ = out['handR']; bd = unit(Y @ np.array(p['blade'], float)); e = Y @ np.array(p['edge'], float); e = unit(e - bd * (e @ bd)); nrm = np.cross(bd, e)
    sc.grid(tube(np.stack([c - bd * .16, c, c + bd * .10]), [.026, .024, .024], 12), Mat(BOOT, BOOT_S), 'grip', closed_u=True); blob(sc, c - bd * .18, (.036,) * 3, Mat(BRASS, BRASS_S), 'pommel', n=10, m=14)
    sc.grid(tube(np.stack([c + bd * .105 - e * .085, c + bd * .105, c + bd * .105 + e * .085]), [.022, .026, .022], 12), Mat(BRASS, BRASS_S), 'guard', closed_u=True)
    t = np.linspace(0, 1, 30); LB = .98; w = .044 * np.where(t < .90, 1, np.sqrt(np.clip((1 - t) / .10, 0, 1))) + 1e-4; mid = c + bd * .12 + np.outer(t * LB, bd) + np.outer(-.05 * t ** 2, e)
    q = np.array([1, 0, -1, 0]); G = np.stack([mid + np.outer(w, e), mid + np.outer(np.where(t < .97, .010, .001), nrm), mid - np.outer(w, e), mid - np.outer(np.where(t < .97, .010, .001), nrm)], 1)
    def steel(u, v, b, s): k = (u > .12) & (u < .62); b[k] = hexc('#b9c0c8'); s[k] = hexc('#7f8794')
    side = lambda sg: np.stack([mid + np.outer(w, e) + sg * .002 * nrm, mid + sg * .010 * nrm, mid - np.outer(w, e) + sg * .002 * nrm], 1)
    for sg in (1, -1):
        P = side(sg); sc.grid(P[:, :2], Mat(STEEL, '#c4cad1', th=-.2), 'blade', normals=lambda P, N, sg=sg: 0 * N + nrm * sg); sc.grid(P[:, 1:], Mat('#b7bec7', '#8f98a4', th=-.2), 'blade', normals=lambda P, N, sg=sg: 0 * N + nrm * sg)
    info = dict(hand=c, tip=mid[-1], bd=bd, nape=tor((.0, .20, 1.56)), Rt=Rt, headxf=hxf)
    # ---- tail ----
    ro = hipc + Rh @ np.array([0, .16, -.02]); pt = lambda *q: ro + Rh @ np.array(q, float); brush_tail(sc, spline(np.stack([pt(0, 0, 0), pt(.02, .22, -.20), pt(.0, .48, -.34), pt(-.06, .74, -.26), pt(-.12, .93, .04), pt(-.10, .90, .34), pt(-.07, .98, .56), pt(-.05, 1.14, .66)]), 50), .195)
    # ---- head and scarf ----
    head(sc, hxf, p['open'], sway=np.asarray(sway) @ Rhd if np.any(sway) else (0, 0, 0)); 
    if tails is None:
        nb = tor((-.10, .24, 1.52)); f = lambda *q: np.stack([nb + Y @ np.array(x, float) for x in q])
        tails = [(spline(f((0, 0, 0), (-.03, .16, -.05), (-.06, .30, -.26), (-.02, .38, -.55), (-.06, .50, -.86)), 26), .125), (spline(f((.10, .0, -.03), (.12, .12, -.12), (.14, .20, -.36), (.18, .26, -.66)), 22), .115)]
    scarf(sc, txf, tails); info['scene'] = sc
    return info


def over(rgba, bg):
    c = rgba[..., :3] + hexc(bg) * (1 - rgba[..., 3:]); return (np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1]


def sheet(path):
    """The design on one page: large, front, back, the face, and the size he has in the game."""
    bg = '#ddd8ce'; W, H = 2400, 1600; page = np.full((H, W, 3), (hexc(bg)[::-1] * 255), np.uint8); calm = dict(root=(0, 0, 0), hip=0., spine=0., lean=0., head=(0, 0, 0), footR=(-.14, .02, -16), footL=(.14, -.02, 16), handR=(-.44, .0, .84), handL=(.44, -.02, .86), blade=(-.30, -.10, -.95))
    def put(p, yaw, size, view, x, y, k, ss=2, bg_=bg): im = over(render(build(p, yaw=yaw)['scene'], size, view, ss=ss, line=(2.0 * k, 1.2 * k), shadow=6000), bg_); x0, y0 = max(x, 0), max(y, 0); im = im[y0 - y:, x0 - x:]; h, w = min(im.shape[0], H - y0), min(im.shape[1], W - x0); part = page[y0:y0 + h, x0:x0 + w]; m = np.any(np.abs(im[:h, :w].astype(int) - (hexc(bg_)[::-1] * 255 + .5).astype(int)) > 1, -1); part[m] = im[:h, :w][m]
    put({}, 40, 1480, (0, 1.44, 3.05), 0, 80, 1.9)
    put(calm, 0, 860, (0, 1.42, 3.10), 1000, 710, 1.25); put({**calm, 'blade': (-.30, -.10, -.95)}, 180, 860, (0, 1.42, 3.10), 1620, 710, 1.25)
    f = over(render(build({}, yaw=34)['scene'], 760, (.03, 2.13, 1.50), ss=3, line=(3.0, 1.8), shadow=6000), '#c9c0b2'); page[50:690, 1090:1810] = f[56:696, 20:740]
    d = np.full((640, 480, 3), (hexc('#141010')[::-1] * 255), np.uint8); s_ = over(render(build({}, yaw=40)['scene'], 400, (0, 1.38, 3.2), ss=4), '#141010'); d[130:530, 40:440] = s_; page[50:690, 1860:2340] = d
    cv2.imwrite(path, page, [cv2.IMWRITE_JPEG_QUALITY, 94])


if __name__ == '__main__':
    import time; t = time.time(); sheet(sys.argv[1] if len(sys.argv) > 1 else '/tmp/c2.jpg'); print(round(time.time() - t, 1), 's')
