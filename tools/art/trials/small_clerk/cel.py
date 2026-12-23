"""Clean cel shading: flat colour, one shadow tone with a hard edge, one thin line."""
import ctypes, os
import numpy as np
import cv2
F = np.float32
_here = os.path.dirname(os.path.abspath(__file__)); _so = os.path.join(_here, 'librast.so')
if not os.path.exists(_so):
    import subprocess; subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', _so, os.path.join(_here, 'rast.c'), '-lm'], check=True)
_l = ctypes.CDLL(_so)
_p = lambda a: a.ctypes.data_as(ctypes.c_void_p)


def hexc(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def unit(v):
    v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


class Mat:
    """A flat colour and its shadow. paint(u, v, base, shade) may colour parts of it by surface coordinates."""
    def __init__(s, base, shade, th=.12, paint=None, line=None, back=None, lit=True, recv=True, spec=None):
        s.base, s.shade, s.th, s.paint, s.lit, s.recv, s.spec = hexc(base), hexc(shade), th, paint, lit, recv, spec
        s.line = hexc(line) if line else None
        s.back = tuple(hexc(c) for c in back) if back else None


class Scene:
    def __init__(s): s.V, s.N, s.U, s.T, s.P, s.mats, s.grp, s.n = [], [], [], [], [], [], [], 0

    def grid(s, P, mat, group, closed_u=False, closed_v=False, normals=None, flip=False, uv=None, xf=None, cast=True):
        """P[i, j] is a surface of points; i runs along v (0..1), j along u (0..1)."""
        P = np.asarray(P, float); n, m = P.shape[:2]
        a = np.roll(P, -1, 1) - np.roll(P, 1, 1) if closed_u else np.gradient(P, axis=1)
        b = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed_v else np.gradient(P, axis=0)
        N = np.cross(a, b); L = np.linalg.norm(N, axis=-1)
        bad = L < 1e-9
        N = unit(N)
        if bad.any():      # the poles take the mean of the next ring
            for i in (0, n - 1):
                if bad[i].any(): N[i] = unit(N[1 if i == 0 else n - 2].mean(0))
        if flip: N = -N
        if normals is not None: N = unit(normals(P, N))
        if xf is not None: P, N = P @ xf[0].T + xf[1], N @ xf[0].T
        u, v = np.meshgrid(np.linspace(0, 1, m, endpoint=not closed_u), np.linspace(0, 1, n, endpoint=not closed_v)) if uv is None else uv
        ii, jj = np.meshgrid(np.arange(n if closed_v else n - 1), np.arange(m if closed_u else m - 1), indexing='ij')
        k = lambda i, j: (i % n) * m + (j % m)
        A, B, C, D = k(ii, jj), k(ii, jj + 1), k(ii + 1, jj + 1), k(ii + 1, jj)
        T = np.concatenate([np.stack([A, B, C], -1).reshape(-1, 3), np.stack([A, C, D], -1).reshape(-1, 3)])
        s.V.append(P.reshape(-1, 3)); s.N.append(N.reshape(-1, 3)); s.U.append(np.stack([u, v], -1).reshape(-1, 2)); s.T.append(T + s.n)
        s.P.append(np.full(len(T), len(s.mats))); s.mats.append((mat, cast)); s.grp.append(group); s.n += n * m


def render(sc, size, view, ss=3, light=(-.45, -.62, .64), line=(2.0, 1.2), pitch=8., back_line='#1d1418', rim=None, shadow=2400):
    """view: (centre x, centre height, units across). Returns premultiplied RGBA, 0..1."""
    W = H = size * ss; cx, cz, span = view; k = W / span
    a = np.radians(pitch); up, dep = np.array([0, np.sin(a), np.cos(a)]), np.array([0, np.cos(a), -np.sin(a)])
    V = np.concatenate(sc.V); N = np.concatenate(sc.N); U = np.concatenate(sc.U).astype(F); T = np.concatenate(sc.T).astype(np.int32); P = np.concatenate(sc.P).astype(np.int32)
    near = np.concatenate([.085 * np.clip((u[:, 1] - .2) / .25, 0, 1) if g == 'skirt' else np.zeros(len(u)) for u, g in zip(sc.U, sc.grp)])      # the coat wins over a knee that touches it
    S = np.stack([(V[:, 0] - cx) * k + W / 2, H / 2 - (V @ up - cz) * k, V @ dep - near], -1).astype(F)
    D = np.full(W * H, 1e9, F); I = np.full(W * H, -1, np.int32); NO = np.zeros((W * H, 3), F); UO = np.zeros((W * H, 2), F)
    n32 = N.astype(F); _l.raster(W, H, _p(S), _p(n32), _p(U), len(T), _p(T), _p(P), _p(D), _p(I), _p(NO), _p(UO))
    # the lamp's own picture of him, for the shadows he throws on himself
    l = unit(np.array(light)); lu = unit(np.cross([0, 0, 1.], l)); lv = np.cross(l, lu); M = shadow; ks = M / 4.4
    c0 = np.array([cx, 0, 1.3]); cast = np.array([m[1] for m in sc.mats])[P]
    proj = lambda X: np.stack([((X - c0) @ lu) * ks + M / 2, ((X - c0) @ lv) * ks + M / 2, -(X - c0) @ l], -1).astype(F)
    LV = proj(V); LD = np.full(M * M, 1e9, F); Tc = np.ascontiguousarray(T[cast]); Pc = np.ascontiguousarray(P[cast])
    _l.raster(M, M, _p(LV), None, None, len(Tc), _p(Tc), _p(Pc), _p(LD), None, None, None)
    hit = np.flatnonzero(I >= 0); id_ = I[hit]
    x, y = (hit % W + .5 - W / 2) / k + cx, (H / 2 - (hit // W + .5)) / k + cz
    X = np.outer(x, [1, 0, 0]) + np.outer(y, up) + np.outer(D[hit], dep)
    nn = unit(NO[hit]).astype(F); facing = nn @ dep; isback = facing > .02; nn[isback] *= -1
    q = proj(X + nn * .012); sh = np.zeros(len(hit), np.uint8); _l.lookup(len(hit), _p(q), M, M, _p(LD), ctypes.c_float(.02), _p(sh))
    nl = nn @ l.astype(F); col = np.zeros((len(hit), 3), F); u, v = UO[hit, 0], UO[hit, 1]
    order = np.argsort(id_, kind='stable'); cut = np.r_[0, np.flatnonzero(np.diff(id_[order])) + 1, len(order)]
    for a_, b_ in zip(cut[:-1], cut[1:]):
        j = order[a_:b_]; m = sc.mats[id_[j[0]]][0]
        base, shade = np.broadcast_to(m.base, (len(j), 3)).copy(), np.broadcast_to(m.shade, (len(j), 3)).copy()
        if m.paint: m.paint(u[j], v[j], base, shade)
        if m.back: b = isback[j]; base[b], shade[b] = m.back
        dark = np.zeros(len(j), bool)
        if m.lit: dark |= nl[j] < m.th
        if m.recv: dark |= (sh[j] > 0) & (m.recv(u[j], v[j]) if callable(m.recv) else True)
        c = np.where(dark[:, None], shade, base)
        if m.spec is not None:
            hl, col2 = m.spec(u[j], v[j], nn[j], dark); c[hl] = col2
        col[j] = c
    img = np.zeros((H * W, 3), F); img[hit] = col; img = img.reshape(H, W, 3)
    al = (I >= 0).reshape(H, W)
    g = np.full(len(sc.grp) + 1, -1, np.int32); names = {}; 
    for i, s_ in enumerate(sc.grp): g[i] = names.setdefault(s_, len(names))
    G = g[I].reshape(H, W); Z = np.where(I >= 0, D, 50).reshape(H, W)
    H_ = G == names.get('hair', -9); T_ = G == names.get('tail_', -9)
    out_ = np.zeros((H, W), np.uint8); inn = np.zeros((H, W), np.uint8); own = np.zeros((H, W), np.uint8)
    for ax in (0, 1):
        A, B = (slice(None, -1), slice(1, None)) if ax == 0 else (slice(None), slice(None)), None
        s1 = (slice(None, -1), slice(None)) if ax == 0 else (slice(None), slice(None, -1)); s2 = (slice(1, None), slice(None)) if ax == 0 else (slice(None), slice(1, None))
        e_out = al[s1] != al[s2]; dz = np.abs(Z[s1] - Z[s2]); same = G[s1] == G[s2]
        e_in = al[s1] & al[s2] & (~same & (G[s1] != g[-1])); e_sm = al[s1] & al[s2] & same & (dz > np.where(H_[s1], getattr(sc, 'hair_dz', .022), np.where(T_[s1], .09, .055)))
        out_[s1] |= e_out; inn[s1] |= e_in; own[s1] |= e_sm
    nc, lab, st, _ = cv2.connectedComponentsWithStats(own, connectivity=8)      # crumbs of line are dropped, strokes stay
    if nc > 1: inn |= ((st[:, cv2.CC_STAT_AREA] >= getattr(sc, 'crumb', .055) * k)[lab] & (own > 0)).astype(np.uint8)
    ker = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    ro, ri = max(1, round(line[0] * ss / 2)), max(1, round(line[1] * ss / 2))
    lo, li = cv2.dilate(out_, ker(ro)) > 0, cv2.dilate(inn, ker(ri)) > 0
    dark = hexc(back_line); img[li & al] = img[li & al] * .30 + dark * .45
    img[lo] = dark; al = al | lo
    A = al.astype(F); rgba = np.dstack([img * A[..., None], A])
    return cv2.resize(rgba, (size, size), interpolation=cv2.INTER_AREA)


def rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); x, y, z = axis
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) * c + s * K + (1 - c) * np.outer(axis, axis)


def spline(P, n):
    """A smooth line through the points, evenly walked."""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, 16, endpoint=False)[:, None]; a, b, c, d = Q[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    L = np.vstack(out + [P[-1:]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, L[:, i]) for i in range(3)], -1)


def tube(line, r, m=20, up=(0, 1, 0), flat=1.0, caps=True, power=1.0):
    """A tube along a line. r: radius at each point; flat: height of the section against its width (number or array)."""
    line = np.asarray(line, float); n = len(line); r = np.broadcast_to(np.asarray(r, float), n).copy(); flat = np.broadcast_to(np.asarray(flat, float), n)
    T = unit(np.gradient(line, axis=0)); up = np.broadcast_to(np.asarray(up, float), (n, 3)); S = unit(np.cross(T, up)); O = np.cross(S, T)
    if caps:   # close the ends roundly
        def end(i, d):
            q = np.linspace(0, 1, 6)[1:] * np.pi / 2; return [(line[i] + d * T[i] * r[i] * np.sin(x), r[i] * np.cos(x) + 1e-5, i) for x in q]
        a, b = end(0, -1)[::-1], end(n - 1, 1); L = [x[0] for x in a] + list(line) + [x[0] for x in b]; R = [x[1] for x in a] + list(r) + [x[1] for x in b]; J = [x[2] for x in a] + list(range(n)) + [x[2] for x in b]
        line, r, S, O, flat = np.array(L), np.array(R), S[J], O[J], flat[J]
    th = np.linspace(0, 2 * np.pi, m, endpoint=False); c, s = np.cos(th), np.sin(th)
    if power != 1: c, s = np.sign(c) * np.abs(c) ** power, np.sign(s) * np.abs(s) ** power
    return line[:, None] + S[:, None] * (c[None, :, None] * r[:, None, None]) + O[:, None] * (s[None, :, None] * (r * flat)[:, None, None])
