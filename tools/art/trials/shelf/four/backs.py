"""What stands behind the open parts of a picture: the night, or a first light."""
import numpy as np, cv2
def night(w, h, x0=.10, y0=.0, sc=.62, dim=.62):
    n = np.load("raw/night.npy").astype(np.float32); H, W = n.shape[:2]; x, y = int(x0 * W), int(y0 * H); return cv2.resize(n[y:y + int(H * sc), x:x + int(W * sc)], (w, h), interpolation=cv2.INTER_CUBIC).clip(0) * dim
def dawn(w, h, y_h=.40):
    """y_h: where the horizon lies."""
    from sky_make_noise import noise
    hexc = lambda s: np.array([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32) ** 2.2  # noqa: E731
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None].repeat(w, 1) / y_h; st = [(0.0, "24375e"), (.35, "50587f"), (.62, "9a7488"), (.82, "dc9a7c"), (.97, "ffc98a"), (3, "ffd9a0")]
    c = np.stack([np.interp(v, [s[0] for s in st], [hexc(s[1])[k] for s in st]) for k in range(3)], -1).astype(np.float32); n = noise(3, 8, 6, .55, w, h * 5)[::5][:h]; k = np.clip((n - .50) * 5, 0, 1)[..., None] * np.clip(v * 1.6 - .2, 0, 1)[..., None] * .7
    return (c * (1 - k) + k * (hexc("e9967a") * .8 + .2 * c)) * .55
