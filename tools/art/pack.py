"""Packs the rendered artwork for the page: crops each picture to what can be seen, writes WebP, and writes where each belongs.

    python tools/art/pack.py RENDERS [SPREAD_RENDERS]      # -> addon/web/img/table/*.webp, addon/web/js/table_art.js
"""
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "addon", "web", "img", "table")
QUALITY = {"table": 74, "spread": 78}
src, spread = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
os.makedirs(OUT, exist_ok=True)
where, total = {}, 0


def pack(path, name, box):
    global total
    im = Image.open(path)
    x, y, w, h = box
    if name == "table":
        im = im.convert("RGB")
    else:
        im = im.convert("RGBA")
        # a wide soft shadow can run off the picture: let it die away before the edge, or the edge shows as a line
        px = np.asarray(im).copy()
        yy, xx = np.arange(im.height)[:, None], np.arange(im.width)[None, :]
        near = np.minimum(np.minimum(yy, im.height - 1 - yy), np.minimum(xx, im.width - 1 - xx)) * (w / im.width)
        ease = np.clip(near / 44.0, 0, 1)
        px[..., 3] = (px[..., 3] * (ease * ease * (3 - 2 * ease))).astype(np.uint8)
        im = Image.fromarray(px)
        a = px[..., 3]
        ys, xs = np.where(a > 5)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        kx, ky = w / im.width, h / im.height
        im = im.crop((x0, y0, x1, y1))
        x, y, w, h = x + x0 * kx, y + y0 * ky, (x1 - x0) * kx, (y1 - y0) * ky
    out = os.path.join(OUT, name + ".webp")
    im.save(out, "WEBP", quality=QUALITY.get(name, 82), alpha_quality=88, method=6)
    total += os.path.getsize(out)
    where[name] = [round(v, 1) for v in (x, y, w, h)]


for f in sorted(os.listdir(src)):
    name, ext = os.path.splitext(f)
    if ext == ".png" and not name.startswith("_"):
        if name == "table":
            pack(os.path.join(src, f), name, (-440, -170, 2160, 960))
        else:
            pack(os.path.join(src, f), name, [float(v) for v in open(os.path.join(src, name + ".txt")).read().split()])
if spread:  # the same book, close: scaled so that it fills the page
    k = 2.26
    pack(os.path.join(spread, "book.png"), "spread", [float(v) * k for v in open(os.path.join(spread, "book.txt")).read().split()])
with open(os.path.join(ROOT, "addon", "web", "js", "table_art.js"), "w", encoding="utf-8") as fh:
    fh.write("/* Written by tools/art/pack.py: for each picture in img/table, where its corner lies from the thing's own corner, and its size. */\n"
             "window.TABLE_ART = " + json.dumps(where) + ";\n")
print(len(where), "pictures,", total // 1024, "KB")
