"""The skies over the road, painted by numbers. Each is for the part of the picture that is seen through the wagon's back; the horizon lies at 'at'."""
import numpy as np, cv2, sys
from sky_make_noise import noise
hx = lambda s: np.array([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32) ** 2.2  # noqa: E731
X0, Y0, X1, Y1 = .29, .06, .71, .66; HOR = (.348 - Y0) / (Y1 - Y0)
def make(kind, w=840, h=637):
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None].repeat(w, 1) / HOR; u = np.linspace(0, 1, w, dtype=np.float32)[None].repeat(h, 0)
    st = {"night": [(0, "0c1220"), (.6, "141d30"), (1, "232f42")], "ash": [(0, "0c0b0f"), (.55, "1a1518"), (1, "3a221b")], "red": [(0, "191318"), (.5, "3c201e"), (.85, "8a3a22"), (1, "b85a2c")], "grey": [(0, "6d747d"), (.6, "848b93"), (1, "9aa0a6")], "storm": [(0, "23272f"), (.5, "3a4049"), (.9, "6a6f75"), (1, "7d8084")],
          "gloam": [(0, "14161f"), (.45, "24262f"), (.80, "4a453c"), (1, "7a6a48")], "dusk": [(0, "1f2846"), (.45, "4a4668"), (.8, "a0677a"), (1, "e29a78")], "dawn": [(0, "4f6596"), (.4, "9a8bb0"), (.75, "eba996"), (1, "ffd7a0")], "clear": [(0, "4b82bd"), (.5, "7fabd4"), (1, "c5dbe8")], "gold": [(0, "7189ac"), (.4, "bba99c"), (.75, "f3c07c"), (1, "ffdf9e")]}[kind]
    c = np.stack([np.interp(v, [s[0] for s in st], [hx(s[1])[k] for s in st]) for k in range(3)], -1).astype(np.float32); sd = sum(map(ord, kind))
    n = noise(2.2, sd, 7, .56, w, h * 4)[::4][:h]; m = noise(4.5, sd + 3, 6, .55, w, h * 5)[::5][:h]; soft = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))  # noqa: E731
    if kind == "night":
        c *= .45; q = np.random.default_rng(5); N = 900; ys, xs, b = q.random(N) * h * HOR, q.random(N) * w, .05 * (q.random(N) + 1e-3) ** (-1 / 1.6); im = np.zeros((h * 2, w * 2), np.float32)
        for y, x, a in zip(ys, xs, np.minimum(b, 1.4)): cv2.circle(im, (int(x * 2), int(y * 2)), 1, float(a), -1, cv2.LINE_AA)
        im = cv2.resize(cv2.GaussianBlur(im, (0, 0), .8), (w, h), interpolation=cv2.INTER_AREA); k = soft(.50, .62, n)[..., None] * .7; c = (c + im[..., None] * np.array((.9, .95, 1.0), np.float32) * np.clip(1.4 - v, 0, 1)[..., None]) * (1 - k) + c * .55 * k
    elif kind in ("grey", "storm", "ash"): k = {"grey": .20, "storm": .60, "ash": .7}[kind]; c = c * (1 + k * ((n - .5) * 3.4 + (m - .5) * 1.6))[..., None]; c *= {"grey": .62, "storm": .55, "ash": .8}[kind]
    else:
        hi = {"gloam": hx("6d6148"), "red": hx("d8622c"), "dusk": hx("e8938a"), "dawn": hx("ffcfa4"), "clear": hx("f4f6f8"), "gold": hx("fff0c4")}[kind]; dk = {"gloam": hx("0f1015"), "red": hx("120d10"), "dusk": hx("2c2c4c"), "dawn": hx("7c80a8"), "clear": hx("a8bfd2"), "gold": hx("8a90a4")}[kind]; k = soft(.50, .60, .65 * n + .35 * m)[..., None] * {"clear": .75, "red": .9, "gloam": .9}.get(kind, .75); up = soft(.0, .16, np.roll(n, -9, 0) - n + .05)[..., None]
        c = c * (1 - k) + k * (dk * (1 - up) + hi * up * np.clip(.35 + .8 * v, 0, 1.2)[..., None]); 
        if kind in ("gold", "dawn"): g = np.exp(-(((u - .60) / .30) ** 2 + ((v - 1.0) / .40) ** 2))[..., None]; c = c * (1 + .7 * g) + hi * g * .30
    return np.maximum(c, 0).astype(np.float32)
KINDS = ("night", "ash", "red", "grey", "storm", "gloam", "dusk", "dawn", "clear", "gold")
if __name__ == "__main__":
    from mix import agx
    rows = [np.hstack([cv2.resize(agx(make(k), 1.5), (360, 273)) for k in KINDS[i:i + 5]]) for i in (0, 5)]; cv2.imwrite("out/skies.jpg", (np.vstack(rows)[..., ::-1] * 255).astype(np.uint8))
