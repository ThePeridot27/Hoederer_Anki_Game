"""The clerk, small. Units: he is about 2.75 high. In his own space he faces -y, up is z, his right is -x."""
import sys
from cel import *

# ---- colours: five, and brass ----
HIP, LIFT = .74, .13      # where the legs begin, and how much longer they are than the body was drawn for
HAIR, HAIR_S, HAIR_L = '#5a3a2e', '#37211f', '#8a5f49'
SKIN, SKIN_S = '#f7dccb', '#dba593'
WINE, WINE_S = '#a12a3c', '#691828'
COAT, COAT_S = '#8d7f66', '#5c5147'
CREAM, CREAM_S = '#e9dfca', '#b3a08e'
DARK, DARK_S = '#3b3335', '#262024'
BOOT, BOOT_S = '#5b4032', '#3a2725'
STEEL, STEEL_S = '#dfe3e6', '#98a0ab'
BRASS, BRASS_S = '#d0a656', '#8a6233'

HC = np.array([0, .01, 2.03]); HR = np.array([.455, .445, .445])          # the skull


def dirs(a, e): return np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], -1)


def skull(a, e, extra=0.):
    """Surface of the head: a ball, narrower towards a small chin, flatter in front."""
    d = dirs(a, e); r = np.ones(np.shape(a)); low = np.clip(-np.asarray(e) / 1.2, 0, 1); front = np.clip(np.cos(a), 0, 1)
    P = d * HR * (1 + np.asarray(extra, float)[..., None]); P[..., 0] *= 1 - .30 * low ** 1.5; P[..., 1] *= 1 - .05 * front * (1 - low); P[..., 2] *= 1 + .10 * low * front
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


def head(sc, xf, open_=1., look=(0, 0), sway=(0, 0, 0), brow=0.):
    skin = Mat(SKIN, SKIN_S, th=-.35)
    e, a = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 40), np.linspace(-np.pi, np.pi, 60, endpoint=False), indexing='ij')
    sc.grid(skull(a, e), skin, 'skin', closed_u=True, xf=xf, normals=lambda P, N: unit((P - HC) / HR))
    # ---- eyes: tall, simple, set low ----
    flat = lambda c: Mat(c, c, lit=False, recv=False)
    shadow_ok = lambda c, s: Mat(c, s, lit=False, recv=True)
    for sd in (-1, 1):
        cx, cy, w, h = 25.5 * sd, -10.5, 11.2, 13.2 * max(open_, .06)
        if open_ < .25:      # shut: one soft, heavy curve where the lashes meet
            c_ = lambda pts: [(cx + sd * x * w, cy - 3.2 + y) for x, y in pts]
            patch(sc, c_([(-1.0, .9), (-.45, -1.5), (.40, -1.7), (1.02, .5), (1.40, 1.9)]), c_([(-1.0, .3), (-.45, -3.6), (.40, -4.1), (1.05, -1.7), (1.40, 1.6)]), flat('#2a181a'), 'lid', .015, xf)
            by = 8.2 + brow; patch(sc, [(cx + sd * x * w, by + y) for x, y in ((-1.0, -.9), (-.2, 1.5), (.8, 1.2), (1.25, -.2))], [(cx + sd * x * w, by + y) for x, y in ((-1.0, -2.9), (-.2, -1.0), (.8, -.4), (1.25, -.35))], flat(HAIR_S), 'lid', .010, xf)
            continue
        f = lambda pts: [(cx + sd * x * w, cy + y * h + (1 - open_) * -5) for x, y in pts]
        patch(sc, f([(-.86, .30), (-.40, .80), (.35, .86), (1.0, .40)]), f([(-.86, .22), (-.60, -.66), (.42, -.78), (1.0, .34)]), shadow_ok('#fbf4ee', '#e3cdc6'), 'eye', .004, xf)
        if open_ > .25:
            lx, ly = look; g = lambda pts: [(cx + lx + sd * .3 + x * w * .70, cy + ly + y * h * .90 - .4) for x, y in pts]
            ring = lambda r, dy=0., sq=1.: ([(-r, dy), (-r * .74, dy + r * .74 * sq), (0, dy + r * sq), (r * .74, dy + r * .74 * sq), (r, dy)], [(-r, dy), (-r * .74, dy - r * .74 * sq), (0, dy - r * sq), (r * .74, dy - r * .74 * sq), (r, dy)])
            top = lambda P: [(x, min(y, cy + h * .74)) for x, y in P]
            a_, b_ = ring(1.0); patch(sc, top(g(a_)), g(b_), flat('#1c4537'), 'eye', .007, xf)
            a_, b_ = ring(.82, -.10, .98); patch(sc, top(g(a_)), g(b_), flat('#3a845b'), 'eye', .010, xf)
            a_, b_ = ring(.60, -.38, .66); patch(sc, g(a_), g(b_), flat('#8ad491'), 'eye', .012, xf)
            a_, b_ = ring(.36, .02, 1.12); patch(sc, g(a_), g(b_), flat('#10261f'), 'eye', .014, xf)
            a_, b_ = ring(.25, .0, 1.0); patch(sc, [(x - 2.9, y + h * .34) for x, y in g(a_)], [(x - 2.9, y + h * .34) for x, y in g(b_)], flat('#ffffff'), 'eye', .017, xf)
        patch(sc, f([(-1.0, .22), (-.50, 1.00), (.38, 1.14), (1.04, .78), (1.40, .56)]), f([(-1.0, .12), (-.44, .66), (.36, .72), (.96, .24), (1.40, .52)]), flat('#2a181a'), 'lid', .015, xf)
        patch(sc, f([(-.20, -.80), (.28, -.86), (.70, -.62)]), f([(-.20, -.84), (.28, -.96), (.70, -.64)]), flat('#8a5148'), 'lid', .012, xf, n=10, m=3)
        by = 9.4 + brow; patch(sc, [(cx + sd * x * w, by + y) for x, y in ((-1.0, -.9), (-.2, 1.5), (.8, 1.2), (1.25, -.2))], [(cx + sd * x * w, by + y) for x, y in ((-1.0, -2.9), (-.2, -1.0), (.8, -.4), (1.25, -.35))], flat(HAIR_S), 'lid', .010, xf)
    # ---- hair: a cap and a few big shapes ----
    def band(u, v, n, dark):      # one clean mark of light on each lock
        x, top = np.cos(2 * np.pi * u), np.sin(2 * np.pi * u) > 0; lo = .255 + .085 * np.abs(x - .1)
        return top & (v > lo) & (v < lo + .085 * np.clip(1.15 - np.abs(x), 0, 1)) & ~dark, hexc(HAIR_L)
    hm = Mat(HAIR, HAIR_S, th=.10); hb = Mat(HAIR, HAIR_S, th=.10, spec=band); hd = Mat(HAIR_S, '#2a191a', th=.3)
    n, m = 30, 72; aa = np.linspace(-np.pi, np.pi, m, endpoint=False); lowe = np.interp(np.abs(aa), [0, .5, .95, 1.35, 2.2, np.pi], [.62, .56, .22, -.45, -.75, -.80])
    v = np.linspace(0, 1, n)[:, None]; E = lowe[None] * (1 - v) + np.pi / 2 * v; A = np.broadcast_to(aa, E.shape)
    sc.grid(skull(A, E, .05 + .05 * np.sin(np.clip(E, 0, 1.57))), hm, 'hair', closed_u=True, xf=xf, normals=lambda P, N: unit(P - HC))
    k = dict(xf=xf, sway=np.asarray(sway, float))
    # nape: longer, darker, turned out at the ends
    for i, (a, e, w, fl) in enumerate(((180, (16, -20, -58), .15, .30), (152, (16, -18, -50), .14, .42), (-154, (16, -18, -56), .14, .40), (124, (18, -14, -44), .13, .44), (-126, (18, -16, -50), .13, .40))):
        lock(sc, hd, (a * .9, a, a * 1.03), e, w, .06, (.04, .09, .08), fl, group='hair', **k)
    # the back and the sides: a layer of points over it, each leaving the head
    for i, (a, e, w, fl) in enumerate(((176, (66, 18, -16), .17, .50), (-158, (62, 14, -34), .17, .34), (146, (64, 12, -36), .165, .36), (-134, (66, 22, -8), .155, .52), (120, (64, 20, -12), .15, .50), (-108, (62, 12, -36), .150, .34), (96, (60, 8, -42), .135, .26), (-84, (60, 12, -26), .125, .30))):
        lock(sc, hm, (a * .84, a * .96, a * 1.06), e, w, .070, (.05, .115, .08), fl, group='hair', peak=.40, **k)
    # locks in front of the ears, down over the scarf
    for sd in (-1, 1):
        lock(sc, hm, (56 * sd, 69 * sd, 60 * sd), (50, -2, -50 - 6 * sd), .088, .060, (.06, .125, .075), .02, group='hair', peak=.45, **k)
    # crown, laid back from the parting
    for i, (a, e, w, fl) in enumerate((((14, 78, 112), (84, 62, 34), .155, .46), ((-24, -88, -128), (84, 62, 30), .160, .50), ((150, 170, 184), (86, 58, 30), .175, .54))):
        lock(sc, hm, a, e, w, .06, (.07, .15, .13), fl, group='hair', peak=.45, **k)
    # the fringe: parted over his left eye
    for i, (a, e, w, l, fl) in enumerate((
            ((28, 55, 64), (74, 34, -12), .118, (.08, .15, .10), .05), ((-30, -60, -66), (76, 34, -14), .125, (.08, .15, .10), .05),
            ((22, 38, 45), (76, 36, 1), .112, (.09, .17, .11), .03), ((-12, -42, -49), (78, 38, 0), .125, (.09, .17, .11), .03),
            ((14, 18, 25), (78, 42, 8), .088, (.10, .18, .125), .02), ((2, -22, -30), (78, 38, 4), .125, (.10, .185, .125), .02), ((8, -3, -9), (80, 42, -3), .098, (.105, .20, .14), .02))):
        lock(sc, hb, a, e, w, .055, l, fl, group='hair', peak=.42, **k)
    # two loose ends at the parting
    lock(sc, hm, (-10, -50, -96), (88, 80, 62), .060, .035, (.10, .24, .30), .20, group='hair', **k)
    lock(sc, hm, (30, 60, 96), (88, 80, 66), .050, .032, (.10, .22, .26), .16, group='hair', **k)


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
    turn(1.44, .245, .225, .160, -.035, .4, 'scarf1', .16, [(.09, .06, .3, .016, -.20, .10), (.96, .05, 1.8, .013, -.05, .24)])
    turn(1.625, .272, .275, .132, -.045, 2.1, 'scarf2', .16, [(.10, .07, 2.6, .017, -.06, .26), (.02, .06, .4, .014, -.28, .02)])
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
    zz = np.array([.86, .95, 1.06, 1.20, 1.33, 1.42, 1.47]); r = np.array([.225, .212, .222, .248, .252, .205, .12]); L = np.stack([0 * zz, 0 * zz, zz], -1); L2 = spline(L, 26); rr = np.interp(L2[:, 2], zz, r)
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
        sh = tor((.235 * sd, .0, 1.33)); h = root + Y @ rot(Z, p['spine']) @ np.array(p[nm], float) if len(p[nm]) < 4 else root + Y @ np.array(p[nm][:3], float)
        el, wr = two_bone(sh, h, .30, .29, Rt @ np.array([.75 * sd, .75, -.35])); limb(sc, sh, el, wr, [.100, .098, .088, .090, .094], cm, 'arm' + nm)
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
    # ---- head and scarf ----
    head(sc, hxf, p['open'], sway=np.asarray(sway) @ Rhd if np.any(sway) else (0, 0, 0)); 
    if tails is None:
        nb = tor((-.10, .25, 1.60)); f = lambda *q: np.stack([nb + Y @ np.array(x, float) for x in q])
        tails = [(spline(f((0, 0, 0), (-.03, .16, -.05), (-.06, .30, -.26), (-.02, .38, -.55), (-.06, .50, -.86)), 26), .125), (spline(f((.10, .0, -.03), (.12, .12, -.12), (.14, .20, -.36), (.18, .26, -.66)), 22), .115)]
    scarf(sc, txf, tails); info['scene'] = sc
    return info


def over(rgba, bg):
    c = rgba[..., :3] + hexc(bg) * (1 - rgba[..., 3:]); return (np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1]


if __name__ == '__main__':
    import time; t = time.time(); size = 760; ims = []
    for yaw, bg in ((0, '#d9d3c8'), (42, '#d9d3c8'), (42, '#14100f'), (150, '#d9d3c8')):
        s = build({}, yaw=yaw)['scene']; ims.append(over(render(s, size, (0, 1.38, 3.3), ss=3), bg))
    small = over(render(build({}, yaw=42)['scene'], 300, (0, 1.38, 3.3), ss=4), '#14100f'); ims[2][-300:, -300:] = small
    cv2.imwrite('/tmp/chibi.jpg', np.vstack([np.hstack(ims[:2]), np.hstack(ims[2:])]), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(round(time.time() - t, 1), 's')
