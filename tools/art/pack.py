"""Packs the rendered artwork for the page: crops each picture to what can be seen, writes WebP, and writes where each belongs.

    python tools/art/pack.py RENDERS [SPREAD_RENDERS]      # -> addon/web/img/table/*.webp, addon/web/js/table_art.js
    python tools/art/pack.py --map MAP_RENDERS             # -> addon/web/img/map/*.webp, addon/web/js/map_art.js
    python tools/art/pack.py --stall STALL_RENDERS         # -> addon/web/img/stall/*.webp, addon/web/js/stall_art.js
"""
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QUALITY = {"table": 74, "spread": 78, "day": 85, "night": 84, "height": 60, "stall": 76}
WHOLE = ("table", "stall", "day", "night", "height")   # filled to the edges: nothing to crop
where, total = {}, 0


def pack(path, name, box, out, fade=44.0, body=False):
    """box: the picture's corner and size, in the page's (or the map's) units; fade: how wide a shadow's last edge is;
    body: also write where the thing itself lies in the picture, without its shadow."""
    global total
    im = Image.open(path)
    x, y, w, h = box
    if name in WHOLE:
        im = im.convert("L" if name == "height" else "RGB")
    else:
        im = im.convert("RGBA")
        # a wide soft shadow can run off the picture: let it die away before the edge, or the edge shows as a line
        px = np.asarray(im).copy()
        yy, xx = np.arange(im.height)[:, None], np.arange(im.width)[None, :]
        near = np.minimum(np.minimum(yy, im.height - 1 - yy), np.minimum(xx, im.width - 1 - xx)) * (w / im.width)
        ease = np.clip(near / fade, 0, 1)
        if body:  # the faint shade over the whole floor is no shadow of this thing
            px[..., 3] = (np.clip(px[..., 3].astype(np.float32) - 16, 0, None) * (255 / 239)).astype(np.uint8)
        px[..., 3] = (px[..., 3] * (ease * ease * (3 - 2 * ease))).astype(np.uint8)
        im = Image.fromarray(px)
        a = px[..., 3]
        ys, xs = np.where(a > 5)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        kx, ky = w / im.width, h / im.height
        im = im.crop((x0, y0, x1, y1))
        if body:
            by, bx = np.where(a > 225)
            solid = [round(v, 1) for v in ((bx.min() - x0) * kx, (by.min() - y0) * ky, (bx.max() + 1 - bx.min()) * kx, (by.max() + 1 - by.min()) * ky)]
        x, y, w, h = x + x0 * kx, y + y0 * ky, (x1 - x0) * kx, (y1 - y0) * ky
    os.makedirs(out, exist_ok=True)
    f = os.path.join(out, name + ".webp")
    im.save(f, "WEBP", quality=QUALITY.get(name, 82), alpha_quality=88, method=6)
    total += os.path.getsize(f)
    where[name] = [round(v, 1) for v in (x, y, w, h)] + (solid if body else [])


def pictures(folder):
    for f in sorted(os.listdir(folder)):
        name, ext = os.path.splitext(f)
        if ext == ".png" and not name.startswith("_"):
            yield os.path.join(folder, f), name


def box_of(folder, name):
    with open(os.path.join(folder, name + ".txt")) as fh:
        return [float(v) for v in fh.read().split()]


def write_js(file, name, folder, unit):
    with open(os.path.join(ROOT, "addon", "web", "js", file), "w", encoding="utf-8") as fh:
        fh.write("/* Written by tools/art/pack.py: for each picture in img/%s, where its corner lies from the thing's own corner, and its size%s. */\n"
                 "window.%s = %s;\n" % (folder, unit, name, json.dumps(where)))
    print(len(where), "pictures,", total // 1024, "KB")


if sys.argv[1] == "--map":
    src, out = sys.argv[2], os.path.join(ROOT, "addon", "web", "img", "map")
    for path, name in pictures(src):
        if name in ("colour", "rough"):
            continue
        whole = name in WHOLE
        pack(path, name, (-290, -100, 1580, 850) if whole else box_of(src, name), out, fade=3.0)
        if whole or name.startswith("token"):
            del where[name]
    # the scrap on the war table: only the country round Vell Toll, where everybody starts
    k = Image.open(os.path.join(src, "day.png")).width / 1580
    Image.open(os.path.join(src, "day.png")).convert("RGB").crop([round(v * k) for v in (92 + 290, 396 + 100, 380 + 290, 596 + 100)]).resize((420, 292), Image.LANCZOS).save(os.path.join(out, "mini.webp"), "WEBP", quality=84, method=6)
    write_js("map_art.js", "MAP_ART", "map", ", in map units")
elif sys.argv[1] == "--stall":
    src, out = sys.argv[2], os.path.join(ROOT, "addon", "web", "img", "stall")
    for path, name in pictures(src):
        pack(path, name, (-440, -170, 2160, 960) if name == "stall" else box_of(src, name), out, fade=36.0, body=name != "stall")
    write_js("stall_art.js", "STALL_ART", "stall", ". The corner is the point it stands on; the last four are the thing itself within its picture, without the shadow")
else:
    src, spread, out = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None, os.path.join(ROOT, "addon", "web", "img", "table")
    with open(os.path.join(ROOT, "addon", "web", "js", "table_art.js"), encoding="utf-8") as fh:  # things not rendered again keep their place
        old = fh.read()
    where.update(json.loads(old[old.index("{"):old.rindex(";")]))
    for path, name in pictures(src):
        pack(path, name, (-440, -170, 2160, 960) if name == "table" else box_of(src, name), out)
    if spread:  # the same book, close: scaled so that it fills the page
        pack(os.path.join(spread, "book.png"), "spread", [v * 2.26 for v in box_of(spread, "book")], out)
    write_js("table_art.js", "TABLE_ART", "table", "")
