"""A still of the sky theme: night + figures of star dust + what lies under it."""
import sys, numpy as np, cv2
from mix import *; import figures as FG
W, H = 1600, 850
SPOTS = [("fox", 172, 146, 2.10, -8), ("kettle", 408, 142, 1.56, 5), ("hare", 648, 132, 1.52, -4), ("lantern", 470, 336, 1.18, -7), ("stag", 1112, 150, 2.05, 5), ("boat", 874, 138, 1.52, -6), ("owl", 800, 330, 1.18, 5)]
BODY = dict(fox=(1, 7), lantern=(9,), kettle=(0,), owl=(0, 1), stag=(1,), book=(2, 5), moth=(2, 3, 4, 5), key=(0, 1, 2), boat=(0, 3), hare=(5,), wagon=(0,), cup=(0,))
def nz(f, sd, oct=5, w=W, h=H):
    q = np.random.default_rng(sd); out = np.zeros((h, w), np.float32); amp, tot = 1, 0
    for o in range(oct):
        n = f * 2 ** o; g = q.random((int(n * h / w) + 4, int(n) + 4)).astype(np.float32); M = np.float32([[w / n, 0, -w / n * 1.4], [0, w / n, -w / n * 1.6]])
        out += amp * cv2.warpAffine(g, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); tot += amp; amp *= .58
    return out / tot
def place(p, x, y, s, lean):
    a = np.radians(lean); return (((np.asarray(p) - 50) @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])) * s + (x, y)) * 1.25
def dust(name, x, y, s, lean, hold, sd, n=560):
    r = np.random.default_rng(sd); L = FG.lines(name); w = [np.hypot(*np.diff(p, axis=0).T).sum() * k for p, k in L]; tot = sum(w); P, B = [], []; n = int(n * (s / 1.5) ** .8)
    for (p, k), q in zip(L, w):
        m = max(3, int(n * q / tot)); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = r.random(m) * d[-1]
        # the line comes and goes, as if one only half saw it
        ph = r.random(3) * 6.28; ln = d[-1]; vis = .62 + .38 * np.sin(t / 13 + ph[0]) * np.sin(t / 7.3 + ph[1]); ok = r.random(m) < .35 + .75 * vis; t = t[ok]; m = len(t)
        P.append(np.stack([np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])], -1) + r.normal(0, .75, (m, 2)) * (1 + 2.6 * (r.random((m, 1)) < .22))); B.append(k * vis[ok])
    P, B = np.vstack(P), np.concatenate(B); Q0 = place(P, x, y, s, lean); far = np.array((x, y)) * 1.25 + r.normal(0, 1, P.shape) * np.array((120, 74))
    late = np.clip(hold * 1.5 - r.random(len(P)) * .5, 0, 1)[:, None]; late = late * late * (3 - 2 * late); m = .085 * (r.random(len(P)) + 1e-3) ** (-1 / 1.7); m = np.minimum(m, 1.5) * (.5 + .6 * B)
    return far * (1 - late) + Q0 * late, m * (.35 + .65 * late[:, 0]), late[:, 0], r
def light(im, xy, m, col, sig):
    S = 2; big = np.zeros((H * S, W * S, 3), np.float32); X, Y = xy.T * S; R_ = int(np.ceil(sig * 3)); x0, y0 = np.floor(X).astype(int), np.floor(Y).astype(int); col = np.broadcast_to(col, (len(X), 3))
    for dy in range(-R_, R_ + 1):
        for dx in range(-R_, R_ + 1):
            i, j = y0 + dy, x0 + dx; ok = (i >= 0) & (i < H * S) & (j >= 0) & (j < W * S); q = np.exp(-((x0 + dx + .5 - X) ** 2 + (y0 + dy + .5 - Y) ** 2) / (2 * sig ** 2)) * m; np.add.at(big, (i[ok], j[ok]), q[ok][:, None] * col[ok])
    q = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA); im += q; return q
def cloud(name, x, y, s, lean, sd):
    """The figure as a faint cloud: thick in places, open in others, with no edge one could follow."""
    M = np.zeros((H, W), np.float32); L = FG.lines(name)
    for i in BODY[name]: cv2.fillPoly(M, [np.int32(place(L[i][0], x, y, s, lean) * 8)], 1.0, cv2.LINE_AA, 3)
    E = np.zeros((H, W), np.float32)
    for p, k in L: cv2.polylines(E, [np.int32(place(p, x, y, s, lean) * 8)], False, float(k), max(1, int(2 * s)), cv2.LINE_AA, 3)
    n = np.clip(nz(9, sd) * 2.6 - .75, 0, 1.4); return cv2.GaussianBlur(M, (0, 0), 7 * s) * n * .55 + cv2.GaussianBlur(E, (0, 0), 1.9 * s) * (.62 + .55 * n) * .8
def temper(r, n):
    c = r.beta(2, 1.6, n)[:, None]; return (np.array((1.0, .66, .36)) * (1 - c) + np.array((1.0, .90, .74)) * c).astype(np.float32)
def still(holds, gains, out, k=1.0):
    im = np.load("raw/night.npy").astype(np.float32) * .62; haze = np.zeros_like(im)
    for i, ((name, x, y, s, a), h) in enumerate(zip(SPOTS, holds)):
        P, m, l, r = dust(name, x, y, s, a, h, 100 + i); haze += light(im, P, m * .62 * k, temper(r, len(P)), .92) * h
        j = r.choice(len(P), 13, replace=False); light(im, P[j], r.uniform(.35, 1.25, 13) * (.4 + .6 * l[j]), temper(r, 13), 1.6)
        hh = np.clip(h * 1.6 - .6, 0, 1); im += cloud(name, x, y, s, a, 30 + i)[..., None] * (np.array((.95, .66, .46), np.float32) if i % 2 == 0 else np.array((.70, .66, .80), np.float32)) * .046 * hh * k
    im += cv2.GaussianBlur(haze, (0, 0), 9) * .22
    L, meta = load("sky"); g = sum(L[q] * v for q, v in gains.items()); a = cv2.resize(L["a"], (W, H))[..., None]; g = cv2.resize(g, (W, H)); im = im * (1 - a) + g
    cv2.imwrite(out, (agx(glare(im, .10), 3.0)[..., ::-1] * 255 + .5).astype(np.uint8), [1, 92])
if __name__ == "__main__":
    still([1, 1, 1, 1, 1, 1, 1], dict(cold=.26, fire=1.4, tent1=1, tent2=1.6, tent3=.9, lantern=1.5), "out/sky_3.jpg")
