"""The night itself: a deep sky, the milky way with its dust lanes, and thousands of stars nobody placed by hand."""
import numpy as np, cv2, sys
W, H = 1600, 850
S = 2  # stars are drawn finer than the picture
r = np.random.default_rng(41)
def noise(f, sd, oct=6, gain=.55, w=W, h=H):
    q = np.random.default_rng(sd); out = np.zeros((h, w), np.float32); amp, tot = 1, 0
    for o in range(oct):
        n = f * 2 ** o; g = q.random((int(n * h / w) + 4, int(n) + 4)).astype(np.float32)
        fx, fy = q.random(2); M = np.float32([[w / n, 0, -w / n * (1 + fx)], [0, w / n, -w / n * (1 + fy)]])
        out += amp * cv2.warpAffine(g, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); tot += amp; amp *= gain
    return out / tot
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u, v = xx / W, yy / W
wx, wy = (noise(3, 1) - .5) * .16, (noise(3, 2) - .5) * .16
# the band rises from the left horizon and leans over to the upper right
a = np.radians(-27); cx, cy = .52, .165
s = (u + wx - cx) * np.cos(a) + (v + wy - cy) * np.sin(a); d = -(u + wx - cx) * np.sin(a) + (v + wy - cy) * np.cos(a)
wide = .062 + .034 * np.exp(-((s - .05) / .22) ** 2)
core = np.exp(-np.abs(d / wide) ** 1.7); halo = np.exp(-np.abs(d / (wide * 2.6)) ** 1.5)
n1, n2, n3 = noise(6, 3), noise(11, 4), noise(5, 5, 7, .62)
lane = np.exp(-((d - .012 - .05 * (n1 - .5)) / (.018 + .02 * n2)) ** 2)  # the dark rift along the middle
dust = np.clip((n3 - .47) * 6.5, 0, 1) * np.exp(-np.abs(d / (wide * 1.2)) ** 2)
veil = np.clip(1 - .72 * lane * np.clip(n2 * 2.2 - .35, 0, 1) - .60 * dust, .06, 1)
t = np.clip(v / (H / W) / .80, 0, 1)
hexc = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32) ** 2.2  # noqa: E731
top, mid, low = hexc("05081a"), hexc("0a142c"), hexc("1b3048")
k = t[..., None]; sky = top * (1 - k) ** 1.6 + mid * (1 - (1 - k) ** 1.6) * (1 - k ** 3) + low * k ** 3 * .9
sky = sky * (1 + .55 * (noise(2, 9, 4) - .5))[..., None]
cool, warm, rose = np.array((.58, .70, 1.0), np.float32), np.array((1.0, .80, .60), np.float32), np.array((.95, .55, .62), np.float32)
heart = np.exp(-((s - .10) / .20) ** 2)[..., None]
tone = np.array((.62, .70, 1.0), np.float32) * (1 - .62 * heart) + np.array((1.0, .78, .66), np.float32) * .62 * heart
sky += tone * (.050 * core * veil ** 1.35 * np.clip(.15 + 1.75 * (n1 * .5 + n2 * .5), 0, 2) ** 1.6 + .0060 * halo * (.5 + n1))[..., None]
for q in range(5):  # a few faint clouds of glowing gas in it
    x, y, rad = [(.33, .245, .030), (.61, .125, .024), (.73, .07, .032), (.47, .19, .018), (.20, .30, .024)][q]
    sky += rose * (.010 * np.exp(-(((u + wx * .6 - x) ** 2 + (v + wy * .6 - y) ** 2) / rad ** 2)) * np.clip(n2 * 2.4 - .6, 0, 1.5))[..., None]
# stars: many faint, few bright; thicker where the band is; none quite the same colour
big = np.zeros((H * S, W * S, 3), np.float32)
dens = (.14 + core * veil * (.6 + .8 * n1) + .25 * halo) * (1 - .35 * t); dens /= dens.max()
def temper(n):
    c = r.beta(2.2, 2.0, n); return np.stack([np.interp(c, (0, .35, .6, 1), (1.0, 1.0, .92, .66)), np.interp(c, (0, .35, .6, 1), (.66, .88, .95, .80)), np.interp(c, (0, .35, .6, 1), (.38, .72, 1.0, 1.0))], -1).astype(np.float32)
def scatter(n, lo, hi, p, rad):
    x, y = r.random(n * 3) * W, r.random(n * 3) * H * .86; keep = r.random(n * 3) < dens[y.astype(int), x.astype(int)] ** .8 * 1.25; x, y = x[keep][:n], y[keep][:n]
    m = lo * (r.random(len(x)) + 1e-4) ** (-1 / p); m = np.minimum(m, hi); c = temper(len(x)) * m[:, None]
    return x, y, c
def splat(x, y, c, sig):
    X, Y = x * S, y * S; R_ = int(np.ceil(sig * 3)); x0, y0 = np.floor(X).astype(int), np.floor(Y).astype(int)
    for dy in range(-R_, R_ + 1):
        for dx in range(-R_, R_ + 1):
            q = np.exp(-((x0 + dx + .5 - X) ** 2 + (y0 + dy + .5 - Y) ** 2) / (2 * sig ** 2)); i, j = np.clip(y0 + dy, 0, H * S - 1), np.clip(x0 + dx, 0, W * S - 1)
            np.add.at(big, (i, j), c * q[:, None])
splat(*scatter(60000, .006, .08, 1.5, 1), .60)
splat(*scatter(5200, .040, .26, 1.7, 1), .74)  # nothing brighter: the bright ones are real, and the page sets them
st = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA) * 1.7
ext = (1 - .75 * np.clip((t - .55) / .45, 0, 1))[..., None]  # near the horizon the air swallows them
sky += st * ext + cv2.GaussianBlur(st, (0, 0), 2.6) * .35
np.save("raw/night.npy", sky.astype(np.float16)); np.save("raw/band.npy", (core * veil).astype(np.float16))
if __name__ == "__main__":
    from mix import agx
    cv2.imwrite("out/night.jpg", (agx(sky, 3.0)[..., ::-1] * 255 + .5).astype(np.uint8), [1, 92])
