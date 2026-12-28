"""Raw layers -> clean layers -> one picture for a set of lights. The same sum the page makes."""
import sys, os, json, numpy as np, cv2, OpenEXR
RAW = "raw"
IN = np.array([[0.842479062253094, 0.0784335999999992, 0.0792237451477643], [0.0423282422610123, 0.878468636469772, 0.0791661274605434], [0.0423756549057051, 0.0784336, 0.879142973793104]], np.float32)
OUT = np.linalg.inv(IN).astype(np.float32)
def agx(c, ex=1.0, sat=1.12, power=1.12):
    """The film curve, short form (same numbers as in the page)."""
    c = np.maximum(c * ex, 0) @ IN.T
    x = np.clip((np.log2(np.maximum(c, 1e-10)) + 12.47393) / (4.026069 + 12.47393), 0, 1)
    x2 = x * x; x4 = x2 * x2
    c = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + .4298 * x2 + .1191 * x - .00232
    c = np.maximum(c, 0); l = (c @ np.array((.2126, .7152, .0722), np.float32))[..., None]
    c = c ** power; c = l ** power + sat * (c - l ** power)
    return np.clip(c @ OUT.T, 0, 1)
def load(name, clean=True):
    p = f"{RAW}/{name}.npz"; e = f"{RAW}/{name}.exr"
    meta = json.load(open(f"{RAW}/{name}.json"))
    if os.path.exists(p) and os.path.getmtime(p) > os.path.getmtime(e):
        z = np.load(p); return {k: z[k].astype(np.float32) for k in z.files}, meta
    ch = {}
    with OpenEXR.File(e, separate_channels=True) as f:
        for part in f.parts:
            for k, v in part.channels.items(): ch[k] = v.pixels.astype(np.float32)
    def get(suffix, parts):
        out = []
        for q in parts:
            k = [n for n in ch if n.endswith(suffix + "." + q)]
            if not k: raise KeyError((suffix, q, list(ch)[:60]))
            out.append(ch[k[0]])
        return np.stack(out, -1)
    import pyoidn
    alb, nrm = get("Denoising Albedo", "RGB"), get("Denoising Normal", "XYZ")
    res = {}
    for g in meta["groups"]:
        c = get("Combined_" + g, "RGB")
        res[g] = denoise(c, alb, nrm)
    zk = [n for n in ch if n.endswith("Depth.V") or n.endswith("Depth.Z") or n.endswith(".Depth.V")]
    res["z"] = ch[zk[0]] if zk else np.zeros(alb.shape[:2], np.float32)
    ak = [n for n in ch if n.endswith("Combined.A")]
    res["a"] = np.clip(ch[ak[0]], 0, 1) if ak else np.ones(alb.shape[:2], np.float32)
    np.savez(p, **{k: v.astype(np.float16 if k != "z" else np.float32) for k, v in res.items()})
    return res, meta
def denoise(c, alb, nrm):
    import pyoidn
    q = np.ascontiguousarray
    return np.maximum(pyoidn.denoise(q(c), q(np.clip(alb, 0, 1)), q(nrm), hdr=True), 0)
def glare(c, k=.07):
    """Light spills a little round what is bright."""
    h, w = c.shape[:2]; s = cv2.resize(np.clip(c, 0, 30), (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    g = .55 * cv2.GaussianBlur(s, (0, 0), w / 4 * .008) + .30 * cv2.GaussianBlur(s, (0, 0), w / 4 * .03) + .15 * cv2.GaussianBlur(s, (0, 0), w / 4 * .09)
    return c * (1 - k) + cv2.resize(g, (w, h)) * k
def picture(name, gains, ex=1.0, k=.07, back=None, **kw):
    L, meta = load(name); c = sum(L[g] * np.array(v, np.float32) for g, v in gains.items())
    if back is not None: a = L["a"][..., None]; c = c + back(c.shape[1], c.shape[0]) * (1 - a)
    return agx(glare(c, k), ex, **kw), L, meta
if __name__ == "__main__":
    name, ex, *gs = sys.argv[1:]; g = {q.split("=")[0]: float(q.split("=")[1]) for q in gs}
    if not g: g = {k: 1.0 for k in json.load(open(f"{RAW}/{name}.json"))["groups"]}
    import backs; bk = {'wt2': lambda w, h: backs.night(w, h, .2, .02, .5, .8), 'wt3': lambda w, h: backs.dawn(w, h, .40), 'recordsA': lambda w, h: backs.night(w, h, .3, 0, .5, .55), 'recordsB': lambda w, h: backs.night(w, h, .3, 0, .5, .55), 'recordsC': lambda w, h: backs.night(w, h, .3, 0, .5, .55), 'rtest': lambda w, h: backs.night(w, h, .3, 0, .5, .55), 'wagon1': lambda w, h: backs.night(w, h, .1, 0, .6, .5), 'wagon2': lambda w, h: backs.night(w, h, .2, .02, .5, .8), 'wagon3': lambda w, h: backs.dawn(w, h, .47)}.get(name)
    im, L, m = picture(name, g, float(ex), back=bk); cv2.imwrite(f"out/{name}.jpg", (im[..., ::-1] * 255 + .5).astype(np.uint8), [1, 92])
    print(name, im.shape, {k: round(float(np.percentile(v, 99.5)), 3) for k, v in L.items()}, m["marks"])
