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
def aux(key, z, open_, out, lossless=False):
    d = np.clip(np.log2(np.clip(z, .5, 400) / .5) / np.log2(800), 0, 1); a = np.stack([d, open_, out], -1); a = cv2.resize(a.astype(np.float32), (W, H)); Image.fromarray((a * 255 + .5).astype(np.uint8)).save(f"{OUT}/{key}.webp", **(dict(lossless=True, quality=100) if lossless else dict(quality=92)), method=6); print(key, os.path.getsize(f"{OUT}/{key}.webp") // 1024, "KB")
def part(key, im, q=82, k=.06, pc=99.9):
    """A piece of a picture, kept at the size it has."""
    im = glare(np.maximum(im.astype(np.float32), 0), k); top = float(np.clip(np.percentile(im, pc), .02, 14)); v = np.clip(im / top, 0, 1) ** (1 / 3) * 255 + np.random.default_rng(1).random(im.shape[:2])[..., None] - .5
    Image.fromarray(np.clip(v + .5, 0, 255).astype(np.uint8)).save(f"{OUT}/{key}.webp", quality=q, method=6); ix[key] = {"top": round(top, 4)}; return os.path.getsize(f"{OUT}/{key}.webp") // 1024
def road(name):
    import skies
    L, m = load(f"road_{name}_patch"); h, w = L["a"].shape; y0, y1, x0, x1 = round(skies.Y0 * h) + 1, round(skies.Y1 * h) - 1, round(skies.X0 * w) + 1, round(skies.X1 * w) - 1; C = lambda q: L[q][y0:y1, x0:x1].astype(np.float32)  # noqa: E731
    n = [part(f"road_{name}_{g}", C(g), 80) for g in ("amb", "sun")]; ix[f"road_{name}"] = {k: v for k, v in m["marks"].items()}
    if C("lamps").max() > .01: n.append(part(f"road_{name}_lamps", C("lamps"), 80))
    a = np.clip(C("a"), 0, 1); z = np.where(a > .5, C("z"), 400); d = np.clip(np.log2(np.clip(z, .5, 400) / .5) / np.log2(800), 0, 1); Image.fromarray((np.stack([d, 1 - a, 0 * a], -1) * 255 + .5).astype(np.uint8)).save(f"{OUT}/road_{name}_aux.webp", lossless=True, quality=100, method=6); print(name, n, "KB + depth", os.path.getsize(f"{OUT}/road_{name}_aux.webp") // 1024, a.shape, flush=True); ix["window"] = [round(v, 5) for v in (x0 / w, y0 / h, x1 / w, y1 / h)]
def roads():
    from hours import QUARTERS
    for q in QUARTERS:
        for n in q: road(n)
def skyset():
    import skies
    for k in skies.KINDS: print(k, part("air_" + k, skies.make(k, 672, 510), 86, 0, 99.98), "KB")
def inside():
    L, m = load("inside"); h, w = L["a"].shape; k = np.zeros((h, w), np.float32); cv2.fillPoly(k, [(np.array([(829, 80), (1066, 67), (1057, 194), (833, 195)]) * (w / 1280, h / 680)).astype(np.int32)], 1.0); k = 1 + 1.0 * cv2.GaussianBlur(k, (0, 0), 1.6)[..., None]  # the map has to be read: a little more light than it gets
    from scipy.ndimage import distance_transform_edt as edt
    a = np.clip(L["a"], 0, 1).astype(np.float32); f = np.clip((L["flap"][..., 0].astype(np.float32) / np.maximum(a, .2) - .05) / .55, 0, 1) * (a > .3); f = cv2.GaussianBlur(cv2.medianBlur(f, 5), (0, 0), 1.2 * w / 1600)
    solid = (a > .5) & (cv2.dilate((f > .06).astype(np.uint8), np.ones((5, 5))) == 0); d, at = edt(f < .06, return_indices=True); r = 44 * w / 1600; ext = f[at[0], at[1]] * np.clip(1 - d / r, 0, 1) ** 1.3 * (a < .5); f = cv2.GaussianBlur(np.maximum(f, ext), (0, 0), 2.6 * w / 1600) * (1 - cv2.GaussianBlur(solid.astype(np.float32), (0, 0), .8))  # the air beside a loose edge belongs to it: that is where it moves to
    op = 1 - a; halo = (cv2.GaussianBlur(op, (0, 0), 16 * w / 1600) * .6 + cv2.GaussianBlur(op, (0, 0), 52 * w / 1600) * .5) * a; L["day"] = L["day"] + halo[..., None] * .16  # what is bright outside runs a little over the edge of the canvas
    [save("inside_" + g, L[g] * k) for g in ("day", "main", "board", "shelf0", "shelf1", "chest")]; aux("inside_aux", L["z"], op, f, lossless=True); ix["inside"] = m["marks"]
def rec(v):
    L, m = load("records" + v); h, w = L["a"].shape; W3 = np.array((.2126, .7152, .0722), np.float32)
    if v == "E": # what stands at the edge of the left shelves gets the light of the door full in the face: hold it back there
        k = np.clip((.196 - np.arange(w) / w) / .006, 0, 1)[None, :, None].astype(np.float32)
        for g in ("door", "l4", "l3"): q = (L[g].astype(np.float32) @ W3)[..., None]; L[g] = L[g] * (1 - k) + k * L[g] / (1 + (q / .075) ** 1.5) ** .8
    L["cold"] = L["cold"] + backs.night(w, h, .30, .0, .5, .55) * (1 - L["a"][..., None]); [save(f"records{v}_{g}", L[g]) for g in m["groups"]]; aux(f"records{v}_aux", L["z"], 1 - L["a"], 0 * L["a"]); ix["records" + v] = m["marks"]
def rays(meta, h, w):
    e, l = np.array(meta["eye"]), np.array(meta["look"]); f = l - e; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f); k = np.tan(np.radians(meta["fov"]) / 2)
    X, Y = np.meshgrid((np.arange(w) + .5) / w * 2 - 1, 1 - (np.arange(h) + .5) / h * 2); D = f + r * (X * k)[..., None] + u * (Y * k * h / w)[..., None]; return e, D  # depth along the view = the factor on D
def sky():
    L, m = load("sky"); a = cv2.resize(L["a"], (W, H))[..., None]; save("sky_night", np.load("raw/night.npy").astype(np.float32) * (1 - a), 92, .08, 99.996); save("sky_cold", L["cold"]); save("sky_lantern", L["lantern"]); [save("sky_" + g, L[g]) for g in ("fire", "tent1", "tent2", "tent3", "post")]; aux("sky_aux", L["z"], 1 - L["a"], 1 - L["a"]); ix["sky"] = m["marks"]; ix["sky"]["line"] = [int(np.argmax(np.append((cv2.resize(L["a"], (1280, 680), interpolation=cv2.INTER_AREA)[:, i * 20:i * 20 + 20].max(1) > .30), True))) for i in range(64)]; import kit as K; lie = lambda x, y: float(.10 * K.fbm(np.array(x * .45), np.array(y * .45), 3, 61)); ix["sky"]["fireZ"], ix["sky"]["cupZ"] = round(lie(3.75, 7.6), 3), round(lie(-1.98, 2.9) + .755 + .09, 3)
    import sky_try as T
    C = np.zeros((H, W), np.float32)
    for i, (n, x, y, s, l) in enumerate(T.SPOTS): C = np.maximum(C, T.cloud(n, x, y, s, l, 30 + i))
    Image.fromarray((np.clip(cv2.resize(C, (W // 2, H // 2)) / 1.4, 0, 1) ** .5 * 255).astype(np.uint8)).save(f"{OUT}/sky_clouds.webp", quality=88)
def garden(s):
    L, m = load(f"garden{s}"); save(f"garden{s}_cold", L["cold"]); save(f"garden{s}_near", L["lamp1"]); save(f"garden{s}_deep", L["lamp2"] + L["lamp3"])
    z = L["z"]; e, D = rays(m, *z.shape); XG, YE, XW, HW, HG = 2.015, 7.412, -1.85, 3.28, 2.15; k = (HG - HW) / (2.0 - XW); cand = []
    with np.errstate(divide="ignore", invalid="ignore"):
        for t in ((XG - e[0]) / D[..., 0], (YE - e[1]) / D[..., 1], (HW + k * (e[0] - XW) - e[2]) / (D[..., 2] - k * D[..., 0])): cand.append(np.where(t > 0, t, 1e9))
    g = np.min(cand, 0); out = (np.abs(z - g) < .012 + .004 * g).astype(np.float32); aux(f"garden{s}_aux", z, out * 0, cv2.GaussianBlur(out, (0, 0), .6)); ix["garden"] = m["marks"]
    if s >= 4: # the morning behind the panes: first a pale light between the trees, then snow in the sun and a clear sky
        at = e + D * z[..., None]; back = np.abs(at[..., 1] - YE) < .05; out = ((np.abs(z - g) < .010) & (~back | (at[..., 2] > .81) | (np.abs(at[..., 0]) < .70) & (at[..., 2] > .12))).astype(np.float32)
        w = np.array((.2126, .7152, .0722), np.float32); lum = L["cold"] @ w; q = np.clip(lum / np.percentile(lum[out > .5], 97), 0, 1.1)[..., None]; el = D[..., 2] / np.hypot(D[..., 0], D[..., 1])
        st = ((-.2, 1.30, .86, .50), (.02, 1.25, .88, .56), (.09, 1.10, .95, .84), (.20, .62, .82, 1.06), (.40, .34, .58, 1.02)); sky = np.stack([np.interp(el, [q_[0] for q_ in st], [q_[c] for q_ in st]) for c in (1, 2, 3)], -1).astype(np.float32); g = np.clip((el + .02) / .06, 0, 1)[..., None]; wood_ = np.clip(1 - q * 1.5, 0, 1) * np.clip(1 - el * 2.6, 0, 1)[..., None]
        snow = np.array((1.25, .96, .70), np.float32) * (.18 + .95 * q ** 1.25); air = sky * (1 - .55 * wood_) * (.82 + .25 * q); M = np.maximum((snow * (1 - g) + air * g) * (.62 if s == 5 else .50) - L["cold"] * (.20 if s == 5 else .55), 0); f = cv2.GaussianBlur(out, (0, 0), .7)[..., None]
        save(f"garden{s}_dawn", L["dawn"] * np.array((1.75, 1.22, .82), np.float32) * (1 - f) + M * f)
def wagon(s):
    L, m = load(f"wagon{s}"); a = L["a"][..., None]; h, w = L["a"].shape; b = {1: lambda: backs.night(w, h, .1, 0, .6, .5), 2: lambda: backs.night(w, h, .2, .02, .5, 1.1), 3: lambda: backs.dawn(w, h, .40)}[s]()
    save(f"wagon{s}_out", L["out"] * (1 if s != 2 else .75) + b * (1 - a) + L["town"]); save(f"wagon{s}_main", L["main"]); save(f"wagon{s}_candles", L["candles"]); e, D = rays(m, h, w); y = L["z"] * D[..., 1] + e[1]; aux(f"wagon{s}_aux", L["z"], 1 - L["a"], ((y > 3.62) | (L["a"] < .5)).astype(np.float32)); ix["wagon"] = m["marks"]
def records():
    L, m = load("records"); h, w = L["a"].shape; L["cold"] = L["cold"] + backs.night(w, h, .30, .0, .5, .55) * (1 - L["a"][..., None]); [save("records_" + g, L[g]) for g in ("cold", "l1", "l2", "l3", "l4", "door")]; aux("records_aux", L["z"], 1 - L["a"], 0 * L["a"]); ix["records"] = m["marks"]
if __name__ == "__main__":
    for q in sys.argv[1:]:
        if ":" in q: n, s = q.split(":"); globals()[n](s); continue
        n, s = (q[:-1], int(q[-1])) if q[-1].isdigit() else (q, None); globals()[n](s) if s else globals()[n]()
    json.dump(ix, open(INDEX, "w"), indent=0)
