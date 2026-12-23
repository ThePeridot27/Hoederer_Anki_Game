"""A small paint engine: shapes are drawn as lines on paper, given a soft relief, lit by one
lamp and laid down in flat steps of colour with ink on top. Everything is a curve, so a
drawing can be rendered small to look at and large to keep."""
import math
import numpy as np
import cv2
import cairocffi as cairo

F = np.float32
rng = np.random.default_rng(7)


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def mix(a, b, t):
    return a * (1 - t) + b * t


def step(x, e, s):
    t = np.clip((x - (e - s)) / (2 * s + 1e-6), 0, 1)
    return t * t * (3 - 2 * t)


def curve(pts, closed=False, n=14):
    """A smooth line through the points. A point written (x, y, 1) is a corner."""
    P = [(float(p[0]), float(p[1])) for p in pts]
    C = [len(p) > 2 and bool(p[2]) for p in pts]
    m = len(P)
    if m < 3:
        a, b = np.array(P[0]), np.array(P[-1])
        return np.array([a + (b - a) * t for t in np.linspace(0, 1, n)])
    out = []
    segs = m if closed else m - 1
    for i in range(segs):
        p1, p2 = np.array(P[i]), np.array(P[(i + 1) % m])
        d = np.linalg.norm(p2 - p1) + 1e-6
        if C[i] or (not closed and i == 0):
            t1 = None
        else:
            p0 = np.array(P[(i - 1) % m])
            d0 = np.linalg.norm(p1 - p0) + 1e-6
            t1 = ((p1 - p0) / d0 * d + (p2 - p1) / d * d0) / (d + d0) * d
        j = (i + 1) % m
        if C[j] or (not closed and j == m - 1):
            t2 = None
        else:
            p3 = np.array(P[(j + 1) % m])
            d3 = np.linalg.norm(p3 - p2) + 1e-6
            t2 = ((p2 - p1) / d * d3 + (p3 - p2) / d3 * d) / (d + d3) * d
        if t1 is None and t2 is None:
            t1 = t2 = p2 - p1
        elif t1 is None:
            t1 = (p2 - p1) * 1.5 - t2 * .5
        elif t2 is None:
            t2 = (p2 - p1) * 1.5 - t1 * .5
        for k in range(n):
            t = k / n
            h = (2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2)
            out.append(p1 * h[0] + t1 * h[1] + p2 * h[2] + t2 * h[3])
    if not closed:
        out.append(np.array(P[-1]))
    return np.array(out)


def resample(line, n):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    t = np.linspace(0, d[-1], n)
    return np.c_[np.interp(t, d, line[:, 0]), np.interp(t, d, line[:, 1])]


def normals(line):
    g = np.gradient(line, axis=0)
    g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-6
    return np.c_[-g[:, 1], g[:, 0]]


def ribbon(line, w):
    """Outline of a stroke whose half width along the way is w (array or function of 0..1)."""
    t = np.linspace(0, 1, len(line))
    h = w(t) if callable(w) else np.broadcast_to(np.asarray(w, float), t.shape)
    nn = normals(line)
    return np.r_[line + nn * h[:, None], (line - nn * h[:, None])[::-1]]


def pressure(t, a=.15, b=.15, lo=0.):
    """A pen put down softly and lifted softly."""
    up = np.clip(t / max(a, 1e-3), 0, 1)
    dn = np.clip((1 - t) / max(b, 1e-3), 0, 1)
    return lo + (1 - lo) * np.sin(up * np.pi / 2) * np.sin(dn * np.pi / 2)


_noise = {}


def noise(shape, x0, y0, size, seed=0, stretch=None, angle=0):
    """Fixed paper grain: the same place on the page always has the same value."""
    key = (seed,)
    if key not in _noise:
        r = np.random.default_rng(seed + 100)
        n = r.normal(size=(512, 512)).astype(F)
        n = cv2.GaussianBlur(np.tile(n, (3, 3)), (0, 0), 2.2)[512:1024, 512:1024]
        _noise[key] = (n - n.mean()) / n.std()
    h, w = shape
    sx = sy = 6 / size
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    xx += x0
    yy += y0
    if angle:
        c, s = math.cos(angle), math.sin(angle)
        xx, yy = xx * c + yy * s, -xx * s + yy * c
    if stretch:
        sx /= stretch
    return cv2.remap(_noise[key], (xx * sx) % 512, (yy * sy) % 512, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


class Page:
    def __init__(self, w, h, scale=1.0):
        self.k = scale
        self.w, self.h = int(w * scale), int(h * scale)
        self.rgb = np.zeros((self.h, self.w, 3), F)
        self.a = np.zeros((self.h, self.w), F)
        self.m = [(np.eye(2), np.zeros(2))]
        self.light = np.array([-.52, -.62, .59], F)
        self.ink = hexc('2a1a1c')
        self.clips = []
        self.bend = None      # moves points on the page: how the picture is made to move

    # ---- place ----
    def push(self, x=0, y=0, s=1.0, rot=0.0, flip=False):
        a = math.radians(rot)
        M = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]) * s
        if flip:
            M = M @ np.diag([-1, 1])
        m0, t0 = self.m[-1]
        self.m.append((m0 @ M, m0 @ np.array([x, y], float) + t0))
        return self

    def pop(self):
        self.m.pop()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.pop()

    @property
    def s(self):
        return math.sqrt(abs(np.linalg.det(self.m[-1][0]))) * self.k

    def to(self, line):
        m, t = self.m[-1]
        q = np.asarray(line, float) @ m.T + t
        if self.bend is not None:
            q = self.bend(q)
        return q * self.k

    # ---- masks (cropped) ----
    def fill(self, polys, pad=4):
        """polys: list of point arrays, in local units, already smooth. Returns (x, y, mask)."""
        P = [self.to(p) for p in polys if len(p) > 1]
        if not P:
            return None
        q = np.concatenate(P)
        x0, y0 = np.floor(q.min(0) - pad).astype(int)
        x1, y1 = np.ceil(q.max(0) + pad).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, self.w), min(y1, self.h)
        if x1 - x0 < 2 or y1 - y0 < 2:
            return None
        w, h = int(x1 - x0), int(y1 - y0)
        stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_A8, w)
        buf = bytearray(stride * h)
        sf = cairo.ImageSurface(cairo.FORMAT_A8, w, h, buf, stride)
        c = cairo.Context(sf)
        c.set_source_rgba(1, 1, 1, 1)
        c.set_fill_rule(cairo.FILL_RULE_WINDING)
        for p in P:
            c.move_to(p[0, 0] - x0, p[0, 1] - y0)
            for a, b in p[1:]:
                c.line_to(a - x0, b - y0)
            c.close_path()
            c.fill()
        sf.flush()
        m = np.frombuffer(buf, np.uint8).reshape(h, stride)[:, :w].astype(F) / 255
        return int(x0), int(y0), m

    def crop(self, big, box):
        """Cut a (x, y, mask) out to another box."""
        x, y, w, h = box
        out = np.zeros((h, w), F)
        if big is None:
            return out
        bx, by, m = big
        ax, ay = max(x, bx), max(y, by)
        zx, zy = min(x + w, bx + m.shape[1]), min(y + h, by + m.shape[0])
        if zx > ax and zy > ay:
            out[ay - y:zy - y, ax - x:zx - x] = m[ay - by:zy - by, ax - bx:zx - bx]
        return out

    # ---- paint ----
    def lay(self, got, col, alpha=1.0, keep=False, mode='over'):
        """Lay colour on the page through a mask. keep: only where there is paint already."""
        if got is None:
            return
        x, y, m = got
        m = m * alpha
        if self.clips:
            m = m * self.crop(self.clips[-1], (x, y, m.shape[1], m.shape[0]))
        h, w = m.shape
        R = self.rgb[y:y + h, x:x + w]
        A = self.a[y:y + h, x:x + w]
        if keep:
            m = m * (A > 0)
        col = np.asarray(col, F)
        if col.ndim == 1:
            col = col[None, None, :]
        mm = m[..., None]
        if mode == 'mul':
            R[:] = R * (1 - mm + mm * col)
            return
        if mode == 'screen':
            R[:] = 1 - (1 - R) * (1 - mm * col)
            return
        if mode == 'add':
            R[:] = np.clip(R + mm * col, 0, 1)
            return
        if keep:
            R[:] = R * (1 - mm) + col * mm
            return
        na = m + A * (1 - m)
        R[:] = (col * mm + R * (A * (1 - m))[..., None]) / np.maximum(na, 1e-5)[..., None]
        A[:] = na

    def clip(self, got):
        """Paint only inside this mask until unclip()."""
        if self.clips and got is not None:
            x, y, m = got
            got = (x, y, m * self.crop(self.clips[-1], (x, y, m.shape[1], m.shape[0])))
        self.clips.append(got)

    def unclip(self):
        self.clips.pop()

    def pen(self, pts, w=4, col=None, a=.2, b=.2, lo=0., alpha=1., smooth=True, mode='over', keep=False, prof=None, blur=0):
        line = curve(pts) if smooth else np.asarray(pts, float)
        line = resample(line, max(12, len(line)))
        f = prof or (lambda t: pressure(t, a, b, lo))
        got = self.fill([ribbon(line, lambda t: f(t) * w / 2)], pad=4 + blur * 3 * self.s)
        if got and blur:
            got = (got[0], got[1], cv2.GaussianBlur(got[2], (0, 0), blur * self.s))
        self.lay(got, self.ink if col is None else col, alpha, mode=mode, keep=keep)

    def cast(self, got, dx, dy, blur, col=(.62, .5, .58), alpha=1.):
        """Shadow of a shape on whatever is painted already."""
        if got is None:
            return
        x, y, m = got
        s = self.s
        p = int(blur * s * 2.5 + 2)
        mm = cv2.copyMakeBorder(m, p, p, p, p, cv2.BORDER_CONSTANT, value=0)
        if blur:
            mm = cv2.GaussianBlur(mm, (0, 0), max(blur * s, .3))
        x, y = int(x - p + dx * s), int(y - p + dy * s)
        cx, cy = max(0, -x), max(0, -y)
        mm = mm[cy:, cx:]
        x, y = max(x, 0), max(y, 0)
        mm = mm[:max(0, self.h - y), :max(0, self.w - x)]
        if mm.size:
            self.lay((x, y, mm), np.array(col, F), alpha, keep=True, mode='mul')

    def relief(self, got, puff, folds=(), power=1.0):
        """Height of the form: round at the edges, plus the folds drawn on it."""
        x, y, m = got
        s = self.s
        d = cv2.distanceTransform((cv2.copyMakeBorder(m, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0) > .5).astype(np.uint8), cv2.DIST_L2, 5)[1:-1, 1:-1]
        H = np.zeros_like(m)
        for r, amp in (puff if isinstance(puff, (list, tuple)) else [(puff, 1.0)]):
            r = r * s
            t = np.clip(d / r, 0, 1)
            h = np.sqrt(np.maximum(1 - (1 - t) ** 2, 0)) * r * amp
            H += cv2.GaussianBlur(h.astype(F), (0, 0), max(r * .22, .6))
        for f in folds:
            pts, w, amp = f[:3]
            opt = f[3] if len(f) > 3 else {}
            line = resample(curve(pts), 40)
            pa, pb = opt.get('a', .25), opt.get('b', .4)
            sharp = opt.get('sharp', .34)
            g = self.fill([ribbon(line, lambda t: pressure(t, pa, pb) * w / 2)], pad=w * s)
            if g is None:
                continue
            g = self.crop(g, (x, y, m.shape[1], m.shape[0]))
            H += cv2.GaussianBlur(g, (0, 0), max(w * sharp * s, .5)) * amp * s
        return H

    def shade(self, got, H, base, dark=None, dark2=None, lit=None, at=(.1, .45, .95), soft=(.06, .045, .04), bumpy=.012, wob=60, flat=1.0, back=.0, grain=1.0):
        """Lit in steps: two shadow tones, the colour itself, and a light."""
        x, y, m = got
        s = self.s
        gy, gx = np.gradient(H * flat)
        n = np.sqrt(gx * gx + gy * gy + 1)
        L = (-gx * self.light[0] - gy * self.light[1] + self.light[2]) / n
        nz = noise(m.shape, x, y, wob * s, 1)
        L = L + nz * bumpy
        ed = 1 + np.clip(noise(m.shape, x, y, 90 * s, 2), -1, 1.6) * .8
        base = np.asarray(base, F)
        g = base if base.ndim == 3 else base[None, None, :]
        if dark is None:
            dark = g * np.array([.70, .60, .66], F)
        if dark2 is None:
            dark2 = np.asarray(dark, F) * np.array([.66, .58, .68], F)
        if lit is None:
            lit = np.clip(g * 1.16 + np.array([.05, .04, .02], F), 0, 1)
        dark, dark2, lit = (np.asarray(c, F) for c in (dark, dark2, lit))
        c = dark2 + (dark - dark2) * step(L, at[0], soft[0] * ed)[..., None]
        c = c + (g - c) * step(L, at[1], soft[1] * ed)[..., None]
        c = c + (lit - c) * step(L, at[2], soft[2] * ed)[..., None]
        if back:   # a little sky light from behind on the shadow side
            r = step(-(-gx * .75 - gy * .1) / n * -1, .62, .16)
            c = c + (np.array([.52, .5, .62], F) - c) * (r * back)[..., None]
        c = c * (1 + noise(m.shape, x, y, 7 * s, 3) * .012 * grain + noise(m.shape, x, y, 60 * s, 4) * .022 * grain)[..., None]
        return np.clip(c, 0, 1), L

    def outline(self, line, w=5, closed=True, seed=0, alpha=1., col=None, heavy=.7):
        """Ink round a shape: thicker on the side away from the light, never quite even."""
        q = resample(np.r_[line, line[:1]] if closed else line, max(60, int(len(line) * 1.5)))
        nn = normals(q)
        area = np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1])
        if area > 0:
            nn = -nn
        side = -(nn @ self.light[:2])
        t = np.linspace(0, 1, len(q))
        r = np.random.default_rng(seed)
        wob = np.interp(t, np.linspace(0, 1, 13), r.uniform(.72, 1.25, 13))
        h = w / 2 * (.62 + heavy * np.clip(side, -.4, 1)) * wob
        if not closed:
            h = h * pressure(t, .1, .1)
        h = np.maximum(h, w * .1)
        self.lay(self.fill([ribbon(q, h)]), self.ink if col is None else col, alpha)

    def part(self, pts, base, puff=40, folds=(), lines=(), w=5, drop=None, grad=None, smooth=True, ink=True, seed=0, tex=None, after=None, col=None, n=14, cr=(), **kw):
        """One piece: shadow under it, form, colour, folds, ink."""
        line = curve(pts, True, n) if smooth else np.asarray(pts, float)
        got = self.fill([line])
        if got is None:
            return None, line
        if drop:
            self.cast(got, *drop)
        b = np.asarray(base, F)
        if grad is not None:
            b = self.gradient(got, grad)
        if tex is not None:
            b = tex(self, got, b)
        H = self.relief(got, puff, folds)
        c, L = self.shade(got, H, b, **kw)
        self.lay(got, c)
        self.clip(got)
        if after:
            after(got, L)
        for q in cr:
            self.crease(q[0], q[1], lit=kw.get('lit'), **(q[2] if len(q) > 2 else {}))
        for ln in lines:
            opt = ln[2] if len(ln) > 2 else {}
            self.pen(ln[0], ln[1], **opt)
        self.unclip()
        if ink:
            self.outline(line, w, seed=seed, col=col)
        return got, line

    def crease(self, pts, w, dark=(.60, .50, .58), lit=None, a=.25, b=.55, alpha=.62, flip=False, line=0):
        """A fold: sharp at its ridge, fading away from the light, with a thin lit edge on the near side."""
        L = resample(curve(pts), 48)
        nn = normals(L)
        if (nn.mean(0) @ self.light[:2]) < 0:
            nn = -nn            # now points away from the lamp
        if flip:
            nn = -nn
        p = pressure(np.linspace(0, 1, 48), a, b)
        for f, al in ((1, .34), (.68, .5), (.36, .7)):
            self.lay(self.fill([np.r_[L, (L + nn * (w * f * p)[:, None])[::-1]]]), np.array(dark, F), alpha * al * 1.25, mode='mul')
        if lit is not None:
            self.lay(self.fill([np.r_[L - nn * (w * .05 * p)[:, None], (L - nn * (w * .30 * p)[:, None])[::-1]]]), np.asarray(lit, F), .5)
        if line:
            self.pen(L, line, a=a, b=b, smooth=False, alpha=.9)

    def gradient(self, got, g):
        """g: ((x0, y0), (x1, y1), [colours])"""
        x, y, m = got
        a, b = self.to([g[0]])[0], self.to([g[1]])[0]
        d = b - a
        yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]].astype(F)
        t = ((xx + x - a[0]) * d[0] + (yy + y - a[1]) * d[1]) / (d @ d)
        cols = np.array(g[2], F)
        ts = np.linspace(0, 1, len(cols))
        return np.stack([np.interp(t, ts, cols[:, i]) for i in range(3)], -1).astype(F)

    def image(self, bg=None):
        c = self.rgb * self.a[..., None]
        if bg is not None:
            bg = np.asarray(bg, F)
            c = c + bg * (1 - self.a[..., None])
        return (np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)

    def save(self, path, bg=(1, 1, 1), box=None, q=92):
        im = self.image(bg)
        if box:
            x, y, w, h = [int(v * self.k) for v in box]
            im = im[y:y + h, x:x + w]
        cv2.imwrite(path, im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q])
