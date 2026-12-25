"""Fire, worked out as gas: heat rises, draws air in from the sides, curls and cools. Writes the frames of a loop.

    python flame.py OUT KIND [--frames 64] [--seed 3]      KIND: fire | torch

Three fires are worked out and laid over one another, because a real one is deep and a single sheet of gas looks flat.
"""
import argparse
import os
import sys

import cv2
import numpy as np
from scipy.fft import dct, dst, idct, idst

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

KINDS = {  # width of the picture, height, half width of the source, lift, cooling, curl, swelling, draught
    "fire": dict(W=288, H=304, wide=44, lift=.150, cool=.0262, curl=.105, swell=.020, gust=.8, heap=24, soft=.30, calm=.976),
    "torch": dict(W=192, H=240, wide=17, lift=.150, cool=.0185, curl=.10, swell=.022, gust=.8, heap=8, soft=.30, calm=.980),
}


def noise1(t, s):
    i = np.floor(t).astype(int)
    f = t - i
    f = f * f * (3 - 2 * f)
    h = lambda k: (np.sin((k + s * 131) * 127.1) * 43758.5453) % 1  # noqa: E731
    return h(i) * (1 - f) + h(i + 1) * f


def burn(k, frames, skip, sd):
    W, H = k["W"], k["H"]
    X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    u, v, T = (np.zeros((H, W), np.float32) for _ in range(3))
    kx, ky = np.arange(1, W + 1) / (W + 1) * np.pi, (np.arange(H) + .5) / H * np.pi
    lap = (2 * np.cos(kx) - 2)[None] + (2 * np.cos(ky) - 2)[:, None]
    mv = lambda f, dt=1.0: cv2.remap(f, X - dt * u, Y - dt * v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)  # noqa: E731
    gx = lambda f: cv2.filter2D(f, -1, np.array([[-.5, 0, .5]], np.float32), borderType=cv2.BORDER_REPLICATE)  # noqa: E731
    gy = lambda f: cv2.filter2D(f, -1, np.array([[-.5], [0], [.5]], np.float32), borderType=cv2.BORDER_REPLICATE)  # noqa: E731
    out, warm = [], 160
    c = X - W / 2
    smooth = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1)).astype(np.float32)  # noqa: E731
    heap = 5 + k["heap"] * np.exp(-(c / (k["wide"] * .95)) ** 2)  # the shape the fire sits on
    n = frames + 14  # the last fourteen melt into the first
    for s in range(warm + n * skip):
        t = s / 60.0
        src = np.zeros(W, np.float32)
        for j in range(7):
            x0 = (j - 3) / 3 * k["wide"] + 9 * (noise1(np.array(t * .7), j + sd) - .5)
            w = k["wide"] * (.20 + .16 * noise1(np.array(t * 1.1), j + 40 + sd))
            a = (.34 + .76 * noise1(np.array(t * 2.1 + j * 3.1), j + 80 + sd)) * (1.20 - .62 * (abs(j - 3) / 3) ** 1.5)
            src += np.clip(a * 1.9 - .30, 0, 1.25) * np.exp(-((c[0] - x0) / w) ** 2)
        src = np.minimum(src, 1.15)
        body = smooth(heap + 9, heap - 3, Y) * src[None]
        T = np.maximum(T, body)
        w = gx(v) - gy(u)
        aw = np.abs(w)
        ex, ey = gx(aw), gy(aw)
        l = np.sqrt(ex * ex + ey * ey) + 1e-4
        u += k["curl"] * ey / l * w
        v += -k["curl"] * ex / l * w + k["lift"] * T
        g = k["gust"] * .035 * (noise1(np.array(t * 1.7), 7 + sd) - .5)
        u += g * np.clip(Y / H * 2, 0, 1)
        d = gx(u) + gy(v) - k["swell"] * T * (T > .35)
        p = idct(idst(dct(dst(d, type=1, axis=1), type=4, axis=0) / lap, type=1, axis=1), type=4, axis=0).astype(np.float32)
        u -= gx(p)
        v -= gy(p)
        v[:2] = 0
        a, b, q = mv(u), mv(v), mv(T)
        u, v, T = a * k["calm"] - .0016 * c / k["wide"], b * .998, np.clip(q, 0, 1.3)
        T = cv2.GaussianBlur(T, (0, 0), k["soft"])
        T = np.maximum(T - k["cool"] * (.45 + 1.0 * T * T), 0)
        if s >= warm and (s - warm) % skip == 0:
            out.append(T * (.35 + .65 * smooth(heap - 16, heap + 4, Y)))
    a = np.array(out)
    m = 14
    for i in range(m):  # no seam
        z = (i + .5) / m
        z = z * z * (3 - 2 * z)
        a[i] = np.sqrt(a[frames + i] ** 2 * (1 - z) + a[i] ** 2 * z)
    return a[:frames, ::-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("kind"); ap.add_argument("--frames", type=int, default=64); ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--skip", type=int, default=3)
    A = ap.parse_args()
    k = KINDS[A.kind]
    lay = [burn(k, A.frames, A.skip, A.seed + 11 * i) for i in range(3)]
    H, W = k["H"], k["W"]
    out = np.zeros_like(lay[0])
    for i, (a, dx, sx, sy, w) in enumerate(zip(lay, (0, -.10, .11), (1.0, .82, .76), (1.0, .80, .88), (1.0, .85, .85))):
        M = np.array([[sx * (-1 if i == 1 else 1), 0, W / 2 * (1 - sx * (-1 if i == 1 else 1)) + dx * W], [0, sy, H * (1 - sy) - i * 3]], np.float32)
        for f in range(A.frames):
            b = cv2.warpAffine(a[(f + i * 21) % A.frames], M, (W, H)) * w
            out[f] = np.maximum(out[f], b) + .35 * np.minimum(out[f], b)
    X, Y = np.meshgrid(np.linspace(-1, 1, W), np.linspace(0, 1, H))
    edge = np.clip((1 - np.abs(X)) / .22, 0, 1) * np.clip(Y / .16, 0, 1) * np.clip((1.02 - np.abs(X) * (.55 + .9 * Y ** 3)) / .3, 0, 1)
    out = np.clip(out * (edge * edge * (3 - 2 * edge)), 0, 1.4)
    np.save(os.path.join(A.out, A.kind + ".npy"), out.astype(np.float16))
    print(A.kind, out.shape, "how high", float((out.max((0, 2)) > .2).mean().round(2)))


main()
