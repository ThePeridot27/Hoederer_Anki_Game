"""The clerk, grown: a long-legged adult with a small head (about seven heads tall with his hair, three before). In his own space he faces -y, up is z, his right is -x."""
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

HC = np.array([0., 0., 0.]); HR = np.array([.355, .420, .500]); HS = .338          # the skull, and its size on the body


def dirs(a, e): return np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], -1)


_z = np.array([-1.0, -.985, -.94, -.86, -.74, -.60, -.44, -.25, -.05, .15, .35, .55, .72, .86, .95, 1.0])
_wx = np.array([.0, .055, .098, .148, .212, .272, .312, .338, .352, .355, .346, .318, .268, .196, .118, .0])     # half width
_yf = np.array([.0, .250, .330, .356, .362, .366, .372, .378, .374, .386, .382, .354, .300, .220, .132, .0])     # profile, front
_yb = np.array([.0, .02, .05, .08, .13, .20, .29, .37, .425, .445, .440, .405, .345, .255, .155, .0])            # profile, back
from scipy.interpolate import PchipInterpolator as _P
_WX, _YF, _YB = _P(_z, _wx), _P(_z, _yf), _P(_z, _yb)


def skull(a, e, extra=0., nose=True):
    """Surface of the head at an angle round it and a height (sin e: -1 the chin, 1 the crown)."""
    a, e = np.broadcast_arrays(np.asarray(a, float), np.asarray(e, float)); zn = np.sin(e); s, c = np.sin(a), np.cos(a); p = np.where(c > 0, 2.35, 2.0)      # the face is flatter than the back
    k = (np.abs(s) ** p + np.abs(c) ** p) ** (-1 / p); x = _WX(zn) * s * k; y = -c * k * np.where(c > 0, _YF(zn), _YB(zn))
    if nose:
        r = np.interp(zn, [-.47, -.40, -.34, -.20, .02, .10], [0, .60, 1.0, .62, .18, 0]); y = y - .078 * r * np.exp(-(np.degrees(a) / np.interp(zn, [-.4, 0], [6.5, 5.0])) ** 2) * (c > 0)
        y = y - .012 * np.exp(-((zn + .60) / .07) ** 2 - (np.degrees(a) / 11) ** 2) * (c > 0)
    P = np.stack([x, y, .5 * zn], -1); return HC + P * (1 + np.asarray(extra, float)[..., None])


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
    P0 = np.stack([skull(np.radians(a), np.radians(e), l * (.70 + .30 * np.clip((e - 30) / 30, 0, 1)), nose=False) for a, e, l in pts]); P = spline(P0, n); t = np.linspace(0, 1, n)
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
    r = np.linspace(0, 1, 12)[:, None]; th = np.linspace(0, 2 * np.pi, 44, endpoint=False)[None]; W, Hh = .112, .136; X = r * np.cos(th) * W * (1 - .08 * np.sin(th)) * (1 - .42 * np.clip(-np.sin(th), 0, 1) ** .8); Z = r * np.sin(th) * Hh; Y = -.050 * (1 - r ** 2) * np.ones_like(th)
    G = base + up_ * .146 + sdv * X[..., None] + up_ * Z[..., None] + fw * Y[..., None]
    def inner(u, v, b, s_): k = v > .74; b[k] = hexc(FUR); s_[k] = hexc(FUR_S); k = (v < .74) & (v > .64); b[k] = hexc('#9c6d61'); s_[k] = hexc('#6f4844')
    sg = lambda P, N: N * (1 if (N * fw).sum() > 0 else -1)
    sc.grid(G, Mat('#b98578', '#855650', th=.0, paint=inner), 'ear%d' % sd, closed_u=True, xf=xf, cast=False, normals=sg)
    sc.grid(G - fw * .026 * (1 - r[..., None] ** 4), Mat(FUR, FUR_S, th=.05), 'ear%d' % sd, closed_u=True, xf=xf, cast=False, normals=lambda P, N: -sg(P, N))



def head(sc, xf, open_=1., look=(0, 0), sway=(0, 0, 0), brow=0., smile=1.):
    def planes(u, v, b, s_):      # behind the edge of the jaw, and under it, the skin lies in shade
        a, e = np.abs(u * 360 - 180), v * 180 - 90; k = a > np.interp(e, [-90, -80, -72, -62, -52, -42, -32, -18, -5], [18, 32, 41, 51, 60, 68, 75, 80, 84]); b[k] = hexc(SKIN_S); s_[k] = hexc('#b47a6d')
    skin = Mat(SKIN, SKIN_S, th=-.36, paint=planes, recv=lambda u, v: v * 180 - 90 > 4)
    e, a = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 120), np.linspace(-np.pi, np.pi, 140, endpoint=False), indexing='ij')
    sc.grid(skull(a, e), skin, 'skin', closed_u=True, xf=xf, cast=False, normals=lambda P, N: unit((P - HC) / HR))
    sc.grid(HC + (skull(a, e, nose=False) - HC) * .90, skin, 'skin', closed_u=True, xf=xf)
    flat = lambda c: Mat(c, c, lit=False, recv=False); LASH = '#261719'
    cur = lambda pts: (lambda P: (lambda x: np.interp(x, P[:, 0], P[:, 1])))(spline([(x, y, 0) for x, y in pts], 80))
    for sd in (-1, 1):
        cx, cy, w, h = 25.0 * sd, -5.4, 11.8, 4.0; o = np.clip(open_, 0, 1); X = lambda q: cx + sd * q * w
        lidU = cur([(-1.0, -.42), (-.70, .30), (-.10, .72), (.50, .70), (1.0, .18)]); lidL = cur([(-1.0, -.50), (-.50, -.80), (.10, -.88), (.62, -.66), (1.0, .08)])
        up = lambda q: cy + h * (lidL(q) + (lidU(q) - lidL(q)) * o); lo = lambda q: cy + h * lidL(q)
        if o > .2:
            q = np.linspace(-1, 1.0, 50); flatpatch(sc, X(q), up(q), lo(q), flat('#efe2db'), 'skin', .004, xf)
            ix, iy, asp = .02 + look[0] * sd / w, .06 + look[1] / h, w / h * .66
            def disc(r, dx, dy, col, lift, sq=1.):
                q = np.linspace(ix + dx - r, ix + dx + r, 44); s_ = np.sqrt(np.clip(1 - ((q - ix - dx) / r) ** 2, 0, 1)); q = np.clip(q, -.99, .99); U = np.minimum(cy + h * (iy + dy + r * asp * sq * s_), up(q)); L_ = np.maximum(cy + h * (iy + dy - r * asp * sq * s_), lo(q) + .15); flatpatch(sc, X(q), np.maximum(U, L_), L_, flat(col), 'skin', lift, xf)
            disc(.53, 0, .10, '#1b3028', .006); disc(.44, 0, .02, '#47785a', .008); disc(.32, 0, -.42, '#83b485', .010, .7); disc(.215, 0, .14, '#0f1916', .012, 1.1); disc(.115, -.20 * sd - .03, .40, '#ffffff', .015)
        q = np.linspace(-1.04, 1.20, 60); Q = np.clip(q, -1, 1.0); T0 = np.interp(q, [-1.04, -.7, .0, .60, 1.0, 1.20], [.30, 1.05, 1.60, 1.80, 1.20, .08]); drop = np.clip(q - 1.0, 0, 1) * -3.2
        flatpatch(sc, X(q), up(Q) + T0 + drop, up(Q) - .25 + drop, flat(LASH), 'skin', .013, xf)
        q = np.linspace(-.60, .92, 30); flatpatch(sc, X(q), up(q) + 2.65, up(q) + 2.65 - .42 * np.sin((q + .60) / 1.52 * np.pi), flat('#c08a79'), 'skin', .009, xf)
        q = np.linspace(-.05, .98, 24); flatpatch(sc, X(q), lo(q) + .12, lo(q) - .10 - .42 * np.sin((q + .05) / 1.03 * np.pi) ** .7, flat('#84524a'), 'skin', .010, xf)
        q = np.linspace(-1.12, 1.36, 60); mid = cy + 7.0 + brow + 1.25 * np.sin((q + 1.12) * 1.05) - 1.2 * np.clip(q - .5, 0, 1); tk = np.interp(q, [-1.12, -1.0, -.7, .1, .8, 1.36], [.55, 1.35, 1.75, 1.60, .95, .05]); flatpatch(sc, X(q), mid + tk, mid - tk, flat(HAIR_S), 'skin', .012, xf)
    # nose: the shaded side and the line under the tip; mouth; chin; moles
    t = np.linspace(0, 1, 30); e0 = -4 - 17.5 * t; flatpatch(sc, np.linspace(1.6, 6.2, 24), np.interp(np.linspace(0, 1, 24), [0, .4, 1], [-11., -17.5, -22.8]), np.interp(np.linspace(0, 1, 24), [0, .5, 1], [-23.6, -24.0, -23.2]), flat('#e2b09d'), 'skin', .006, xf)
    q = np.linspace(-1, 1, 24); flatpatch(sc, q * 3.6 + .4, -23.4 + .5 * np.abs(q) ** 2, -24.1 + .5 * np.abs(q) ** 2, flat('#a8695c'), 'skin', .010, xf)
    q = np.linspace(-1, 1, 50); m = -35.2 + smile * (.85 * np.abs(q) ** 2 + .35 * q); tk = np.interp(np.abs(q), [0, .25, .75, 1], [.34, .42, .36, .06]); flatpatch(sc, q * 13.5 + .5, m + tk, m - tk, flat('#7a413d'), 'skin', .010, xf)
    q = np.linspace(-1, 1, 24); flatpatch(sc, q * 6.5 + .4, -38.6 + 0 * q, -38.6 - 1.0 * (1 - q ** 2), flat('#dfa997'), 'skin', .009, xf)
    for x, y, r in ((-19.0, -20.5, .62), (22.0, -40.5, .62)): t = np.linspace(-1, 1, 16); c = np.sqrt(np.clip(1 - t * t, 0, 1)); flatpatch(sc, x + t * r * 1.7, y + c * r, y - c * r, flat('#96614f'), 'skin', .011, xf)
    # ---- hair: short at the sides, thick waves on top, dark between them ----
    def band(u, v, n, dark): x, top = np.cos(2 * np.pi * u), np.sin(2 * np.pi * u) > 0; lo = .27 + .075 * np.abs(x - .1); return top & (v > lo) & (v < lo + .070 * np.clip(1.15 - np.abs(x), 0, 1)) & ~dark, hexc(HAIR_L)
    def under(u, v, b, s_): k = (v > .42) | (np.abs(u * 360 - 180) > 115); b[k] = hexc(HAIR); s_[k] = hexc(HAIR_S)      # dark only behind the fringe and at the sides
    hm, hb, hd = Mat(HAIR, HAIR_S, th=.10), Mat(HAIR, HAIR_S, th=.10, spec=band), Mat(HAIR_S, '#20151a', th=-.2, paint=under, recv=False); k = dict(xf=xf, sway=np.asarray(sway, float))
    n, m = 34, 80; aa = np.linspace(-np.pi, np.pi, m, endpoint=False); lowe = np.radians(np.interp(np.degrees(np.abs(aa)), [0, 30, 46, 54, 60, 70, 84, 104, 130, 180], [44, 42, 32, 14, -6, -15, -9, -14, -34, -44]))
    v = np.linspace(0, 1, n)[:, None]; E = lowe[None] * (1 - v) + np.pi / 2 * v; A = np.broadcast_to(aa, E.shape)
    sc.grid(skull(A, E, .03 + .05 * np.clip(np.sin(E), 0, 1) ** .8, nose=False), hd, 'hair', closed_u=True, xf=xf, cast=False, normals=lambda P, N: unit(P - HC))
    r = np.random.default_rng(12)
    # sides and back: short, laid down and back, ending in points
    for sd in (-1, 1):
        for a, e, dl, w in ((57, 36, -.1, .062), (60, 20, .0, .058), (63, 4, .1, .046), (74, 36, .3, .072), (78, 20, .3, .070), (81, 6, .2, .056), (90, 30, .5, .076), (95, 14, .5, .070), (106, 36, 1, .084), (110, 20, 1, .080), (118, 4, .8, .074), (126, 34, 1, .088), (132, 14, 1, .086), (138, -6, 1, .080), (148, 26, 1, .095), (152, 4, 1, .092), (156, -14, .8, .086), (168, 14, .6, .095), (172, -6, .5, .090), (176, -20, .3, .082)):
            j = r.uniform(-3, 3); clump(sc, hm, [(sd * a, e + 10, .045), (sd * (a + 3 * dl), e + 1, .085), (sd * (a + 7 * dl + j), e - 10, .083), (sd * (a + 10 * dl + j), e - 21, .050)], w, .032, peak=.45, tip=.8, cast=False, **k)
    # crown and top: big S-shaped waves that break the outline
    for pts, w in (
            ([(108, 74, .16), (112, 57, .28), (101, 43, .26), (110, 30, .17), (126, 26, .21)], .118), ([(-104, 72, .16), (-108, 55, .27), (-97, 42, .25), (-107, 29, .16), (-123, 25, .20)], .116),
            ([(76, 74, .17), (82, 57, .30), (70, 43, .27), (78, 31, .17), (92, 28, .19)], .112), ([(-74, 74, .17), (-80, 57, .29), (-67, 43, .26), (-76, 31, .16), (-90, 28, .19)], .110),
            ([(-165, 84, .20), (-50, 82, .37), (-14, 68, .36), (-30, 57, .30), (-24, 50, .31)], .118), ([(165, 84, .20), (64, 80, .38), (42, 66, .38), (58, 55, .32), (74, 51, .36)], .118), ([(-120, 82, .20), (-92, 70, .35), (-68, 60, .33), (-84, 50, .28), (-102, 48, .33)], .108),
            ([(120, 82, .22), (112, 70, .37), (94, 60, .34), (108, 52, .30), (124, 52, .37)], .100)):
        clump(sc, hm, pts, w, .070, peak=.45, tip=.75, cast=abs(pts[1][0]) > 100, **k)
    for e0, e1, l0, l1, row, w in ((2, -36, .06, .085, (128, 146, 164, 181, 198, 215, 232), .088), (34, -10, .08, .125, (118, 137, 155, 173, 191, 208, 226, 243), .100), (66, 22, .10, .165, (112, 134, 156, 178, 200, 222, 246), .118)):
        for i, a in enumerate(row):
            j = r.uniform(-4, 4); q = r.uniform(-5, 5); f = 5 * (1 if a < 180 else -1); clump(sc, hm, [(a, e0 + 6, l0), (a + f * .4, e0 * .62 + e1 * .38, l1), (a + f + j * .5, e0 * .25 + e1 * .75 + q, l1 * .95), (a + f * 2 + j, e1 + q, l1 * .62)], w, .040, peak=.42, tip=.85, cast=False, **k)
    # loose waves that stand up from the crown and break the round outline; one lies over the whorl at the back
    for pts, w in (([(150, 88, .20), (176, 72, .30), (184, 54, .27), (176, 40, .15)], .150),
            ([(-30, 62, .24), (-38, 70, .37), (-62, 74, .43), (-96, 68, .46)], .080), ([(10, 60, .26), (2, 72, .39), (-24, 82, .44), (-110, 80, .49)], .088), ([(42, 60, .26), (46, 72, .39), (70, 78, .45), (108, 70, .48)], .082),
            ([(70, 58, .24), (82, 66, .36), (100, 64, .43), (118, 57, .43)], .066), ([(-66, 56, .22), (-80, 64, .34), (-98, 62, .41), (-114, 54, .41)], .064), ([(24, 74, .30), (30, 84, .41), (120, 84, .46), (164, 70, .47)], .082)):
        clump(sc, hm, pts, w, .050, peak=.40, tip=.80, cast=False, **k)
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


def folds(k):
    """Drawn creases on cloth. k: (u, v, length along v, width in u, slant)"""
    def paint(u, v, b, s_, base=None):
        for u0, v0, ln, wd, sl in k:
            t = np.clip((v - v0) / ln, 0, 1); d = np.abs((u - u0 - sl * t + .5) % 1 - .5); q = (v > v0) & (v < v0 + ln) & (d < wd * np.clip(np.sin(t * np.pi), 0, 1) ** .8); b[q] = s_[q]
    return paint


def tubes(sc, L, r, mat, g, flat=1., up=(0, 1, 0), m=24, caps=True, n=None, smooth=True, power=1., xf=None, **kw):
    """A tube through key points with key radii."""
    L = np.asarray(L, float); r = np.asarray(r, float)
    if smooth:
        n = n or 26; t0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; P = spline(L, n); r = PchipInterpolator(t0 / t0[-1], r)(np.linspace(0, 1, n)); flat = PchipInterpolator(t0 / t0[-1], flat)(np.linspace(0, 1, n)) if np.ndim(flat) else flat; L = P
    sc.grid(tube(L, r, m, up=up, flat=flat, caps=caps, power=power), mat, g, closed_u=True, xf=xf, **kw); return L


from scipy.interpolate import PchipInterpolator
THIGH, SHIN, UPPER, FORE = .690, .670, .500, .455
HIPZ = 1.525                                   # hip joint above the ground, standing straight
REST = dict(root=(0, .02, -.045), hip=-14., spine=-16., lean=4., side=0., head=(-2, 0, -10), footR=(-.24, .20, -46), footL=(.19, -.20, 6), handR=(-.50, .02, 1.50), handL=(.325, -.07, 1.475), blade=(-.62, .62, -.50), edge=(0, 0, 1.), open=1.)


def two_bone(a, c, l1, l2, pole):
    d = c - a; D = min(np.linalg.norm(d), (l1 + l2) * .998); u = unit(d); x = (l1 ** 2 - l2 ** 2 + D ** 2) / (2 * D); h = np.sqrt(max(l1 ** 2 - x ** 2, 0)); p = np.asarray(pole, float); p = unit(p - u * (p @ u))
    return a + u * x + p * h, a + u * D


def fist(sc, w, d, up_, sd, mat, g, grip=True):
    """A closed or loose hand at the wrist w, pointing along d. up_ is the thumb side."""
    n = np.cross(d, up_) * sd; q = lambda a, b, c: w + d * a + up_ * b + n * c
    tubes(sc, [q(-.02, 0, 0), q(.035, .004, .004), q(.085, .004, .008), q(.110, .002, .006)], [.040, .047, .050, .040], mat, g, flat=.62, up=n, n=12)
    for i, b in enumerate((.036, .013, -.011, -.034)):
        k = 1 - .10 * abs(i - 1.2)
        pts = [q(.095, b, .012), q(.095 + .045 * k, b, .020), q(.095 + .052 * k, b, -.016), q(.095 + .018, b, -.034)] if grip else [q(.092, b, .012), q(.092 + .050 * k, b * 1.02, .018), q(.092 + .092 * k, b * .96, -.002), q(.092 + .108 * k, b * .90, -.022)]
        tubes(sc, pts, [.0155, .0155, .0150, .0120], mat, g + 'f%d' % i, up=up_, m=12, n=12)
    tubes(sc, [q(.020, .036, -.008), q(.060, .058, -.020), q(.095, .050, -.034) if grip else q(.108, .058, -.022)], [.020, .0185, .0135], mat, g + 't', up=n, m=12, n=10)


def scarf(sc, xf, tails=(), k_=1.):
    def creases(k):
        def paint(u, v, b, s_):
            for c0, amp, ph, w0, lo, hi in k:
                x = v - .5; t = np.clip((x - lo) / (hi - lo), 0, 1); c = c0 + amp * np.sin(x * 6.28 + ph); q = (x > lo) & (x < hi) & (np.abs((u - c + .5) % 1 - .5) < w0 * np.sin(t * np.pi)); b[q] = hexc(WINE_S); s_[q] = hexc('#4b101d')
        return paint
    def turn(z, rx, ry, r, tilt, seed, grp, front, k):
        a = np.linspace(-np.pi, np.pi, 96, endpoint=False); th = np.linspace(0, 2 * np.pi, 26, endpoint=False); fr = .5 + .5 * np.cos(a); R = r * (1 + front * fr) * (1 + .05 * np.sin(4 * a + seed))
        C = np.stack([np.sin(a) * rx, -np.cos(a) * ry, z + tilt * fr + .010 * np.sin(3 * a + seed)], -1); O = np.stack([np.sin(a), -np.cos(a), 0 * a], -1); G = np.zeros((96, 26, 3))
        for j, t in enumerate(th):
            f = 1 - .07 * np.exp(-((np.angle(np.exp(1j * (t - .55 - .55 * np.sin(a + seed)))) / .20) ** 2)) - .06 * np.exp(-((np.angle(np.exp(1j * (t + .35 - .5 * np.cos(a + seed)))) / .18) ** 2)); G[:, j] = C + O * (np.cos(t) * R * f * .92)[:, None] + np.array([0, 0, 1]) * (np.sin(t) * R * f * 1.05)[:, None]
        sc.grid(G, Mat(WINE, WINE_S, th=.05, paint=creases(k)), grp, closed_u=True, closed_v=True, xf=xf, normals=lambda P, N: N * (1 if (N * (P - C[:, None])).sum() > 0 else -1))
    turn(.885, .190, .150, .098, -.045, .4, 'scarf1', .30, [(.09, .06, .3, .020, -.20, .10), (.96, .05, 1.8, .016, -.05, .24), (.18, .05, 1.2, .012, -.10, .20)])
    turn(1.000, .128, .124, .070, -.040, 2.1, 'scarf2', .30, [(.10, .07, 2.6, .020, -.06, .26), (.02, .06, .4, .016, -.28, .02)])
    for i, (L, w) in enumerate(tails):
        n = len(L); t = np.linspace(0, 1, n)
        def stripes(u, v, b, s):
            for lo, hi in ((.845, .868), (.885, .908)): k = (v > lo) & (v < hi); b[k] = hexc(CREAM); s[k] = hexc(CREAM_S)
            for u0, v0, v1 in ((.17, .05, .62), (.30, .25, .80), (.70, .10, .55), (.83, .3, .8)): tt = np.clip((v - v0) / (v1 - v0), 0, 1); q = (v > v0) & (v < v1) & (np.abs(u - u0) < .016 * np.sin(tt * np.pi)); b[q] = hexc(WINE_S)
        sc.grid(tube(L, w * (.70 + .30 * np.minimum(1, t * 2.0)), 20, up=(0, 1, .15), flat=.18, caps=False, power=.8), Mat(WINE, WINE_S, th=.0, paint=stripes), 'tail%d' % i, closed_u=True)
        T = unit(L[-1] - L[-3]); S = unit(np.cross(T, [0, 1, .15]))
        for j in range(7):
            o = L[-1] + S * w * (-.84 + j * .28); sc.grid(tube(np.stack([o - T * .015, o + T * .035, o + T * .080 + S * .006 * (j - 3)]), [w * .13, w * .13, w * .07], 8, up=(0, 1, .15)), Mat(WINE, WINE_S), 'fr%d%d' % (i, j), closed_u=True)


def build(p, tails=None, hem=(0, 0), twist=0., sway=(0, 0, 0), yaw=0.):
    p = {**REST, **p}; sc = Scene(); sc.hair_dz, sc.crumb = .0085, .030; Z = np.array([0, 0, 1.]); X = np.array([1., 0, 0]); Yv = np.array([0, 1., 0])
    Y = rot(Z, yaw); root = Y @ np.array(p['root'], float); Rh = Y @ rot(Z, p['hip']); Rt = Y @ rot(Z, p['spine']) @ rot(X, p['lean']) @ rot(Yv, p['side']); hipc = root + np.array([0, 0, HIPZ])
    bend = lambda q: q      # torso points are given from the hip upwards
    tor = lambda q: hipc + Rt @ np.asarray(q, float); txf = (Rt, hipc)
    hx, hy, hz = p['head']; Rhd = Y @ rot(Z, hz) @ rot(X, hx) @ rot(Yv, hy); neck = tor((0, .005, .985)); hxf = (Rhd * HS, neck + Rhd @ np.array([0, -.030, .50 * HS + .062]))
    tm, bm, cufm = Mat(DARK, DARK_S, th=.10, paint=folds([(.30, .40, .16, .030, .10), (.62, .44, .14, .026, -.10), (.42, .52, .10, .022, .12)])), Mat(BOOT, BOOT_S, th=.10, paint=folds([(.30, .20, .30, .030, .06), (.66, .30, .24, .026, -.06)])), Mat('#76563f', '#4d352b')
    # ---- legs and boots ----
    LEGS = []
    for nm, sd in (('footR', -1), ('footL', 1)):
        f_ = p[nm]; fx, fy, turn = f_[:3]; fz = f_[3] if len(f_) > 3 else 0.; heel = f_[4] if len(f_) > 4 else 0.; Rz_ = Y @ rot(Z, turn); Rf = Rz_ @ rot(X, heel); pv = np.array([0, -.21, 0]); base = Y @ np.array([fx, fy, 0]) + np.array([0, 0, fz]) + Rz_ @ pv - Rf @ pv
        ft = lambda *q: base + Rf @ np.array(q, float); ank = ft(0, .0, .150); hp = hipc + Rh @ np.array([.100 * sd, 0, -.02]); kn, an = two_bone(hp, ank, THIGH, SHIN, Rf @ np.array([0, -1., .1])); fw = Rf @ np.array([0, -1., 0])
        tubes(sc, [hp + (hp - kn) * .06, hp * .75 + kn * .25, hp * .4 + kn * .6, kn + fw * .008, kn * .72 + an * .28 - fw * .012, kn * .45 + an * .55], [.112, .110, .090, .076, .078, .070], tm, 'leg' + nm, n=34, flat=1.05)
        s = lambda t: an * (1 - t) + kn * t
        tubes(sc, [ft(0, .012, .045), ft(0, .010, .10), s(.02), s(.14), s(.36), s(.62), s(.70)], [.060, .064, .066, .068, .078, .089, .089], bm, 'shaft' + nm, n=36, caps=False)
        tubes(sc, [s(.60), s(.615), s(.70), s(.715)], [.089, .097, .101, .091], cufm, 'cuffb' + nm, smooth=False, caps=False)
        tubes(sc, [s(.20), s(.205), s(.24), s(.245)], [.066, .073, .075, .068], Mat('#3d2a24', '#281b1a'), 'ankst' + nm, smooth=False, caps=False)
        tubes(sc, [ft(0, .080, .058), ft(0, .060, .066), ft(0, .0, .078), ft(0, -.070, .074), ft(0, -.150, .058), ft(0, -.215, .045), ft(0, -.262, .036)], [.030, .056, .070, .070, .062, .052, .024], bm, 'shaft' + nm, up=Rf @ Z, flat=[.9, .92, .98, .90, .74, .62, .62], n=34)
        so = np.stack([ft(0, .098, .016), ft(0, .02, .014), ft(0, -.09, .014), ft(0, -.20, .014), ft(0, -.272, .020)]); tubes(sc, so, [.046, .054, .058, .060, .036], Mat('#241a1b', '#171113'), 'sole' + nm, up=Rf @ Z, flat=.26, n=20)
        LEGS += [(hp, kn, .112, .078), (kn, an, .080, .085)]
    # ---- the skirt of the coat ----
    def skirt_paint(u, v, b, s):
        for u0, v0, ln, w in ((.10, .12, .75, .010), (.20, .30, .62, .013), (.32, .10, .80, .012), (.44, .35, .60, .014), (.56, .15, .78, .012), (.68, .32, .62, .013), (.80, .12, .80, .011), (.90, .25, .65, .010)): t = np.clip((v - v0) / ln, 0, 1); q = (v > v0) & (v < v0 + ln) & (np.abs(u - u0) < w * np.sin(t ** .6 * np.pi) * (1 - .3 * t)); b[q] = s[q]
        k = (v > .925) & (v < .948); b[k] = hexc(CREAM); s[k] = hexc(CREAM_S); k = ((u < .016) | (u > .984)); b[k] = hexc(COAT_S); s[k] = hexc('#443b36')
    n, m = 34, 110; v = np.linspace(0, 1, n); gap = .30; G = np.zeros((n, m, 3)); hx_, hy_ = hem
    for i, t in enumerate(v):
        op = gap * (.30 + 1.15 * t); aa = np.linspace(op, 2 * np.pi - op, m); rx, ry = np.interp(t, [0, .14, .45, 1], [.186, .222, .285, .385]), np.interp(t, [0, .14, .45, 1], [.134, .172, .235, .345]); w = 1 + (.012 + .050 * t) * np.sin(aa * 9 + .6) + .018 * t * np.sin(aa * 17)
        Q = np.stack([np.sin(aa) * rx * w, -np.cos(aa) * ry * w, .265 - (1.02 + .22 * np.clip(-np.cos(aa) * .5 + .5, 0, 1) ** 2) * t], -1); top = np.array([0, 0, .265]); G[i] = hipc + Rt @ top + (Q - top) @ (Rt * max(0, 1 - 2.2 * t) + rot(Z, twist * t) @ Rh * min(1, 2.2 * t)).T + np.array([hx_, hy_, .02 * abs(hx_)]) * t ** 1.6
    axis = hipc * [1, 1, 0]
    for _ in range(5):
        for A_, B_, ra, rb in LEGS:
            d_ = B_ - A_; tt = np.clip(((G - A_) @ d_) / (d_ @ d_), 0, 1.1); c_ = A_ + tt[..., None] * d_; o_ = G - c_; dist = np.linalg.norm(o_, axis=-1); need = ra + (rb - ra) * tt + .026; rad = unit(G * [1, 1, 0] - axis); side_ = unit(o_ * [1, 1, 0]); out_ = unit(rad + .8 * side_ * np.clip((side_ * rad).sum(-1) * 1.5, 0, 1)[..., None]); G = G + out_ * np.clip(need - dist, 0, None)[..., None]
        G[2:-1] = G[2:-1] * .8 + .2 * (G[1:-2] + G[3:]) / 2
    for _ in range(2): G[2:-1] = G[2:-1] * .5 + .25 * (G[1:-2] + G[3:])
    sc.grid(G, Mat(COAT, COAT_S, th=.08, paint=skirt_paint, back=(WINE_S, '#430f1c')), 'skirt', normals=lambda P, N: N * (1 if (N * (P - P.mean(1, keepdims=True))).sum() > 0 else -1))
    # ---- the body of the coat ----
    zz = np.array([.20, .27, .36, .48, .60, .72, .80, .86, .92, .97]); rx = np.array([.200, .184, .192, .220, .250, .272, .270, .236, .130, .085]); ry = np.array([.146, .134, .140, .154, .166, .160, .148, .130, .100, .085]); zs = np.linspace(.20, .97, 44); RX, RY = PchipInterpolator(zz, rx), PchipInterpolator(zz, ry); ang = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    def body_paint(u, v, b, s):
        k = np.abs(u - .25) < .008; b[k] = hexc(COAT_S); s[k] = hexc('#443b36')
        for u0, v0, ln, w, sl in ((.17, .10, .28, .016, -.05), (.33, .12, .30, .016, .05), (.12, .30, .30, .014, -.03), (.38, .34, .28, .014, .03), (.62, .1, .5, .014, .05), (.88, .1, .5, .014, -.05)): t = np.clip((v - v0) / ln, 0, 1); q = (v > v0) & (v < v0 + ln) & (np.abs(u - u0 - sl * t) < w * np.sin(t * np.pi)); b[q] = s[q]
    lean_y = -.012 * np.sin(np.clip((zs - .3) / .5, 0, 1) * np.pi); B = np.stack([np.cos(ang)[None] * RX(zs)[:, None], -np.sin(ang)[None] * RY(zs)[:, None] + lean_y[:, None], zs[:, None] * np.ones_like(ang)[None]], -1); cen = np.stack([0 * zs, 0 * zs, zs], -1)[:, None]
    out = lambda C: (lambda P, N: N * (1 if (N * (P - C)).sum() > 0 else -1))
    sc.grid(B, Mat(COAT, COAT_S, th=.08, paint=body_paint), 'torso', closed_u=True, xf=txf, normals=lambda P, N: N * (1 if (N * (B - cen)).sum() > 0 else -1))
    def band_(zf, w, d, mat, g, lift=.006):
        q = np.linspace(0, 2 * np.pi, 72, endpoint=False); z = zf(q); C = np.stack([np.cos(q) * (RX(z) + lift), -np.sin(q) * (RY(z) + lift + .008), z], -1); O = unit(C * [1, 1.6, 0]); Tn = unit(np.roll(C, -1, 0) - np.roll(C, 1, 0)); W_ = np.cross(Tn, O); th = np.linspace(0, 2 * np.pi, 10, endpoint=False); sg = lambda x: np.sign(x) * np.abs(x) ** .5
        sc.grid(C[:, None] + O[:, None] * (sg(np.cos(th)) * d)[None, :, None] + W_[:, None] * (sg(np.sin(th)) * w)[None, :, None], mat, g, closed_u=True, closed_v=True, xf=txf, normals=lambda P, N: N * (1 if (N * (P - C[:, None])).sum() > 0 else -1))
    lea = Mat(BOOT, BOOT_S, th=.05)
    band_(lambda q: .565 + .215 * np.sin(q + 2.35), .020, .008, lea, 'strap'); band_(lambda q: .275 + 0 * q, .030, .011, lea, 'belt', .010)
    bk = lambda hx__, hz__, y, col, sh, g, cast=True: sc.grid(np.array([[(x, y, z) for x in np.linspace(-hx__, hx__, 5)] for z in np.linspace(.275 - hz__, .275 + hz__, 5)]), Mat(col, sh, th=-1), g, xf=txf, cast=cast, normals=lambda P, N: 0 * N + np.array([0, -1., 0]))
    bk(.040, .036, -.178, BRASS, BRASS_S, 'buckle'); bk(.022, .019, -.184, BOOT, BOOT_S, 'buckle2', False)
    for z in (.40, .52, .64): blob(sc, (.030, -RY(z) - .020, z), (.0125,) * 3, Mat(BRASS, BRASS_S), 'btn%.2f' % z, xf=txf, n=8, m=10)
    def box(c, sx, sy, sz, R, mat, g):
        e, a = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 26), np.linspace(0, 2 * np.pi, 48, endpoint=False), indexing='ij'); w = lambda x: np.sign(x) * np.abs(x) ** .32
        sc.grid(np.stack([w(np.cos(a)) * w(np.cos(e)) * sx, w(np.sin(a)) * w(np.cos(e)) * sy, w(np.sin(e)) * sz], -1) @ R.T + c, mat, g, closed_u=True, xf=txf)
    Rp = rot(Z, 62); pc = np.array([.232, -.050, .185]); box(pc, .072, .034, .072, Rp, lea, 'pouch'); box(pc + Rp @ np.array([0, -.010, .030]), .077, .034, .040, Rp, cufm, 'flap'); blob(sc, pc + Rp @ np.array([0, -.046, -.006]), (.012,) * 3, Mat(BRASS, BRASS_S), 'stud', xf=txf, n=8, m=10)
    # ---- arms ----
    cm = Mat(COAT, COAT_S, th=.08, paint=folds([(.20, .34, .20, .040, .10), (.45, .38, .17, .036, -.10), (.75, .36, .18, .036, .08), (.30, .58, .14, .030, -.10), (.60, .62, .14, .030, .10)])); gm = Mat(DARK, DARK_S, th=.08); res = {}
    for nm, sd in (('handR', -1), ('handL', 1)):
        sh = tor((.246 * sd, .0, .800)); h = root + Y @ rot(Z, p['spine']) @ np.array(p[nm], float); el, wr = two_bone(sh, h, UPPER, FORE, Rt @ np.array([.55 * sd, .95, -.25])); d = unit(wr - el)
        tubes(sc, [sh + Rt @ np.array([-.035 * sd, 0, .012]), sh * .85 + el * .15 + Rt @ np.array([.012 * sd, 0, .006]), sh * .5 + el * .5, el, el * .7 + wr * .3, wr], [.066, .080, .071, .064, .067, .059], cm, 'arm' + nm, n=36)
        tubes(sc, [wr - d * .095, wr - d * .092, wr - d * .004, wr - d * .001], [.064, .073, .078, .066], Mat(WINE, WINE_S), 'cuff' + nm, smooth=False, caps=False)
        up_ = np.array(p['edge'], float) if False else unit(np.cross(d, Rt @ X) * 1.0); up_ = unit(up_ - d * (up_ @ d)); res[nm] = (wr, d, up_)
    # ---- the sword: the hand closes round it ----
    bd = unit(Y @ np.array(p['blade'], float)); e = Y @ np.array(p['edge'], float); e = unit(e - bd * (e @ bd)); nrm = np.cross(bd, e); wr, d, _ = res['handR']; up_ = unit(bd - d * (bd @ d) * .98); up_ = unit(up_ - d * (up_ @ d)); fist(sc, wr, d, up_, -1, gm, 'hR'); n_ = np.cross(d, up_) * -1; c = wr + d * .118 - n_ * .010
    wl, dl, ul = res['handL']; fist(sc, wl, dl, unit(Rt @ np.array([-.8, -.6, .1]) - dl * (dl @ (Rt @ np.array([-.8, -.6, .1])))), 1, gm, 'hL', grip=False)
    tubes(sc, [c - bd * .13, c, c + bd * .10], [.0155, .0165, .0155], Mat(BOOT, BOOT_S), 'grip', smooth=False, m=12); blob(sc, c - bd * .145, (.024,) * 3, Mat(BRASS, BRASS_S), 'pommel', n=10, m=14); tubes(sc, [c + bd * .102 - e * .085, c + bd * .108, c + bd * .102 + e * .085], [.012, .017, .012], Mat(BRASS, BRASS_S), 'guard', smooth=False, m=12)
    t = np.linspace(0, 1, 40); LB = 1.20; w = .029 * (1 - .22 * t) * np.where(t < .93, 1, np.sqrt(np.clip((1 - t) / .07, 0, 1))) + 1e-4; mid = c + bd * .118 + np.outer(t * LB, bd) + np.outer(-.035 * t ** 2, e)
    for sg in (1, -1):
        P = np.stack([mid + np.outer(w, e) + sg * .0015 * nrm, mid + sg * .007 * nrm, mid - np.outer(w, e) + sg * .0015 * nrm], 1); sc.grid(P[:, :2], Mat(STEEL, '#c4cad1', th=-.2), 'blade', normals=lambda P, N, sg=sg: 0 * N + nrm * sg); sc.grid(P[:, 1:], Mat('#b7bec7', '#8f98a4', th=-.2), 'blade', normals=lambda P, N, sg=sg: 0 * N + nrm * sg)
    # ---- tail, neck, head, scarf ----
    ro = hipc + Rh @ np.array([0, .13, .02]); pt = lambda *q: ro + Rh @ np.array(q, float); brush_tail(sc, spline(np.stack([pt(0, 0, 0), pt(.0, .14, -.24), pt(-.02, .30, -.50), pt(-.06, .52, -.66), pt(-.12, .76, -.58), pt(-.16, .88, -.32), pt(-.16, .92, -.04), pt(-.14, 1.04, .12)]), 60), .150)
    tubes(sc, [tor((0, .01, .86)), tor((0, .0, .97)), neck + Rhd @ np.array([0, -.005, .10])], [.070, .060, .057], Mat(SKIN_S, '#b47a6d'), 'skin', n=12)
    head(sc, hxf, p['open'], sway=tuple(np.asarray(sway) @ Rhd / HS) if np.any(sway) else (0, 0, 0))
    if tails is None:
        nb = tor((-.06, .15, .965)); f = lambda *q: np.stack([nb + Y @ np.array(x, float) for x in q])
        tails = [(spline(f((0, 0, 0), (-.05, .12, -.05), (-.12, .24, -.24), (-.16, .32, -.50), (-.24, .42, -.78)), 34), .082), (spline(f((.09, .0, -.03), (.10, .10, -.12), (.10, .17, -.36), (.08, .24, -.66)), 28), .076)]
    scarf(sc, txf, tails); return dict(scene=sc, hand=c, bd=bd)


def over(rgba, bg):
    c = rgba[..., :3] + hexc(bg) * (1 - rgba[..., 3:]); return (np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1]


CALM = dict(root=(0, 0, 0), hip=0., spine=0., lean=0., head=(0, 0, 0), footR=(-.13, .02, -14), footL=(.13, -.02, 14), handR=(-.40, -.02, 1.44), handL=(.40, -.02, 1.44), blade=(-.30, -.2, -.93))


def sheet(path):
    """The design on one page: large, front, back, the face, and the size he has in the game."""
    bg = '#ddd8ce'; W, H = 2600, 1700; page = np.full((H, W, 3), (hexc(bg)[::-1] * 255), np.uint8)
    pic = lambda p, yaw, size, view, k, ss=3, bg_=bg: over(render(build(p, yaw=yaw)['scene'], size, view, ss=ss, line=(2.0 * k, 1.1 * k), shadow=9000 if view[2] < 1 else 5000, pitch=6.), bg_)
    def put(im, x, y):
        x0, y0 = max(x, 0), max(y, 0); im = im[y0 - y:, x0 - x:]; h, w = min(im.shape[0], H - y0), min(im.shape[1], W - x0); im = im[:h, :w]; part = page[y0:y0 + h, x0:x0 + w]; m = np.any(np.abs(im.astype(int) - (hexc(bg)[::-1] * 255 + .5).astype(int)) > 1, -1); part[m] = im[m]
    put(pic({}, 38, 1640, (-.10, 1.555, 3.32), 1.3, 2), -20, 30)
    f = pic({}, 38, 700, (-.02, 2.76, .66), 1.4, 3, '#c9c0b2'); page[60:700, 1180:1860] = f[30:670, 10:690]
    d = np.full((640, 560, 3), (hexc('#141010')[::-1] * 255), np.uint8); d[95:545, 55:505] = pic({}, 38, 450, (-.12, 1.56, 3.4), 1.0, 4, '#141010'); page[60:700, 1960:2520] = d
    put(pic(CALM, 0, 940, (0, 1.56, 3.32), .95), 1080, 735); put(pic(CALM, 180, 940, (0, 1.56, 3.32), .95), 1730, 735)
    cv2.imwrite(path, page, [cv2.IMWRITE_JPEG_QUALITY, 94])


if __name__ == '__main__':
    import time; t = time.time(); sheet(sys.argv[1] if len(sys.argv) > 1 else '/tmp/c3.jpg'); print(round(time.time() - t, 1), 's')
