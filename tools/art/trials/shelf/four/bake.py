"""Layers -> what the page loads. Every light is a picture of its own; the page adds them up for the hour and the flicker."""
import sys, os, json, numpy as np, cv2
from PIL import Image
from mix import load, glare
import backs
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../camp"))
OUT = "page/art"; os.makedirs(OUT, exist_ok=True); INDEX = f"{OUT}/index.json"
ix = json.load(open(INDEX)) if os.path.exists(INDEX) else {}
W, H = 1600, 850
def save(key, im, q=86, k=.08, pc=99.97):
    im = glare(np.maximum(im.astype(np.float32), 0), k); im = im if im.shape[1] == W else cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC).clip(0)
    top = float(np.clip(np.percentile(im, pc), .05, 12)); v = np.clip(im / top, 0, 1) ** (1 / 3); v = v * 255 + np.random.default_rng(1).random(v.shape[:2])[..., None] - .5
    Image.fromarray(np.clip(v + .5, 0, 255).astype(np.uint8)).save(f"{OUT}/{key}.webp", quality=q, method=6); ix[key] = {"top": round(top, 4)}; print(key, round(top, 3), os.path.getsize(f"{OUT}/{key}.webp") // 1024, "KB", flush=True)
def aux(key, z, open_, out):
    d = np.clip(np.log2(np.clip(z, .5, 400) / .5) / np.log2(800), 0, 1); a = np.stack([d, open_, out], -1); a = cv2.resize(a.astype(np.float32), (W, H)); Image.fromarray((a * 255 + .5).astype(np.uint8)).save(f"{OUT}/{key}.webp", quality=92, method=6); print(key, os.path.getsize(f"{OUT}/{key}.webp") // 1024, "KB")
def rays(meta, h, w):
    e, l = np.array(meta["eye"]), np.array(meta["look"]); f = l - e; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f); k = np.tan(np.radians(meta["fov"]) / 2)
    X, Y = np.meshgrid((np.arange(w) + .5) / w * 2 - 1, 1 - (np.arange(h) + .5) / h * 2); D = f + r * (X * k)[..., None] + u * (Y * k * h / w)[..., None]; return e, D  # depth along the view = the factor on D
def sky():
    L, m = load("sky"); a = cv2.resize(L["a"], (W, H))[..., None]; save("sky_night", np.load("raw/night.npy").astype(np.float32) * (1 - a), 92, .08, 99.996); save("sky_cold", L["cold"]); save("sky_lantern", L["lantern"]); [save("sky_" + g, L[g]) for g in ("fire", "tent1", "tent2", "tent3", "post")]; aux("sky_aux", L["z"], 1 - L["a"], 1 - L["a"]); ix["sky"] = m["marks"]; import kit as K; lie = lambda x, y: float(.10 * K.fbm(np.array(x * .45), np.array(y * .45), 3, 61)); ix["sky"]["fireZ"], ix["sky"]["cupZ"] = round(lie(3.75, 7.6), 3), round(lie(-1.98, 2.9) + .755 + .09, 3)
    import sky_try as T
    C = np.zeros((H, W), np.float32)
    for i, (n, x, y, s, l) in enumerate(T.SPOTS): C = np.maximum(C, T.cloud(n, x, y, s, l, 30 + i))
    Image.fromarray((np.clip(cv2.resize(C, (W // 2, H // 2)) / 1.4, 0, 1) ** .5 * 255).astype(np.uint8)).save(f"{OUT}/sky_clouds.webp", quality=88)
def garden(s):
    L, m = load(f"garden{s}"); save(f"garden{s}_cold", L["cold"]); save(f"garden{s}_near", L["lamp1"]); save(f"garden{s}_deep", L["lamp2"] + L["lamp3"])
    if s == 3: save("garden3_dawn", L["dawn"])
    z = L["z"]; e, D = rays(m, *z.shape); XG, YE, XW, HW, HG = 2.015, 7.412, -1.85, 3.28, 2.15; k = (HG - HW) / (2.0 - XW); cand = []
    with np.errstate(divide="ignore", invalid="ignore"):
        for t in ((XG - e[0]) / D[..., 0], (YE - e[1]) / D[..., 1], (HW + k * (e[0] - XW) - e[2]) / (D[..., 2] - k * D[..., 0])): cand.append(np.where(t > 0, t, 1e9))
    g = np.min(cand, 0); out = (np.abs(z - g) < .012 + .004 * g).astype(np.float32); aux(f"garden{s}_aux", z, out * 0, cv2.GaussianBlur(out, (0, 0), .6)); ix["garden"] = m["marks"]
def wagon(s):
    L, m = load(f"wagon{s}"); a = L["a"][..., None]; h, w = L["a"].shape; b = {1: lambda: backs.night(w, h, .1, 0, .6, .5), 2: lambda: backs.night(w, h, .2, .02, .5, 1.1), 3: lambda: backs.dawn(w, h, .40)}[s]()
    save(f"wagon{s}_out", L["out"] * (1 if s != 2 else .75) + b * (1 - a) + L["town"]); save(f"wagon{s}_main", L["main"]); save(f"wagon{s}_candles", L["candles"]); e, D = rays(m, h, w); y = L["z"] * D[..., 1] + e[1]; aux(f"wagon{s}_aux", L["z"], 1 - L["a"], ((y > 3.62) | (L["a"] < .5)).astype(np.float32)); ix["wagon"] = m["marks"]
def records():
    L, m = load("records"); h, w = L["a"].shape; L["cold"] = L["cold"] + backs.night(w, h, .30, .0, .5, .55) * (1 - L["a"][..., None]); [save("records_" + g, L[g]) for g in ("cold", "l1", "l2", "l3", "l4", "door")]; aux("records_aux", L["z"], 1 - L["a"], 0 * L["a"]); ix["records"] = m["marks"]
if __name__ == "__main__":
    for q in sys.argv[1:]: n, s = (q[:-1], int(q[-1])) if q[-1].isdigit() else (q, None); globals()[n](s) if s else globals()[n]()
    json.dump(ix, open(INDEX, "w"), indent=0)
