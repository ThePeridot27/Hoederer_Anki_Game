"""Turns what shoot.py, figure.py and flame.py made into what the page loads.

    python pack.py place DIR GROUND.PLACE NAME [NAME_deep] [--patch NAME_x ...] [--over PIECE.exr ...]
    python pack.py pieces DIR GROUND.PLACE NAME_x ...      only these pieces, into a place that is there
    python pack.py shadow DIR GROUND.PLACE CLIP
    python pack.py flame DIR
    python pack.py turns DIR GROUND.PLACE NAME NAME_deep   only the order in which things go under the snow
    python pack.py data            only what places.py says: names, spots, sounds, stages

A place is a folder of small grey pictures, one for each light (cube roots, so that the dark has steps enough), its colours,
and a few masks. The page multiplies and adds them up for the hour, the weather and what burns (js/place.js). Everything is
listed in js/camp_art.js.
"""
import argparse
import glob
import json
import math
import os
import sys

import cv2
import numpy as np

import places as DATA

PLACES = DATA.PLACES

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
IMG, JS = os.path.join(ROOT, "addon", "web", "img", "camp"), os.path.join(ROOT, "addon", "web", "js", "camp_art.js")
NEAR, OCTAVES = 1.5, 11.0  # distance is kept as log2(d / NEAR) / OCTAVES


def catalogue():
    if not os.path.exists(JS):
        return {}
    t = open(JS, encoding="utf-8").read()
    return json.loads(t[t.index("{"):t.rindex(";")])


def steer(cat):
    """What the page has to know that isn't in a picture: names, spots, sounds, which place is next to which, which backdrop is where."""
    for key, e in cat.get("places", {}).items():
        p = PLACES.get(key, {})
        for k in ("name", "chimneys", "pot", "spots", "sounds", "lamps", "daylight", "day", "wall", "vigil", "stove", "out", "lit", "brim"):
            e.pop(k, None)
            if p.get(k):
                e[k] = p[k]
        if e.get("ends") and e.get("wall"):  # measured when it was packed
            e["wall"] = max(e["wall"], e["ends"])
    cat.update(grounds=DATA.GROUNDS, stages=DATA.STAGES, fallback=DATA.FALLBACK)


def write(cat):
    steer(cat)
    with open(JS, "w", encoding="utf-8") as f:
        f.write("/* Written by tools/art/camp/pack.py: the places of the camp, their lights and what can stand in them. */\nwindow.CAMP_ART = %s;\n" % json.dumps(cat, separators=(",", ":"), sort_keys=True))


class Layers(dict):
    """The layers of a picture, small in memory: each is made bigger only while it is used."""
    def __getitem__(self, k):
        return super().__getitem__(k).astype(np.float32)

    def get(self, k, d=None):
        return self[k] if k in self else d


def load(path, over=()):
    """over: pieces of it that were taken again (shoot.py --crop), laid in with a soft edge."""
    import OpenEXR
    P = Layers()
    for p in OpenEXR.File(path).parts:
        for k, c in p.channels.items():
            P[k.replace("ViewLayer.", "")] = c.pixels
    for o in over:
        Q, box = load(o), json.load(open(o[:-4] + ".json"))["crop"]
        for k in Q:
            a = P[k]
            b, (H, W) = Q[k], a.shape[:2]
            x, y = round(box[0] * W), round(box[1] * H)
            h, w = b.shape[:2]
            if "Index" in k or "Depth" in k:
                a[y:y + h, x:x + w] = b
            else:
                m = np.minimum(np.minimum(np.arange(w) + 1, w - np.arange(w))[None], np.minimum(np.arange(h) + 1, h - np.arange(h))[:, None])
                m = np.clip(m / 14, 0, 1).astype(np.float32)
                m = m[..., None] if b.ndim == 3 else m
                a[y:y + h, x:x + w] = a[y:y + h, x:x + w] * (1 - m) + b * m
            P[k] = a
    return P


def lum(x):
    return (x[..., :3] * np.array((.2126, .7152, .0722), np.float32)).sum(-1)


def webp(path, img, q):
    """q over 100: nothing lost."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    a = (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)
    ok, b = cv2.imencode(".webp", a[..., ::-1] if a.ndim == 3 else a, [cv2.IMWRITE_WEBP_QUALITY, q])
    assert ok
    open(path, "wb").write(b.tobytes())
    return len(b)


def srgb(x):
    return np.where(x <= .0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-7), 1 / 2.4) - .055)


def layers(P, order):
    """Colours, and for each light how much of it arrives."""
    import pyoidn
    alb = np.clip(P["Denoising Albedo"][..., :3], 0, 1)
    nor = np.dstack([P["Denoising Normal." + c] for c in "XYZ"])
    c = lambda x: np.ascontiguousarray(x)  # noqa: E731
    alb = np.clip(pyoidn.denoise(c(alb)), 0, 1)
    nor = pyoidn.denoise(c(nor))
    la = np.maximum(lum(alb), .018)
    out = {}
    for g in order:
        d = np.maximum(pyoidn.denoise(c(P["Combined_" + g][..., :3]), c(alb), c(nor), hdr=True, clean_aux=True), 0)
        a = np.maximum(P["Combined"][..., 3], 1e-3)
        out[g] = lum(d) / a / la
    return alb, out


def small(mask, most, grow=2):
    """Only the specks of a mask: few points, and not a long crack either."""
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    keep = np.array([False] + [w * h <= most * 2.5 and s_ <= most and max(w, h) <= 5 * min(w, h) for _, _, w, h, s_ in st[1:]])
    return cv2.dilate(keep[lab].astype(np.uint8), np.ones((2 * grow + 1,) * 2, np.uint8)) > 0


def mend(P, L, seams=(), wall=None):
    """A room is never quite tight: here and there a point of daylight gets in between two boards. Outside nobody would see it, on a dark beam it is a white dot."""
    W = P["Combined"].shape[1]
    most = 70 * (W / 2240) ** 2
    c = P["Combined"].copy()
    hole = small(c[..., 3] < .5, most)
    if wall:  # and where the hills outside can be seen through a crack
        there = np.zeros(hole.shape, bool)
        for x0, y0, x1, y1 in seams: there[int(y0 * c.shape[0]):int(y1 * c.shape[0]), int(x0 * W):int(x1 * W)] = True
        hole |= small(there & (P["Depth.Z"] > wall + .15), most * 4)
    c[..., 3][hole] = 1.0
    P["Combined"] = c
    P["Depth.Z"] = np.where(hole, cv2.erode(np.minimum(P["Depth.Z"], 4000).astype(np.float32), np.ones((15, 15), np.uint8)), P["Depth.Z"])
    count = 0
    for g in L:
        if g.startswith(("sky", "glow", "sun", "moon")):
            v = L[g].astype(np.float32)
            calm = cv2.morphologyEx(v, cv2.MORPH_OPEN, np.ones((13, 13), np.uint8))
            dots = small(v > 4 * calm + .02 * np.percentile(v, 99.5), most * 3) | hole
            L[g] = np.where(dots, calm, v)
            H, W_ = v.shape
            for x0, y0, x1, y1 in ((0, .88, 1, 1), *seams):  # and along the foot of the walls: a crack is thin, a patch of daylight on the floor isn't
                foot = L[g][int(y0 * H):int(y1 * H), int(x0 * W_):int(x1 * W_)]
                wide = cv2.morphologyEx(foot, cv2.MORPH_OPEN, np.ones((int(23 * W / 2240),) * 2, np.uint8))
                crack = cv2.dilate((foot > 2 * wide + .012 * np.percentile(v, 99.5)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
                foot[crack] = wide[crack]
            count += int(dots.sum())
    print("mended", int(hole.sum()), "points of sky,", count, "of daylight")


def cracks(P, alb, L, boxes):
    """Outdoors: a hairline between two boards through which the far side shows. boxes: where on the page, and beyond how many metres it is the far side."""
    H, W = alb.shape[:2]
    m = np.zeros((H, W), bool)
    for x0, y0, x1, y1, far in boxes:
        c = (slice(int(y0 * H), int(y1 * H)), slice(int(x0 * W), int(x1 * W)))
        d = np.where(P["Combined"][c][..., 3] < .5, 1e6, P["Depth.Z"][c])
        near = cv2.morphologyEx(np.minimum(d, 4000).astype(np.float32), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))  # a crack is thin: closed from above and below
        m[c] = (d > far) & (near < far)
    k = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
    P["Depth.Z"] = np.where(k > 0, cv2.erode(np.minimum(P["Depth.Z"], 4000).astype(np.float32), np.ones((9, 9), np.uint8)), P["Depth.Z"])
    c = P["Combined"].copy(); c[..., 3][k > 0] = 1.0; P["Combined"] = c
    w = np.maximum(cv2.GaussianBlur(1 - k, (0, 0), 4), 1e-3)
    for v in [L[g] for g in L] + [alb]:
        q = k if v.ndim == 2 else k[..., None]
        v[:] = v * (1 - q) + q * cv2.GaussianBlur((v * (1 - q)).astype(np.float32), (0, 0), 4) / (w if v.ndim == 2 else w[..., None])
    print("closed cracks:", int(m.sum()), "points")


def close(P, alb, L):
    """Where the made ground ends before the painted mountains begin, a flat strip of sky shines through: the mountain goes down to the ground."""
    c = P["Combined"].copy()
    n, lab, st, _ = cv2.connectedComponentsWithStats((c[..., 3] < .5).astype(np.uint8))
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if y < 40 or w < 8 * h or area < 30:
            continue
        x0, x1, y0, y1 = max(0, x - 3), x + w + 3, y - 4, y + h + 2
        for g in L:
            L[g][y0:y1, x0:x1] = L[g][y0 - 1, x0:x1]
        alb[y0:y1, x0:x1] = alb[y0 - 1, x0:x1]
        z = P["Depth.Z"]
        z[y0:y1, x0:x1] = z[y0 - 1, x0:x1]
        P["Depth.Z"] = z
        c[y0:y1, x0:x1, 3] = 1.0
        print("closed a strip of sky", w, "x", h)
    P["Combined"] = c


def distance(P):
    a = P["Combined"][..., 3]
    z = P["Depth.Z"]
    z = np.where(a < .5, 4000, np.minimum(z, 4000))
    return np.clip(np.log2(np.maximum(z, NEAR) / NEAR) / OCTAVES, 0, 1).astype(np.float32)


def covering(a, b, pieces=()):
    """In which order snow covers the place (0 first, 1 last): tracks fill here and there, but a thing goes under as a whole.
    pieces: what can stand there besides, as (its box on the page, how light it is)."""
    H, W = a.shape
    rng = np.random.default_rng(9)
    n = sum(g * cv2.resize(rng.random((max(2, int(k * .47)), k), np.float32), (W, H), interpolation=cv2.INTER_CUBIC) for k, g in ((6, .5), (13, .3), (31, .2)))
    n = (n - n.min()) / (n.max() - n.min()) * .62 + .14
    thing = (np.abs(a - b) > .10).astype(np.uint8)
    for (x0, y0, x1, y1), p in pieces:
        c = (slice(round(y0 * H), round(y1 * H)), slice(round(x0 * W), round(x1 * W)))
        h, w = thing[c].shape
        thing[c] |= (np.abs(cv2.resize(p, (w, h), interpolation=cv2.INTER_AREA) - a[c]) > .10).astype(np.uint8)
    k = max(3, W // 200)
    thing = cv2.dilate(cv2.morphologyEx(thing, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)), np.ones((k, k), np.uint8)).astype(np.float32)
    # not all at once: each thing has its own turn, the small ones sooner
    m, lab, st, _ = cv2.connectedComponentsWithStats((thing > .5).astype(np.uint8))
    size = np.clip(np.log10(np.maximum(st[:, 4], 1) / (W * H)) / 3 + 1, 0, 1)
    turn = np.array([.28, .44, .62])[np.clip((rng.random(m) * 1.9 + size * 1.5).astype(int), 0, 2)]  # between the steps the page takes (depth_ in place.js), so that nothing is ever half there
    when = cv2.dilate(turn[lab].astype(np.float32) * (lab > 0), np.ones((2 * k + 1,) * 2, np.uint8))
    thing = np.clip(cv2.GaussianBlur(thing, (0, 0), W / 700) * 1.6, 0, 1)
    return cv2.resize(n * (1 - thing) + when * thing, (W // 2, H // 2), interpolation=cv2.INTER_AREA)


def turns(A):
    """order.webp again, by itself: which thing goes under the snow when."""
    ground, pl = A.key.split(".")
    import pyoidn
    alb = [np.clip(pyoidn.denoise(np.ascontiguousarray(np.clip(load(f"{A.dir}/{n}.exr")["Denoising Albedo"][..., :3], 0, 1))), 0, 1) for n in A.names]
    more = []
    for f in sorted(glob.glob(f"{A.dir}/{A.names[0]}_*.json")):
        jj = json.load(open(f))
        if jj.get("patch") and jj.get("crop"):
            more.append((jj["crop"], lum(np.clip(pyoidn.denoise(np.ascontiguousarray(np.clip(load(f[:-5] + ".exr")["Denoising Albedo"][..., :3], 0, 1))), 0, 1))))
    webp(f"{IMG}/{ground}/{pl}/order.webp", covering(lum(alb[0]), lum(alb[1]), more), 90)


def holes(alb, L, boxes):
    """Black gaps where snow didn't quite close: filled from what lies round them. boxes: where to look, on the page."""
    H, W = alb.shape[:2]
    for x0, y0, x1, y1 in boxes:
        c = (slice(int(y0 * H), int(y1 * H)), slice(int(x0 * W), int(x1 * W)))
        a = lum(alb[c])
        n, lab, st, _ = cv2.connectedComponentsWithStats((a < .45 * np.percentile(a, 75)).astype(np.uint8))
        h, w = a.shape
        inside = [i for i in range(1, n) if st[i, 0] > 0 and st[i, 1] > 0 and st[i, 0] + st[i, 2] < w and st[i, 1] + st[i, 3] < h and st[i, 4] < .06 * w * h]  # what reaches the edge of the box is something else
        m = cv2.dilate(np.isin(lab, inside).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32)
        s = 14 * W / 2592
        w = np.maximum(cv2.GaussianBlur(1 - m, (0, 0), s), 1e-3)
        for v in [L[g] for g in L] + [alb]:
            p = v[c]
            k = m if p.ndim == 2 else m[..., None]
            v[c] = p * (1 - k) + k * cv2.GaussianBlur((p * (1 - k)).astype(np.float32), (0, 0), s) / (w if p.ndim == 2 else w[..., None])
        print("closed gaps in the snow:", int(m.sum()), "points")


def ridge(P, j, base, high, sd):
    """The mountain behind was modelled so high that it was the sky. Here it ends: base and high on the page, from above."""
    c = P["Combined"].copy()
    H, W = c.shape[:2]
    rng = np.random.default_rng(sd)
    x = np.linspace(0, 1, W)
    line = sum(a * np.interp(x, np.linspace(0, 1, n), rng.uniform(-1, 1, n)) for n, a in ((5, .55), (11, .28), (29, .13), (83, .055), (240, .022), (700, .010)))
    y = (base + high * line) * H
    above = np.clip(y[None] - np.arange(H)[:, None] + .5, 0, 1).astype(np.float32) * (index(P, j, ["far"]) > .5)
    c[..., 3] *= 1 - above
    P["Combined"] = c
    P["Depth.Z"] = np.where(above > .5, 1e6, P["Depth.Z"]).astype(np.float32)


def index(P, j, names):
    """How much of each point belongs to these groups."""
    ids = [j["groups"][n] for n in names if n in j["groups"]]
    x = P.get("Object Index.X", P.get("IndexOB.X"))
    if x is None:
        x = next(v for k, v in P.items() if "Index" in k)
    x = np.rint(x)
    return np.isin(x, ids).astype(np.float32)


def masks(P, j, H, W):
    s = W / 2592
    b = lambda m, r: cv2.GaussianBlur(m, (0, 0), r * s)  # noqa: E731
    canvas = index(P, j, ["canvas", "canvasend", "canvasback"])
    soft = cv2.erode(canvas, np.ones((max(1, int(9 * s)),) * 2, np.uint8))
    cloth = np.clip(b(soft, 16), 0, 1) ** 1.5  # canvas gives in the middle and is held at its edges
    fly = np.zeros((H, W), np.float32)
    flag = index(P, j, ["flag"])
    if flag.any():
        ys, xs = np.nonzero(flag)
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        X, Y = np.meshgrid(np.arange(W), np.arange(H))
        m = np.clip((X - x0) / (x1 - x0), 0, 1.15) * np.clip(1 - np.maximum(np.maximum(y0 - Y, Y - y1), np.maximum(x0 - X, X - x1 * 1.0)) / (26 * s), 0, 1)
        fly = np.maximum(fly, np.clip(m, 0, 1).astype(np.float32))
    wash = index(P, j, ["washing"])
    n, lab, st, _ = cv2.connectedComponentsWithStats((wash > 0).astype(np.uint8))
    Y = np.arange(H)[:, None]
    X = np.arange(W)[None]
    for x, y, w, h, area in st[1:]:
        if area < 40 * s * s:
            continue
        m = np.clip((Y - y) / h, 0, 1.1) * np.clip(1 - np.maximum(np.maximum(x - X, X - x - w), Y - y - h) / (14 * s), 0, 1)
        fly = np.maximum(fly, np.clip(m, 0, 1).astype(np.float32) * .42)
    trees = index(P, j, ["trees"])
    if trees.any():
        t = b(cv2.dilate(trees, np.ones((max(1, int(13 * s)),) * 2, np.uint8)), 8)
        line = np.clip(1 - np.arange(H)[:, None] / (H * .36), 0, 1)
        fly = np.maximum(fly, np.clip(t, 0, 1) * line * .20 * (fly < .01))
    glow = cv2.GaussianBlur(index(P, j, ["window", "farwindow"]), (0, 0), 1.0 * s + .2)
    # along outlines the numbers of two things run together and can look like a third: thin lines are nothing
    emb = cv2.morphologyEx(index(P, j, ["embers"]), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    if j.get("mouth"):  # behind a stove's door only its floor lies in coals
        ys = np.nonzero(emb.max(1) > .5)[0]
        emb = emb * np.clip(1 - (ys.max() - np.arange(H)) / max(1, (ys.max() - ys.min()) * .55), 0, 1)[:, None].astype(np.float32)
    return cloth, fly, np.maximum(glow, emb * .5)


def place(A):
    d, key, name = A.dir, A.key, A.names[0]
    ground, pl = key.split(".")
    j = json.load(open(f"{d}/{name}.json"))
    out = f"{IMG}/{ground}/{pl}"
    cat = catalogue()
    e = cat.setdefault("places", {}).setdefault(key, {})
    e.pop("fire", None)
    e.pop("patches", None)
    e.update({k: j[k] for k in ("size", "fov", "horizon", "facing", "eye", "flames")}, yaw=j.get("yaw", 0), indoors=int(bool(j.get("indoors"))), near=NEAR, octaves=OCTAVES, lights=j["order"], sets={})
    total = 0
    for f in os.listdir(out) if os.path.isdir(out) else ():
        if f.startswith("p_"):
            os.remove(f"{out}/{f}")
    for n, tag in zip(A.names, ("n", "d")):
        P = load(f"{d}/{n}.exr", A.over if tag == "n" else A.over_deep)
        jj = json.load(open(f"{d}/{n}.json"))
        alb, L = layers(P, j["order"])
        if PLACES.get(key, {}).get("ridge"):
            ridge(P, j, *PLACES[key]["ridge"])
        if PLACES.get(key, {}).get("cracks"):
            cracks(P, alb, L, PLACES[key]["cracks"])
        if PLACES.get(key, {}).get("holes"):
            holes(alb, L, PLACES[key]["holes"])
        if j.get("indoors"):
            mend(P, L, PLACES.get(key, {}).get("seams", ()), PLACES.get(key, {}).get("wall"))
        else:
            close(P, alb, L)
        H, W = alb.shape[:2]
        if tag == "n":
            before = lum(alb)
        elif before.shape == (H, W):
            turns(A)
            e["order"] = 1
        hi = {}
        sizes = {}
        for g in j["order"]:
            v = L[g]
            top = float(np.percentile(v[P["Combined"][..., 3] > .5], 99.85)) or 1.0
            hi[g] = round(top, 5)
            sizes[g] = webp(f"{out}/{tag}_{g}.webp", np.cbrt(np.clip(v / top, 0, 1)), 84 if g in ("sky", "fire1", "fire2", "fire3", "moon") else 80)
        sizes["colour"] = webp(f"{out}/{tag}_c.webp", srgb(alb), 84)
        # exact, or outlines would break up into squares; half as many points are enough
        z = distance(P)
        sizes["far"] = webp(f"{out}/{tag}_z.webp", z[::2, ::2] if W > 1600 else z, 101)
        if tag == "n":
            live(e, key, P, jj, out)
        sizes["sky?"] = webp(f"{out}/{tag}_a.webp", P["Combined"][..., 3], 90)
        cloth, fly, glow = masks(P, dict(jj, mouth=PLACES.get(key, {}).get("mouth")), H, W)
        half = lambda m: cv2.resize(m, (W // 2, H // 2), interpolation=cv2.INTER_AREA)  # noqa: E731
        sizes["cloth"] = webp(f"{out}/{tag}_m.webp", half(cloth), 85)
        sizes["fly"] = webp(f"{out}/{tag}_f.webp", half(fly), 85)
        sizes["glow"] = webp(f"{out}/{tag}_g.webp", glow, 101)
        e["sets"][tag] = {"hi": hi, "w": W, "h": H}
        print(tag, W, H, {k: v // 1000 for k, v in sizes.items()}, "kB; together", round(sum(sizes.values()) / 1e6, 2), "MB", flush=True)
        total += sum(sizes.values())
        if tag == "n" and A.patch:  # the piece as it always is, too: what lies there is changed without touching the rest
            e["patches"] = {}
            for n_ in A.patch:
                pj = json.load(open(f"{d}/{n_}.json"))
                own = pj["patch"].rstrip("0123456789") + "0"
                if own not in e["patches"] and not own.startswith("kit_"):  # what was bought stays
                    x0, y0, x1, y1 = (round(v * k_) for v, k_ in zip(pj["crop"], (W, H, W, H)))
                    c = (slice(y0, y1), slice(x0, x1))
                    total += piece(own, pj["crop"], alb[c], {g: L[g][c] for g in L}, distance(P)[c], P["Depth.Z"][c], P["Combined"][..., 3][c], glow[c], j, out, e)
    for n in A.patch:
        P = load(f"{d}/{n}.exr")
        jj = json.load(open(f"{d}/{n}.json"))
        alb, L = layers(P, j["order"])
        H, W = alb.shape[:2]
        total += piece(jj["patch"], jj["crop"], alb, L, distance(P), P["Depth.Z"], P["Combined"][..., 3], masks(P, jj, H, W)[2], j, out, e)
    write(cat)
    drawn(key)
    print("together", round(total / 1e6, 2), "MB")


SKETCH = (420, 236)


def sketch(A):
    """A place as somebody drew it in ink on a corner of paper, for the war table: pen lines where one thing ends and the next
    begins, a thin wash where it is dark, bare paper where there is light. It is made from what is packed, so every place gets
    its own without anybody's hand."""
    for key in [A.dir] if A.dir else sorted(catalogue()["places"]):
        drawn(key)


def drawn(key):
    cat = catalogue()
    if any(key in g["row"] for g in DATA.GROUNDS.values()):  # nobody goes to the others from the table
        e, out = cat["places"][key], f"{IMG}/{key.replace('.', '/')}"
        tag = "d" if "d" in e["sets"] and not e.get("indoors") else "n"
        s = e["sets"][tag]
        rd = lambda n: cv2.imread(f"{out}/{tag}_{n}.webp", cv2.IMREAD_COLOR if n == "c" else cv2.IMREAD_GRAYSCALE)  # noqa: E731, B023
        W, H = SKETCH[0] * 2, SKETCH[1] * 2
        fit = lambda m: cv2.resize(m.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)  # noqa: E731, B023
        E = np.zeros((H, W), np.float32)
        want = {"sky": .5, "sunN": .35, "sunW": .35, "fire1": .5, "tent": .4, "wall": .3, "post": .3, "torch": .3, "window": .25, "door": .5} if not e.get("indoors") else {g: 1.0 for g in e["lights"]}
        for g, k in want.items():
            if g in s["hi"]:
                v = fit((rd(g).astype(np.float32) / 255) ** 3)
                E += k * v / max(float(np.percentile(v, 97)), 1e-4)
        c = rd("c")[..., :3].astype(np.float32) / 255
        there = fit(rd("a").astype(np.float32) / 255) if os.path.exists(f"{out}/{tag}_a.webp") else np.ones((H, W), np.float32)
        z = fit(rd("z").astype(np.float32) / 255)
        t = fit(lum(c ** 2.2)) * np.minimum(E, 1.6)
        t = np.where(there > .5, t, np.percentile(t, 98))
        t = np.clip((t / np.percentile(t, 96)), 0, 1) ** .45
        # the wash: three tones, each with a soft edge, on wet paper
        r = np.random.default_rng(len(key) * 7 + ord(key[-1]))
        cloud = lambda q: cv2.resize(cv2.GaussianBlur(r.normal(0, 1, (H // q + 2, W // q + 2)).astype(np.float32), (0, 0), 1), (W, H), interpolation=cv2.INTER_CUBIC)  # noqa: E731, B023
        b = cv2.bilateralFilter(t, 0, .12, 7) + .05 * cloud(14) + .03 * cloud(5)
        step = lambda at, w: 1 / (1 + np.exp((b - at) / w))  # noqa: E731, B023
        lo, mid, hi = (np.percentile(b, p_) for p_ in (14, 38, 64))
        wash = .16 * step(hi, .035) + .22 * step(mid, .03) + .30 * step(lo, .025)
        # the pen
        g = lambda m, k: cv2.GaussianBlur(m, (0, 0), k)  # noqa: E731
        d = g(t, 1.1) - .985 * g(t, 2.4)
        line = 1 - np.where(d > .004, 1.0, 1 + np.tanh(26 * (d - .004)))
        edge = np.hypot(cv2.Sobel(g(z, 1.0), cv2.CV_32F, 1, 0), cv2.Sobel(g(z, 1.0), cv2.CV_32F, 0, 1))
        line = np.maximum(np.clip(line, 0, 1), np.clip((edge - .05) * 5, 0, 1))
        line = np.clip(line * (1.05 + .35 * cloud(24)), 0, 1)
        ink = 1 - (1 - .90 * line) * (1 - wash)
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        rim = np.minimum(np.minimum(x / W, 1 - x / W) * W / H, np.minimum(y / H, 1 - y / H)) + .030 * cloud(40) + .012 * cloud(9)
        ink *= np.clip((rim - .035) / .045, 0, 1)
        ink = cv2.resize(ink, SKETCH, interpolation=cv2.INTER_AREA)
        im = np.dstack([np.full(ink.shape, v, np.uint8) for v in (22, 34, 50)] + [(np.round(np.clip(ink, 0, 1) * 20) / 20 * 255).astype(np.uint8)])
        cv2.imwrite(f"{out}/sketch.webp", im, [cv2.IMWRITE_WEBP_QUALITY, 82])
        print("drawn:", key, os.path.getsize(f"{out}/sketch.webp") // 1024, "KB")


def pieces(A):
    """More things that can stand in a place that is packed already."""
    ground, pl = A.key.split(".")
    cat, out = catalogue(), f"{IMG}/{ground}/{pl}"
    e = cat["places"][A.key]
    for n in A.names:
        P, jj = load(f"{A.dir}/{n}.exr"), json.load(open(f"{A.dir}/{n}.json"))
        alb, L = layers(P, jj["order"])
        H, W = alb.shape[:2]
        piece(jj["patch"], jj["crop"], alb, L, distance(P), P["Depth.Z"], P["Combined"][..., 3], masks(P, jj, H, W)[2], jj, out, e)
    write(cat)


def front(e, j, z, W, H, out):
    """What stands in front of the fire, exactly."""
    fx, fy, fd = j["fire"]["page"]
    f = W / 2 / np.tan(np.radians(j["fov"] / 2))
    r = f / fd  # points to a metre, at the fire
    x0, x1, y0, y1 = (int(v) for v in (fx * W - 1.05 * r, fx * W + 1.05 * r, fy * H - 2.2 * r, fy * H + .55 * r))
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    m = (z[y0:y1, x0:x1] < fd - .16).astype(np.float32)
    webp(f"{out}/front.webp", cv2.GaussianBlur(m, (0, 0), .8 * W / 2592 + .3), 88)
    e["fire"] = dict(j["fire"], box=[round(x0 / W, 5), round(y0 / H, 5), round(x1 / W, 5), round(y1 / H, 5)])


def mouth(e, j, at, m, W, H, out):
    """at: where in the scene the foot of the opening is. m: what glows in it."""
    ys, xs = np.nonzero(m > .5)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    gx, gy = x1 - x0, y1 - y0
    X0, Y0, X1, Y1 = max(0, x0 - 2 * gx), max(0, y0 - 3 * gy), min(W, x1 + 2 * gx), min(H, y1 + gy)
    webp(f"{out}/front.webp", cv2.GaussianBlur(1 - m[Y0:Y1, X0:X1], (0, 0), .8 * W / 2592 + .3), 92)
    e["fire"] = dict(j["fire"], at=list(at), page=[round((x0 + x1) / 2 / W, 5), round(y1 / H, 5), j["fire"]["page"][2]], box=[round(X0 / W, 5), round(Y0 / H, 5), round(X1 / W, 5), round(Y1 / H, 5)])


def last_wall(P, near):
    """How far a room really goes: from about there outwards as long as something solid follows on something solid. Weather begins behind it."""
    z = P["Depth.Z"][P["Combined"][..., 3] > .5]
    n = np.histogram(np.log(np.clip(z, .1, 4000)), bins=np.log(near * .8) + np.arange(0, 80) * .015)[0]
    i = 14
    while i < 60 and n[i:i + 5].sum() > 40:
        i += 1
    far = near * .8 * math.exp(i * .015)
    return round(min(max(near, far), near * 1.18) * 1.03, 2)  # through an open door the ground goes on and on: that isn't the room


def live(e, key, P, j, out):
    """What moves: where smoke leaves, where fires burn far away, and what stands in front of the fire."""
    H, W = P["Depth.Z"].shape
    p = PLACES.get(key, {})
    z = np.where(P["Combined"][..., 3] < .5, 1e6, P["Depth.Z"])
    if p.get("mouth"):  # the fire of a closed stove is seen through its mouth, and nowhere else
        mouth(e, j, p["mouth"], index(P, j, ["embers"]), W, H, out)
    elif j.get("fire") and 0 < j["fire"]["page"][0] < 1 and 0 < j["fire"]["page"][1] < 1:
        front(e, j, z, W, H, out)
    elif j.get("fire"):  # beside the reader: only its light is seen
        e["fire"] = j["fire"]
    hill = index(P, j, ["far"])
    if j.get("indoors") and p.get("wall"):
        e["ends"] = last_wall(P, p["wall"])
        print("the room ends at", e["ends"], "(places.py says", p["wall"], ")")
    rng, far = np.random.default_rng(4), []
    for a, b, high, n in p.get("far", []):
        xs = [a + (b - a) * rng.random() ** .8]  # people make fires beside each other, not in a row: a few together, a gap, one on its own
        while len(xs) < n:
            xs.append(np.clip(xs[-1] + (b - a) * rng.normal(0, .07), a, b) if rng.random() < .55 else rng.uniform(a, b))
        for x in xs:
            col = np.flatnonzero(hill[:, min(W - 1, int(x * W))] > .5)
            if len(col) < 8:
                continue
            y = col[-1] + (col[0] - col[-1]) * (high + rng.normal(0, .055) + .03 * np.sin(x * 23))
            yy, xx = int(y), int(x * W)
            if hill[max(0, yy - 1):yy + 2, max(0, xx - 1):xx + 2].min() > .5:
                far.append([round(x, 4), round(float(y) / H, 4), round(1.1 + 2.3 * rng.random() ** 2, 2)])
    if far:
        e["lights_far"] = far


def piece(name, crop, alb, L, z, metres, alpha, glow, j, out, e):
    """A piece of the picture with something else standing in it: all its layers on one sheet, five across."""
    H, W = alb.shape[:2]
    hi = e["sets"]["n"]["hi"]
    tiles = [np.cbrt(np.clip(L[g] / hi[g], 0, 1)) for g in j["order"]] + [z, alpha, glow]
    rows = (len(tiles) + 4) // 5
    sheet = np.zeros((rows * H, 5 * W), np.float32)
    for i, t in enumerate(tiles):
        sheet[(i // 5) * H:(i // 5 + 1) * H, (i % 5) * W:(i % 5 + 1) * W] = t
    # in a room a piece can stand before a window: there distance has to be exact, or everything gets a black rim
    s = webp(f"{out}/p_{name}_l.webp", sheet, 101 if j.get("indoors") and z.max() - z.min() > .3 else 82) + webp(f"{out}/p_{name}_c.webp", srgb(alb), 88)
    if name.startswith("logs") and j.get("fire"):  # and what of it stands in front of the flames
        s += webp(f"{out}/p_{name}_f.webp", cv2.GaussianBlur((metres < j["fire"]["page"][2] - .16).astype(np.float32), (0, 0), 1.1), 88)
    e.setdefault("patches", {})[name] = {"at": [round(v, 6) for v in crop], "w": W, "h": H, "rows": rows}
    print("piece", name, W, H, s // 1000, "kB", flush=True)
    return s


def shadow(A):
    clip = A.names[0]
    j = json.load(open(f"{A.dir}/{clip}.json"))
    ground, pl = A.key.split(".")
    one = lambda n: lum(load(f"{A.dir}/{n}.exr")["RGB"])  # noqa: E731
    base = np.maximum(one(clip + "_none"), 1e-4)
    f = [np.clip((one(f"{clip}_{i:03d}") + .004 * base.max()) / (base + .004 * base.max()), 0, 1) for i in range(j["frames"])]
    h, w = f[0].shape
    across = int(np.ceil(np.sqrt(len(f) * h / w)))
    rows = -(-len(f) // across)
    sheet = np.ones((rows * h, across * w), np.float32)
    for i, x in enumerate(f):
        sheet[(i // across) * h:(i // across + 1) * h, (i % across) * w:(i % across + 1) * w] = cv2.GaussianBlur(x, (0, 0), .7)
    s = webp(f"{IMG}/{ground}/{pl}/s_{clip}.webp", sheet, 72)
    cat = catalogue()
    cat["places"][A.key].setdefault("shadows", {})[clip] = {"at": j["crop"], "frames": len(f), "length": j["length"], "across": across, "rows": rows}
    write(cat)
    print("shadow", clip, sheet.shape, s // 1000, "kB")


def flame(A):
    cat = catalogue()
    for kind, (w, h), cut in (("fire", (128, 160), (.16, .84)), ("torch", (64, 96), (.14, .86))):
        a = np.load(f"{A.dir}/{kind}.npy").astype(np.float32)
        x0, x1 = int(a.shape[2] * cut[0]), int(a.shape[2] * cut[1])
        f = [cv2.resize(x[:, x0:x1], (w, h), interpolation=cv2.INTER_AREA) / 1.4 for x in a]
        n = 8
        sheet = np.vstack([np.hstack(f[r * n:r * n + n]) for r in range(len(f) // n)])
        s = webp(f"{IMG}/{kind}.webp", np.sqrt(sheet), 80)
        cat.setdefault("flames", {})[kind] = {"across": n, "rows": len(f) // n, "frames": len(f), "ratio": round((x1 - x0) / a.shape[1], 4)}
        print(kind, sheet.shape, s // 1000, "kB")
    write(cat)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what"); ap.add_argument("dir", nargs="?"); ap.add_argument("key", nargs="?"); ap.add_argument("names", nargs="*"); ap.add_argument("--patch", nargs="*", default=[]); ap.add_argument("--over", nargs="*", default=[]); ap.add_argument("--over_deep", nargs="*", default=[])
    A = ap.parse_args()
    {"place": place, "pieces": pieces, "shadow": shadow, "flame": flame, "turns": turns, "sketch": sketch, "data": lambda A: write(catalogue())}[A.what](A)
    sys.exit(0)
