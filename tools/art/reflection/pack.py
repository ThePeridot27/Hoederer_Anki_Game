"""Turns the bakes of places.py into what the page loads: python tools/art/reflection/pack.py OUT [OUT ...]

For each stretch: NAME_c.webp (colours), NAME_a.webp and NAME_b.webp (light, one lamp per channel, as square roots),
NAME.bin (geometry), all in addon/web/img/reflection, and js/reflection_art.js with the scales. The names already there stay. a = this bay's lamp, the next one's, the one before;
b = two bays on, two bays back, the soft light from everywhere.
"""
import glob, json, os, sys
import cv2
import numpy as np
import pyoidn

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
IMG, JS = os.path.join(ROOT, "addon", "web", "img", "reflection"), os.path.join(ROOT, "addon", "web", "js", "reflection_art.js")
os.makedirs(IMG, exist_ok=True)
meta = {}
if os.path.exists(JS):
    text = open(JS, encoding="utf-8").read(); meta = json.loads(text[text.index("{"):text.rindex(";")])


def lum(x): return (x.astype(np.float32) * (0.2126, 0.7152, 0.0722)).sum(-1)


def clean(x):
    """Fills the gaps between the pieces, then takes out the grain with the filter made for baked light."""
    x = x.astype(np.float32); w = (x.sum(-1, keepdims=True) > 0).astype(np.float32); y = x.copy(); full = w.copy()
    for s in (1.5, 4, 12, 40):
        a, b = cv2.GaussianBlur(x * w, (0, 0), s), cv2.GaussianBlur(w[..., 0], (0, 0), s)[..., None]
        ok = (full == 0) & (b > 1e-3); y = np.where(ok, a / np.maximum(b, 1e-6), y); full = np.where(ok, 1, full)
    return np.maximum(pyoidn.denoise(np.ascontiguousarray(y), filter_type="RTLightmap"), 0)


def save(path, rgb, q):
    ok, b = cv2.imencode(".webp", rgb[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, q]); assert ok
    open(path, "wb").write(b.tobytes()); return len(b)


total = 0
for f in sorted(f for out in sys.argv[1:] for f in glob.glob(f"{out}/*.npz")):
    name = os.path.basename(f)[:-4]; out = os.path.dirname(f); d = np.load(f); j = json.load(open(f"{out}/{name}.json"))
    col = np.clip(d["col"].astype(np.float32), 0, 1)[::-1]
    ao = cv2.resize(cv2.GaussianBlur(np.clip(d["ao"].astype(np.float32), 0, 1), (0, 0), .8), col.shape[1::-1], interpolation=cv2.INTER_LINEAR)[::-1]
    dirt = np.clip((1 - np.maximum(ao, 0) ** 1.4) * .62, 0, 1)[..., None]
    empty = (col.sum(-1, keepdims=True) == 0)
    col = np.where(empty, col, col * (1 - dirt) + np.array((.011, .009, .0065), np.float32) * dirt)
    s = np.where(col <= .0031308, col * 12.92, 1.055 * np.power(np.maximum(col, 1e-6), 1 / 2.4) - .055)
    if name.endswith('0'): s = cv2.resize(s, (1024, 1024), interpolation=cv2.INTER_AREA)  # bare plaster needs no more
    total += save(f"{IMG}/{name}_c.webp", (s * 255 + .5).astype(np.uint8), 82)
    scales = []; packs = []
    for keys in (("l0", "l1", "l-1"), ("l2", "l-2", "amb")):
        ch = []
        for k in keys:
            v = lum(clean(d[k]))[::-1]; hi = float(np.percentile(v[v > 0], 99.8)) if (v > 0).any() else 1.0
            v = np.sqrt(np.clip(v / hi, 0, 1)).astype(np.float32)
            if "l0" in keys and v.shape[0] < d["l0"].shape[0]: v = cv2.resize(v, d["l0"].shape[1::-1], interpolation=cv2.INTER_CUBIC).clip(0, 1)
            ch.append((v * 255 + .5).astype(np.uint8)); scales.append(round(hi, 5))
        packs.append(np.dstack(ch))
    total += save(f"{IMG}/{name}_a.webp", packs[0], 92) + save(f"{IMG}/{name}_b.webp", packs[1], 90)
    v = np.fromfile(f"{out}/{name}.vtx", np.float32).reshape(-1, 8); i = np.fromfile(f"{out}/{name}.idx", np.uint32)
    assert len(v) < 65536
    q = np.empty((len(v), 8), np.int16)
    q[:, :3] = np.round(v[:, :3] * 4000); q[:, 3:6] = np.round(v[:, 3:6] * 32767); q[:, 6:8] = np.round(v[:, 6:8] * 32767)
    b = q.tobytes() + i.astype(np.uint16).tobytes(); open(f"{IMG}/{name}.bin", "wb").write(b); total += len(b)
    meta[name] = {"dim": j["dim"], "lamp": j["lamp"], "glass": j["glass"], "verts": len(v), "idx": len(i), "scale": scales}
    print(name, col.shape, "tris", len(i) // 3, "scales", scales)
with open(JS, "w", encoding="utf-8") as fh:
    fh.write("/* Written by tools/art/reflection/pack.py: the size, lamp, glass and light of each stretch in img/reflection. */\nwindow.REFLECTION_ART = %s;\n" % json.dumps(meta, separators=(",", ":")))
print("together", round(total / 1e6, 2), "MB")
