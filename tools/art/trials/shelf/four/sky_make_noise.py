import numpy as np, cv2
def noise(f, sd, oct=6, gain=.55, w=1600, h=850):
    q = np.random.default_rng(sd); out = np.zeros((h, w), np.float32); amp, tot = 1, 0
    for o in range(oct):
        n = f * 2 ** o; g = q.random((int(n * h / w) + 4, int(n) + 4)).astype(np.float32); fx, fy = q.random(2)
        out += amp * cv2.warpAffine(g, np.float32([[w / n, 0, -w / n * (1 + fx)], [0, w / n, -w / n * (1 + fy)]]), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); tot += amp; amp *= gain
    return out / tot
