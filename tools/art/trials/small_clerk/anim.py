"""His movements. One beat is 36 frames at 60 a second."""
import sys, os, json
from concurrent.futures import ProcessPoolExecutor
from scipy.interpolate import PchipInterpolator
from clerk import *

YAW, BEAT = 40., 36
R = lambda **k: k
S0 = dict(root_y=.02, root_z=-.090, hip=-14., spine=-20., lean=8., side=0., hx=1., hz=-8., handR=(-.45, .06, .95), handL=(.25, -.36, 1.04), blade=(-.60, .72, -.35), heelR=0., heelL=0., brow=0.)

S2 = dict(S0, root_y=-.055, root_z=-.090, hip=9., spine=24., lean=9., hx=1., hz=-3., handR=(-.07, -.455, 1.15), handL=(.45, .02, 1.02), blade=(.62, -.52, .60), heelR=10.)

def idle(phase, S=None):
    """phase in beats, 0..2. He sinks on the beat and floats between; the shoulders answer, the front foot taps."""
    up = lambda p: np.sqrt(np.sin(np.pi * p) ** 2 + .012) - np.sqrt(.012); sw = lambda p: np.sin(np.pi * p)      # up: once a beat; sw: left and right over two
    p = dict(S or S0); u = up(phase); d = up(phase - .09); d2 = up(phase - .16)
    p['root_z'] += .084 * u; p['lean'] += -3.5 * u; p['hx'] += 6.0 * (1 - d) - 6.0 * (1 - up(-.09)); p['side'] = 3.4 * sw(phase)
    p['hip'] += 5.0 * sw(phase); p['spine'] += -5.0 * sw(phase - .06) + 5.0 * sw(-.06); p['hz'] += 2.0 * sw(phase)
    c = lambda a, b: tuple(np.array(a) + np.array(b)); k = d - up(-.09); k2 = d2 - up(-.16)
    p['handR'] = c(p['handR'], (-.01 * k, .015 * k, .050 * k)); p['handL'] = c(p['handL'], (.03 * k2, -.02 * k2, .085 * k2)); p['blade'] = c(p['blade'], (0, 0, -.10 * k2)); p['heelL'] = 22. * u
    return p

def track(keys, n):
    f = np.array([k[0] for k in keys], float); v = np.array([np.atleast_1d(k[1]) for k in keys], float); return PchipInterpolator(f, v, axis=0)

v = lambda S, k: S[k]
def ends_at(Sa, Sb, **mid):      # every movement starts in one stance and settles in the other
    return {k: [(0, Sa[k])] + m + [(36, Sb[k])] for k, m in mid.items()}
A = ends_at(S0, S2,
    root_y=[(1, .05), (3, -.05), (5, -.12), (11, -.13), (22, -.05), (29, -.057)], root_z=[(2, -.075), (5, -.165), (11, -.155), (21, -.062), (28, -.098)],
    hip=[(1, -24), (3, 6), (5, 20), (11, 21), (23, 7), (30, 9.5)], spine=[(1, -38), (3, 8), (5, 40), (7, 46), (12, 46), (24, 21), (30, 24.8)], lean=[(2, 10), (5, 15), (11, 14), (22, 6.5), (29, 9.6)], side=[(5, 4), (11, 4), (24, -1)],
    hx=[(3, 6), (6, 0), (11, 0), (22, 4), (29, 0)], hz=[(1, -13), (5, 2), (11, 2), (24, -4)],
    handR=[(1, (-.47, .13, .99)), (3, (-.36, -.34, .97)), (5, (-.10, -.50, 1.14)), (7, (.0, -.49, 1.24)), (12, (.01, -.485, 1.26)), (23, (-.075, -.45, 1.17)), (29, (-.07, -.457, 1.14))],
    handL=[(2, (.34, -.26, 1.06)), (5, (.50, .10, 1.00)), (12, (.51, .13, .99)), (24, (.44, .0, 1.05)), (30, (.452, .025, 1.01))],
    blade=[(1, (-.48, .86, -.22)), (2, (-1.0, .12, -.28)), (3, (-.60, -.82, -.12)), (4, (.12, -1.0, .10)), (5, (.62, -.72, .34)), (7, (.80, -.42, .46)), (12, (.82, -.38, .47)), (23, (.60, -.53, .64)), (29, (.625, -.52, .585))],
    heelR=[(3, 12), (5, 34), (12, 35), (24, 9), (30, 10)], heelL=[(12, 0), (18, 9), (26, 0)], brow=[(2, -1.6), (12, -1.4), (24, 0)])
B = ends_at(S2, S0,
    root_y=[(1, -.09), (3, -.03), (5, .05), (11, .06), (22, .012), (29, .022)], root_z=[(1, -.075), (5, -.165), (11, -.155), (21, -.062), (28, -.098)],
    hip=[(1, 18), (3, 0), (5, -22), (11, -24), (23, -12), (30, -14.5)], spine=[(1, 40), (3, 8), (5, -32), (7, -40), (12, -40), (24, -17), (30, -20.8)], lean=[(2, 11), (5, 15), (11, 14), (22, 6), (29, 8.6)], side=[(5, -4), (11, -4), (24, 1)],
    hx=[(3, 6), (6, 1), (11, 1), (22, 4), (29, 0)], hz=[(5, -12), (11, -12), (24, -7)],
    handR=[(1, (.03, -.43, 1.36)), (3, (-.20, -.51, 1.10)), (5, (-.48, -.22, .87)), (7, (-.53, -.04, .85)), (12, (-.535, -.01, .85)), (23, (-.443, .06, .97)), (29, (-.451, .06, .945))],
    handL=[(3, (.42, -.12, 1.08)), (5, (.24, -.42, 1.16)), (12, (.22, -.44, 1.17)), (24, (.255, -.35, 1.02)), (30, (.249, -.361, 1.043))],
    blade=[(1, (.66, -.24, .84)), (2, (.55, -.78, .38)), (3, (-.10, -1.0, .02)), (4, (-.76, -.66, -.26)), (5, (-1.0, .02, -.40)), (7, (-.86, .46, -.44)), (12, (-.82, .52, -.44)), (23, (-.58, .74, -.32)), (29, (-.602, .72, -.355))],
    heelR=[(4, 0), (30, 0)], heelL=[(3, 10), (5, 24), (12, 24), (22, 4), (28, 0)], brow=[(2, -1.6), (12, -1.4), (24, 0)])
TA, TB = ({k: track(v, 36) for k, v in M.items()} for M in (A, B))
def cut(T, f): return {k: (tuple(v(f)) if v(f).size > 1 else float(v(f)[0])) for k, v in T.items()}

def to_build(p, open_=1.):
    return dict(root=(0, p['root_y'], p['root_z']), hip=p['hip'], spine=p['spine'], lean=p['lean'], side=p['side'], head=(p['hx'], 0, p['hz']), handR=p['handR'], handL=p['handL'], blade=p['blade'],
                footR=(-.23, .17, -42, 0, p['heelR']), footL=(.17, -.20, 8, 0, p['heelL']), open=open_)


BUMP_A = PchipInterpolator([-40, 0, 2, 6, 10, 15, 21, 26, 30, 60], [0, 0, -7, 50, 64, 46, 9, -9, 0, 0])
def lift(name, f, i):
    """How far a scarf end stands away from hanging, in degrees, at a (possibly past) frame."""
    ph = f / BEAT + i * .10; base = (31, 22)[i] + 7.5 * np.sin(2 * np.pi * (ph - .12)) + 4 * np.sin(np.pi * (ph - .2))
    if name in ('A', 'B'): base = base + BUMP_A(f)
    return base

def ends(p, name, f):
    Z = np.array([0, 0, 1.]); Y = rot(Z, YAW); Rt = Y @ rot(Z, p['spine'] * .55) @ rot(np.array([1., 0, 0]), p['lean']); hc = Y @ np.array([0, p['root_y'], p['root_z']]) + np.array([0, 0, HIP + LIFT]); out = []
    for i, (q, L, w, H) in enumerate((((-.10, .235, 1.615), .98, .118, (-.95, .31, 0)), ((.03, .25, 1.55), .80, .108, (-.86, .50, 0)))):
        a = hc + Rt @ (np.array(q) - np.array([0, 0, HIP])); n = 30; s = np.linspace(0, 1, n); g = lift(name, f - 6.5 * s ** .9, i); fly = np.clip((g - 40) / 40, 0, 1)
        g = g + fly * 13 * np.sin(7.5 * s - f * .55 + i * 1.7) + 34 * np.exp(-s * 6)      # it leaves the neck before it falls
        r = np.radians(g); d = np.sin(r)[:, None] * unit(np.array(H)) - np.cos(r)[:, None] * Z; out.append((a + np.vstack([[0, 0, 0], np.cumsum((d[1:] + d[:-1]) / 2, 0)]) * L / (n - 1), w))
    return out


class Late:
    """The hem and the hair follow a moment later."""
    def __init__(s): s.h = np.zeros(2); s.hv = np.zeros(2); s.tw = s.twv = 0.; s.w = np.zeros(3); s.wv = np.zeros(3); s.last = None
    def copy(s): import copy; return copy.deepcopy(s)
    def step(s, p, dt):
        Z = np.array([0, 0, 1.]); Y = rot(Z, YAW); hc = Y @ np.array([0, p['root_y'], p['root_z']]); hd = hc + Y @ rot(Z, p['spine']) @ rot(np.array([1., 0, 0]), p['lean']) @ rot(np.array([0, 1., 0]), p['side']) @ np.array([0, 0, 1.25])
        if s.last is None: s.last = (hc, hd, p['hip'])
        vh = (hc - s.last[0]) / dt; vd = (hd - s.last[1]) / dt; vt = (p['hip'] - s.last[2]) / dt
        for _ in range(4):
            h = dt / 4; s.hv += (-s.h * 190 - s.hv * 13 - vh[:2] * 9.) * h; s.h += s.hv * h; s.twv += (-s.tw * 170 - s.twv * 12 - vt * 9.) * h; s.tw += s.twv * h; s.wv += (-s.w * 260 - s.wv * 15 - vd * 9.) * h; s.w += s.wv * h
        s.last = (hc, hd, p['hip'])
    def out(s, p, name, f): return dict(tails=ends(p, name, f), hem=tuple(np.clip(s.h, -.16, .16)), twist=float(np.clip(s.tw, -26, 26)), sway=tuple(np.clip(s.w, -.14, .14)))
    def toward(s, o, k):
        for a in ('h', 'hv', 'w', 'wv', 'tw', 'twv'): setattr(s, a, getattr(s, a) + (getattr(o, a) - getattr(s, a)) * k)


def clips():
    """Every frame as (pose, what follows it)."""
    dt = 1 / 60; c = Late(); L = 2 * BEAT; F = {'idle': [], 'idle2': [], 'A': [], 'B': []}; begin = {}
    for name, S in (('idle', S0), ('idle2', S2)):
        for lap in range(6):
            for i in range(L):
                p = idle(i / BEAT, S); c.step(p, dt)
                if lap == 5: F[name].append((p, c.out(p, name, i)))
                if lap == 5 and i == 0: begin[name] = c.copy()
    for name, T, a, b in (('A', TA, 'idle', 'idle2'), ('B', TB, 'idle2', 'idle')):
        c = begin[a].copy()
        for f in range(BEAT):
            p = cut(T, f); c.step(p, dt)
            if f >= 25: c.toward(begin[b], ((f - 24) / 12) ** 2)
            F[name].append((p, c.out(p, name, f)))
    return F


ARC = {'A': (1.6, 3.35, 5.6), 'B': (1.5, 3.1, 5.0)}
SHOW = {2: (.0, .34), 3: (.0, .80), 4: (.04, 1.), 5: (.20, 1.), 6: (.40, 1.), 7: (.58, 1.), 8: (.73, 1.)}
def tip_at(T, t, reach):
    p = cut(T, t); Y = rot(np.array([0, 0, 1.]), YAW); Z = np.array([0, 0, 1.]); h = Y @ np.array([0, p['root_y'], p['root_z'] + LIFT]) + Y @ rot(Z, p['spine']) @ np.array(p['handR']); return h + unit(Y @ np.array(p['blade'])) * reach
def crescent(name, f, view, size):
    """The one bright shape: a clean arc that opens with the blade and closes from its tail."""
    if f not in SHOW: return None
    T = TA if name == 'A' else TB; P = [tip_at(T, t, 1.30) for t in ARC[name]]; a, b, c = P; n = unit(np.cross(b - a, c - a)); x = unit(b - a); y = np.cross(n, x)
    B2, C2 = (b - a) @ x, np.array([(c - a) @ x, (c - a) @ y]); cy_ = (C2 @ C2 - B2 * C2[0]) / (2 * C2[1]); cen = a + x * B2 / 2 + y * cy_; r = np.linalg.norm(a - cen)
    ang = lambda q: np.arctan2((q - cen) @ y, (q - cen) @ x); a0, a1, a2 = ang(a), ang(b), ang(c); sg = 1 if (((a1 - a0) + np.pi) % (2 * np.pi) - np.pi) > 0 else -1
    span_ = (sg * (a2 - a0)) % (2 * np.pi); lo, hi = SHOW[f]; u = np.linspace(lo, hi, 90); th = a0 + sg * span_ * u; thin = 1 if f <= 4 else max(.18, 1 - (f - 4) * .15)
    v = (u - lo) / (hi - lo); w = .30 * r * thin * np.sin(np.pi * u ** 1.25 * .985) ** .85 * np.minimum(1, np.sqrt(np.clip(v / .30, 0, 1))) * (np.minimum(1, np.sqrt(np.clip((1 - v) / .10, 0, 1))) if hi < 1 else 1)
    ring = lambda R_: cen + (np.cos(th)[:, None] * x + np.sin(th)[:, None] * y) * np.asarray(R_).reshape(-1, 1)
    an = np.radians(8.); up = np.array([0, np.sin(an), np.cos(an)]); cx, cz, span = view; k = size / span; s = lambda P: np.stack([(P[:, 0] - cx) * k + size / 2, size / 2 - (P @ up - cz) * k], -1)
    return s(ring(np.full(90, r))), s(ring(r - w))


def paint_arc(img, arc, size):
    if arc is None: return img
    o, i = arc; ss = 4; m = np.zeros((size * ss, size * ss), np.uint8); e = m.copy(); cv2.fillPoly(m, [np.round(np.r_[o, i[::-1]] * ss * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    g = i + (o - i) * .72; cv2.fillPoly(e, [np.round(np.r_[o, g[::-1]] * ss * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    m, e = (cv2.resize(x, (size, size), interpolation=cv2.INTER_AREA).astype(F) / 255 for x in (m, e))
    for a, c in ((m, '#fff4df'), (e, '#f0a45c')):
        c = hexc(c); img = np.dstack([img[..., :3] * (1 - a[..., None]) + c * a[..., None], img[..., 3] * (1 - a) + a])
    return img


VIEW = (.06, 1.36, 3.96)
def job(a):
    name, i, p, cl, size, op, ss = a; cv2.setNumThreads(1)
    im = render(build(to_build(p, op), yaw=YAW, **cl)['scene'], size, VIEW, ss=ss)
    if name in ARC: im = paint_arc(im, crescent(name, i, VIEW, size), size)
    return name, i, (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)


def run(jobs):
    with ProcessPoolExecutor(2) as ex: return list(ex.map(job, jobs, chunksize=4))


if __name__ == '__main__':
    F_ = clips(); size = 380; pick = [('idle', i) for i in (0, 18, 54)] + [('idle2', i) for i in (0, 18, 54)] + [('A', i) for i in (1, 2, 3, 4, 5, 7, 10, 14, 18, 22, 28, 35)] + [('B', i) for i in (1, 2, 3, 4, 5, 7, 10, 14, 18, 22, 28, 35)]
    R_ = run([(n, i, *F_[n][i], size, 1., 2) for n, i in pick]); bg = '#1a1514'; T = []
    for n, i, im in R_:
        o = over(im.astype(F) / 255, bg).copy(); cv2.putText(o, f'{n} {i}', (10, 24), 0, .6, (200, 200, 200), 1, cv2.LINE_AA); T.append(o)
    big = [over(im.astype(F) / 255, bg) for n, i, im in run([(n, i, *F_[n][i], 760, 1., 3) for n, i in (('idle2', 24), ('A', 4), ('B', 5), ('B', 10))])]
    cv2.imwrite('/tmp/chibi_big.jpg', np.vstack([np.hstack(big[:2]), np.hstack(big[2:])]), [cv2.IMWRITE_JPEG_QUALITY, 90])
    cv2.imwrite('/tmp/chibi.jpg', np.vstack([np.hstack(T[r * 6:r * 6 + 6]) for r in range(5)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
