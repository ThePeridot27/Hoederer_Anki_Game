import cv2, numpy as np, sys, os, json
W, H = 1280, 680
def noise(f, sd, oct=5):
    r = np.random.default_rng(sd); out = np.zeros((H, W), np.float32); amp = 1
    for o in range(oct):
        g = r.standard_normal((int(H * f / 700 * 2 ** o) + 3, int(W * f / 700 * 2 ** o) + 3)).astype(np.float32); out += amp * cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC); amp *= .55
    return out / 2
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); t = (yy / 560).clip(0, 1)[..., None]
top, low = np.array((38, 17, 8), np.float32), np.array((92, 58, 34), np.float32)  # BGR
sky = top * (1 - t ** 1.5) + low * t ** 1.5
band = np.exp(-(((yy - 330) * .86 + (xx - 640) * .50 + 40 * noise(3, 5)) / 120) ** 2) * (.5 + .5 * noise(6, 6)).clip(0, 1.4); sky += band[..., None] * np.array((36, 28, 22), np.float32)
topics = [("01 Uvod in zgodovina", 150, 150, 9), ("02 Svetovalni odnos", 330, 330, 11), ("03 Teoretski pristopi", 1075, 170, 13), ("04 Proces svetovanja", 930, 380, 10), ("05 Otroci in mladostniki", 640, 88, 12), ("06 Krizne intervencije", 1180, 390, 8), ("07 Evalvacija", 112, 400, 7)]
def draw(late):
    r = np.random.default_rng(17); im = sky.copy(); add = np.zeros_like(im)
    for _ in range(900): x, y = r.uniform(0, W), r.uniform(0, 560); cv2.circle(add, (int(x * 8), int(y * 8)), int(r.uniform(2, 5)), tuple(float(v) for v in np.array((70, 58, 50)) * r.uniform(.3, 1.1)), -1, cv2.LINE_AA, 3)
    out = []
    for k, (name, cx, cy, n) in enumerate(topics):
        P = []
        while len(P) < n:
            p = np.array((cx + r.normal(0, 74), cy + r.normal(0, 42)))
            if 20 < p[0] < W - 20 and 24 < p[1] < 470 and all(np.linalg.norm(p - q) > 34 for q in P): P.append(p)
        lit = [1.0, .55, 0, 0, .12, 0, 0][k] if not late else [1.0, 1.0, .9, .35, 1.0, 0, .3][k]
        on = [r.random() < lit for _ in P]; st = [3 if i < max(2, n // 3) else 2 if r.random() < .6 else 1 for i in range(n)]
        E, inn = [], {0}
        while len(inn) < n:
            a, b = min(((i, j) for i in inn for j in range(n) if j not in inn), key=lambda e: np.linalg.norm(P[e[0]] - P[e[1]])); E.append((a, b)); inn.add(b)
        for a, b in E:
            both = on[a] and on[b]; d = (P[b] - P[a]) / np.linalg.norm(P[b] - P[a]); p, q = P[a] + d * 7, P[b] - d * 7
            cv2.line(add, tuple(int(v * 8) for v in p), tuple(int(v * 8) for v in q), (70, 96, 118) if both else (40, 31, 26), 1, cv2.LINE_AA, 3)
        for p, o, s in zip(P, on, st):
            col = np.array((150, 214, 255)) if o else np.array((112, 92, 80)); rad = {3: 3.0, 2: 2.0, 1: 1.3}[s]
            cv2.circle(add, tuple(int(v * 8) for v in p), int(rad * 8), tuple(float(v) for v in col), -1, cv2.LINE_AA, 3)
            if o:
                g = np.exp(-(((xx - p[0]) ** 2 + (yy - p[1]) ** 2) / (2 * (rad * 3.4) ** 2)))[..., None]; add += g * np.array((40, 88, 130)) * (.35 + .25 * s)
                if s == 3:
                    for dx, dy, L in ((1, 0, 15), (0, 1, 15)):
                        cr = np.exp(-(((xx - p[0]) * dy) ** 2 + ((yy - p[1]) * dx) ** 2) / .9) * np.exp(-np.abs((xx - p[0]) * dx + (yy - p[1]) * dy) / L * 2.6); add += cr[..., None] * np.array((80, 150, 200))
            elif s == 3: cv2.circle(add, tuple(int(v * 8) for v in p), int(6.5 * 8), (52, 42, 36), 1, cv2.LINE_AA, 3)
        out.append({"name": name, "x": float(np.mean([p[0] for p in P])), "y": float(max(p[1] for p in P) + 20), "lit": lit})
    im = (im + add)
    for d in (os.environ.get("OUT", "out"),):
        f = f"{d}/sky_ground{'_late' if late else ''}.png"
        if os.path.exists(f): break
    g = cv2.imread(f, -1).astype(np.float32); g = g / (257 if g.max() > 256 else 1); g = cv2.resize(g, (W, H), interpolation=cv2.INTER_AREA); a = g[..., 3:] / 255
    im = im * (1 - a) + g[..., :3] * a + np.random.default_rng(1).normal(0, 1.1, im.shape)
    cv2.imwrite(os.environ.get("OUT", "out") + f"/sky{'_late' if late else ''}.png", im.clip(0, 255).astype(np.uint8)); return out
L = {"": draw(False), "_late": draw(True)}; json.dump(L, open(os.environ.get("OUT", "out") + "/sky.json", "w"))
