"""Renders the campaign map: a sheet of parchment on the war table whose mountains, woods and rivers stand up from it.

    python tools/art/campaign.py OUT land                               # heights and colours (seconds; needs gcc)
    python tools/art/campaign.py OUT day,night,height --scale 2.5 --samples 64     # the whole map (long)
    python tools/art/campaign.py OUT marker,seal,... --scale 4          # the small things, each with its shadow

Needs Blender as a module (pip install bpy), numpy and scipy. Everything is modelled in this file, in table.py (the table and
its props, the materials) and in land.c (the terrain). The camera leans 38 degrees from straight down; geography.py says
where things lie. Nothing here is a place the player hasn't reached: what the story reveals is rendered as separate small
pictures, which the page puts down only once their episode has been played.
"""
import argparse
import math
import os
import random
import subprocess
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates, zoom

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from geography import CT, FLAT, FORT, P as TOWNS, RANGES, RING, RIVERS, ROADS, SHEET, ST, TILT, WOODS, svg_points  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("what")
ap.add_argument("--samples", type=int, default=64)
ap.add_argument("--scale", type=float, default=2.5, help="pixels per map unit")
ap.add_argument("--crop", default="", help="x0,y0,x1,y1 in map units: only this part, for a closer look")
args = ap.parse_args()
what = args.what.split(",")
os.makedirs(args.out, exist_ok=True)

S, K = 1.5, 2                       # height samples per unit; the pen is K times finer
X0, Y0, X1, Y1 = SHEET
GY0, GY1 = Y0 / CT, Y1 / CT         # on the ground the sheet is longer than it looks from the leaning camera
NX, NY = int((X1 - X0) * S), int((GY1 - GY0) * S)
VIEW = (-290, -100, 1290, 750)      # what the picture shows, in map units


def f(name):
    return os.path.join(args.out, name)


# ------------------------------------------------------------------ the land
def smooth(a, b, t):
    t = np.clip((t - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def clouds(shape, size, seed, octaves=4):
    g, out, amp = np.random.default_rng(seed), np.zeros(shape, np.float32), 1.0
    for o in range(octaves):
        s = max(1.0, size / 2 ** o)
        small = g.standard_normal((int(shape[0] / s) + 4, int(shape[1] / s) + 4)).astype(np.float32)
        yy, xx = np.meshgrid(np.arange(shape[0]) / s + 1, np.arange(shape[1]) / s + 1, indexing="ij")
        out += amp * map_coordinates(small, [yy, xx], order=3 if o < 2 else 1, mode="reflect").astype(np.float32)
        amp *= 0.55
    return out / 1.4


def dist_to(lines, scale=S):
    """Distance on the ground, in map units, from every height sample to the nearest of these lines (given as seen)."""
    m = np.ones((NY, NX), bool)
    for pts in lines:
        for a, b in zip(pts, pts[1:]):
            n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) * S * 2))
            t = np.linspace(0, 1, n)
            i, j = ((a[0] + (b[0] - a[0]) * t - X0) * S).astype(int), (((a[1] + (b[1] - a[1]) * t) / CT - GY0) * S).astype(int)
            ok = (i >= 0) & (j >= 0) & (i < NX) & (j < NY)
            m[j[ok], i[ok]] = False
    return (distance_transform_edt(m) / S).astype(np.float32)


def make_land():
    x = (np.arange(NX) / S + X0)[None, :].astype(np.float32)
    g = (np.arange(NY) / S + GY0)[:, None].astype(np.float32)
    y = g * CT                       # as seen
    mt = np.zeros((NY, NX), np.float32)
    wander = 15 * clouds((NY, NX), 70 * S, 51, 3)
    for r, crest in RANGES:
        d = np.maximum(0, dist_to([crest]) + wander)
        mt = np.maximum(mt, np.exp(-(d / (r * 1.25)) ** 2))
    foot = 0.20 * smooth(-0.4, 1.0, clouds((NY, NX), 130 * S, 52, 3)) * (0.5 + 0.5 * smooth(520, 200, y))
    mt = np.clip(np.maximum(mt * 1.15 - 0.10, foot), 0, 1).astype(np.float32)
    road = dist_to(ROADS)
    river = np.full((NY, NX), 1e3, np.float32)
    for d, w in RIVERS:
        river = np.minimum(river, dist_to([svg_points(d)]) / w)
    river = np.maximum(0, river + 2.2 * clouds((NY, NX), 34 * S, 61, 3)).astype(np.float32)  # banks are never straight
    wob = 11 * clouds((NY, NX), 60 * S, 71, 4)
    free = smooth(9, 48, road + np.where(road > 14, wob * smooth(14, 40, road), 0)) * smooth(4, 26, river)
    for q in FLAT:
        if q[0] == "disc":
            free = free * smooth(q[3], q[3] + q[4], np.hypot(x - q[1], (y - q[2]) / CT) + wob * 1.3)
        else:
            dx, dy = np.maximum(np.maximum(q[1] - x, x - q[3]), 0), np.maximum(np.maximum(q[2] - y, y - q[4]), 0)
            free = free * smooth(0, q[5], np.hypot(dx, dy / CT) + np.where(np.hypot(dx, dy) > 0, wob * 1.3, 0))
    rim = np.minimum(np.minimum(x - X0, X1 - x), np.minimum(g - GY0, GY1 - g))
    free = np.broadcast_to(free * smooth(12, 46, rim), (NY, NX)).astype(np.float32)
    np.stack([mt, free, river, road]).astype(np.float32).tofile(f("masks.f32"))
    exe = f("land")
    subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-o", exe, os.path.join(HERE, "land.c"), "-lm"], check=True)
    subprocess.run([exe, str(NX), str(NY), str(S), f("masks.f32"), f("height.f32"), f("ink.f32"), str(K)], check=True)
    h = np.fromfile(f("height.f32"), np.float32).reshape(NY, NX)
    # Vell Toll stands on its own low hill
    d = np.hypot(x - FORT[0], (y - FORT[1]) / CT)
    h = h + 7.0 * (1 - smooth(30, 62, d))
    h.astype(np.float32).tofile(f("height.f32"))
    print("land", NX, NY, "highest", round(float(h.max()), 1), flush=True)
    paint(h, river, road)


def paint(h, river, road):
    """What the pen and the brush did: parchment, washes, hachures, snow, ice, the folds the sheet was carried in."""
    from PIL import Image
    w, l = NX * K, NY * K
    up = lambda m, order=1: zoom(m, K, order=order)[:l, :w]  # noqa: E731
    H, riv = up(h), up(river)
    ink = np.fromfile(f("ink.f32"), np.float32).reshape(l, w)
    big, mid, fine = clouds((l, w), 420, 3), clouds((l, w), 90, 5), clouds((l, w), 16, 9, 3)
    light, dark = np.array([0.830, 0.755, 0.620]), np.array([0.730, 0.630, 0.480])
    t = smooth(-0.9, 0.9, big * 0.7 + mid * 0.45)[..., None]
    c = dark + (light - dark) * t
    c = c * (1 + 0.035 * fine[..., None])
    # a wash of brown in the hollows, so the slopes rise out of it
    hollow = smooth(0.5, 7.0, gaussian_filter(H, 9 * K) - H)
    c = c * (1 - 0.30 * hollow[..., None] * np.array([0.7, 1.0, 1.25]))
    # snow: thick on the heights, thin and blown on the plain
    xi, yi = np.arange(w)[None, :], np.arange(l)[:, None]
    rimd = np.minimum(np.minimum(xi, w - xi), np.minimum(yi, l - yi)) / (S * K)
    gy, gx = np.gradient(gaussian_filter(H, 1.2), 1 / (S * K))
    steep = np.hypot(gx, gy)
    snow = smooth(15, 33, H + 7.5 * mid + 3 * fine - 5.0 * np.clip(steep - 0.7, 0, 1.5))
    lee = smooth(-1.2, 1.4, gaussian_filter(H, 5 * K) - H + 0.6 * mid)          # blown off the crests, caught behind them
    dust = (0.16 + 0.66 * smooth(-0.35, 1.05, mid * 0.75 + big * 0.55 + 0.30 * fine)) * (0.45 + 0.55 * lee) * smooth(4, 10, riv) * smooth(0, 60, rimd)
    snow = np.maximum(snow, dust)
    c = c + (np.array([0.900, 0.915, 0.930]) - c) * snow[..., None]
    pen = ink * (1 - 0.42 * snow)
    c = c * (1 - pen[..., None] * np.array([0.74, 0.79, 0.83]))
    # the rivers: ice, cracked, between two inked banks
    ice = 1 - smooth(4.6, 5.8, riv + 0.5 * mid)
    crack = np.abs(clouds((l, w), 34, 21, 3)) < 0.035
    crack = gaussian_filter(crack.astype(np.float32), 0.7)
    icec = np.array([0.560, 0.625, 0.650]) * (1 + 0.10 * fine[..., None] + 0.16 * mid[..., None]) + 0.30 * crack[..., None]
    c = c + (icec - c) * ice[..., None]
    drift = smooth(0.4, 1.3, clouds((l, w), 60, 33, 3)) * ice
    c = c + (np.array([0.88, 0.90, 0.92]) - c) * 0.8 * drift[..., None]
    bank = np.exp(-((riv + 0.5 * mid - 5.7) / 0.62) ** 2) * (0.7 + 0.3 * smooth(-0.6, 0.6, fine))
    c = c * (1 - 0.80 * bank[..., None])
    # folded in three one way and in two the other, for years
    xs, ys = np.arange(w)[None, :] / w, np.arange(l)[:, None] / l
    fold = np.zeros((l, w), np.float32)
    for at, axis in ((1 / 3, xs), (2 / 3, xs), (0.5, ys)):
        d = np.abs(axis - at) * (w if axis is xs else l) + 0.8 * fine
        fold = np.maximum(fold, np.broadcast_to(np.exp(-(d / 2.0) ** 2), (l, w)))
    c = c + (np.array([0.88, 0.80, 0.64]) - c) * 0.38 * (fold * smooth(-0.8, 0.5, mid))[..., None]
    # browned, handled edges
    rim = np.minimum(np.minimum(xs * w, w - xs * w), np.minimum(ys * l, l - ys * l)) / (S * K)
    burn = 1 - smooth(0, 1, (rim + 7 * mid + 3 * fine) / 17)
    c = c + (np.array([0.300, 0.185, 0.090]) - c) * (0.86 * burn)[..., None]
    Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(f("colour.png"), compress_level=1)
    rough = 0.88 - 0.72 * ice * (1 - 0.8 * drift) - 0.12 * snow
    Image.fromarray((np.clip(rough, 0, 1) * 255).astype(np.uint8)).save(f("rough.png"), compress_level=1)
    np.save(f("fold.npy"), fold[::K, ::K].astype(np.float32))


if "land" in what:
    make_land()
    what.remove("land")
    if not what:
        sys.exit(0)


# ------------------------------------------------------------------ the scene
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector, noise  # noqa: E402

import table as T  # noqa: E402  (materials, props and helpers; it starts an empty scene)

scene = T.scene
srgb, simple, wood, material, N, ramp = T.srgb, T.simple, T.wood, T.material, T.N, T.ramp
R = random.Random(11)
U = 0.01                            # one map unit in the scene
HGT = None


def G(mx, my, z=0.0):
    """A place as seen on the map (map units, y down) and a height in map units, in the scene."""
    return Vector((mx * U, -my / CT * U, z * U))


def ground(mx, my):
    global HGT
    if HGT is None:
        HGT = np.fromfile(f("height.f32"), np.float32).reshape(NY, NX)
    i, j = (mx - X0) * S, (my / CT - GY0) * S
    if i < 0 or j < 0 or i >= NX - 1 or j >= NY - 1:
        return 0.0
    return float(HGT[int(j), int(i)])


PAPER_Z = 6.5                       # the sheet's own thickness above the wood


def snowy(name, col, rough=0.75, vary=0.3, scale=14.0, bump=0.3, start=0.55, amount=1.0):
    """A material with snow lying on whatever faces up."""
    def build(t, b, out):
        co = T.coords(t, (1, 1, 1))
        n = N(t, "ShaderNodeTexNoise", i_Scale=scale, i_Detail=5.0, i_Roughness=0.6)
        t.links.new(co.outputs[0], n.inputs["Vector"])
        base = ramp(t, n.outputs[0], [(0.3, tuple(c * (1 - vary) for c in col)), (0.7, tuple(min(1, c * (1 + vary)) for c in col))])
        geo = N(t, "ShaderNodeNewGeometry")
        sep = N(t, "ShaderNodeSeparateXYZ")
        t.links.new(geo.outputs["Normal"], sep.inputs[0])
        add = N(t, "ShaderNodeMath", operation="MULTIPLY_ADD")
        add.inputs[1].default_value = 0.35
        t.links.new(n.outputs[0], add.inputs[0])
        t.links.new(sep.outputs["Z"], add.inputs[2])
        s = ramp(t, add.outputs[0], [(start + 0.17, (0, 0, 0)), (start + 0.32, (amount,) * 3)])
        t.links.new(T.mixcol(t, s.outputs[0], base.outputs[0], (0.86, 0.89, 0.93)), b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough
        bp = N(t, "ShaderNodeBump", i_Strength=bump, i_Distance=0.004)
        t.links.new(n.outputs[0], bp.inputs["Height"])
        t.links.new(bp.outputs[0], b.inputs["Normal"])
    return material(name, build)


STONE = snowy("stone", srgb("#8b8172"), vary=0.22, scale=26, start=0.62)
ROOF = snowy("roof", srgb("#3b3130"), vary=0.25, scale=30, start=0.30, amount=0.9)
PLANK = snowy("plank", srgb("#5d4330"), vary=0.35, scale=30, start=0.6)
NEEDLE = snowy("needle", srgb("#46573f"), vary=0.45, scale=9, bump=0.0, start=0.42, amount=0.9)
CANVAS = snowy("canvas", srgb("#8d2f22"), vary=0.2, scale=22, start=0.62, amount=0.7)
CLOTH = snowy("cloth", srgb("#a08a66"), vary=0.2, scale=22, start=0.6, amount=0.7)
CARVED = simple("carved", srgb("#9a6a3c"), rough=0.45, noise_scale=10, vary=0.3, bump=0.08, coat=0.25)
FLAGRED = simple("flagred", srgb("#a3241a"), rough=0.7, noise_scale=8, vary=0.15, bump=0.1)
ICE_ST = simple("ember", srgb("#241a14"), rough=0.9)
WINDOW = T.glow("window", (1.0, 0.50, 0.16), 9.0)
FIRE = T.glow("fire", (1.0, 0.42, 0.10), 26.0)


def mesh(name, verts, faces, mat, smooth_=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    return T.link(me, name, mat, smooth=smooth_)


def make_sheet():
    """The parchment with the land in it."""
    h = np.fromfile(f("height.f32"), np.float32).reshape(NY, NX)
    fold = np.load(f("fold.npy"))
    xs, gs = np.arange(NX) / S + X0, np.arange(NY) / S + GY0
    x, g = np.meshgrid(xs, gs)
    w, l = X1 - X0, GY1 - GY0
    u, v = (x - X0) / w, (g - GY0) / l
    rag = lambda size, seed: clouds((NY, NX), size * S, seed, 4)  # noqa: E731
    x = x + 3.4 * rag(26, 81) * ((1 - u) ** 30 - u ** 30)
    g = g + 3.4 * rag(26, 82) * ((1 - v) ** 30 - v ** 30)
    z = PAPER_Z + h + 1.1 * rag(260, 83) - 0.9 * fold
    for cu, cv, lift in ((0, 0, 15), (1, 0, 5), (1, 1, 17), (0, 1, 9)):   # corners that won't lie flat; a dagger holds one
        d = np.hypot((u - cu) * w, (v - cv) * l)
        z = z + lift * np.clip(1 - d / 88, 0, 1) ** 2.2
    co = np.stack([x * U, -g * U, z * U], axis=-1).reshape(-1, 3).astype(np.float32)
    n = NX * NY
    me = bpy.data.meshes.new("sheet")
    a = (np.arange(NY - 1)[:, None] * NX + np.arange(NX - 1)[None, :]).reshape(-1).astype(np.int32)
    quads = np.stack([a, a + NX, a + NX + 1, a + 1], axis=-1)
    me.vertices.add(n)
    me.vertices.foreach_set("co", co.reshape(-1))
    me.loops.add(len(a) * 4)
    me.loops.foreach_set("vertex_index", quads.reshape(-1))
    me.polygons.add(len(a))
    me.polygons.foreach_set("loop_start", np.arange(0, len(a) * 4, 4, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(a), bool))
    uv = me.uv_layers.new(name="UV")
    us, vs = np.arange(NX) / (NX - 1), 1 - np.arange(NY) / (NY - 1)
    uu, vv = np.meshgrid(us, vs)
    uvs = np.stack([uu, vv], axis=-1).reshape(-1, 2).astype(np.float32)[quads.reshape(-1)]
    uv.data.foreach_set("uv", uvs.reshape(-1))
    me.update()
    me.validate()

    def build(t, b, out):
        tc = N(t, "ShaderNodeTexCoord")
        col, rou = N(t, "ShaderNodeTexImage"), N(t, "ShaderNodeTexImage")
        col.image, rou.image = bpy.data.images.load(f("colour.png")), bpy.data.images.load(f("rough.png"))
        rou.image.colorspace_settings.name = "Non-Color"
        col.interpolation = "Cubic"
        for im in (col, rou):
            t.links.new(tc.outputs["UV"], im.inputs[0])
        t.links.new(col.outputs[0], b.inputs["Base Color"])
        t.links.new(rou.outputs[0], b.inputs["Roughness"])
        b.inputs["Specular IOR Level"].default_value = 0.3
        fib = N(t, "ShaderNodeTexNoise", i_Scale=60.0, i_Detail=3.0, i_Roughness=0.7)
        co_ = T.coords(t, (1, 1, 1))
        t.links.new(co_.outputs[0], fib.inputs["Vector"])
        bp = N(t, "ShaderNodeBump", i_Strength=0.14, i_Distance=0.006)
        t.links.new(fib.outputs[0], bp.inputs["Height"])
        t.links.new(bp.outputs[0], b.inputs["Normal"])
    return T.link(me, "sheet", material("land", build), smooth=False)


def make_woods():
    """Three thousand firs, each a little different, in one mesh."""
    verts, faces = [], []
    river = np.fromfile(f("masks.f32"), np.float32).reshape(4, NY, NX)[2]
    road = np.fromfile(f("masks.f32"), np.float32).reshape(4, NY, NX)[3]
    g = random.Random(1729)
    count = 0
    def fir(mx, my, s):
        base = G(mx, my, ground(mx, my) + PAPER_Z)
        turn, lean = g.uniform(0, 6.28), (g.uniform(-0.06, 0.06), g.uniform(-0.06, 0.06))
        for k, (z0, z1, r) in enumerate(((0.12, 0.62, 0.34), (0.36, 0.84, 0.26), (0.62, 1.08, 0.17))):
            i0, seg = len(verts), 8
            for q in range(seg):
                a = turn + k * 0.5 + q * 2 * math.pi / seg
                rr = r * (1.0 if q % 2 else 0.74) * g.uniform(0.9, 1.1)
                verts.append((base.x + (rr * math.cos(a) + lean[0] * z0) * s * U, base.y + (rr * math.sin(a) + lean[1] * z0) * s * U, base.z + (z0 - (0.05 if q % 2 else 0)) * s * U))
            verts.append((base.x + lean[0] * z1 * s * U, base.y + lean[1] * z1 * s * U, base.z + z1 * s * U))
            for q in range(seg):
                faces.append((i0 + q, i0 + (q + 1) % seg, i0 + seg))
            faces.append(tuple(range(i0 + seg - 1, i0 - 1, -1)))
    for cx, cy, rx, ry, n in WOODS:
        for _ in range(int(n * 3.4)):
            a, r = g.uniform(0, 2 * math.pi), math.sqrt(g.random()) * (1 + 0.25 * g.gauss(0, 0.6))
            mx, my = cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r
            if noise.noise(Vector((mx * 0.03, my * 0.04, 2.2))) < -0.18:      # clearings
                continue
            i, j = int((mx - X0) * S), int((my / CT - GY0) * S)
            if not (24 < i < NX - 24 and 24 < j < NY - 24) or river[j, i] < 8 or road[j, i] < 11 or math.hypot(mx - FORT[0], (my - FORT[1]) / 0.86) < RING + 20:
                continue
            if any(q[0] == "rect" and q[1] - 4 < mx < q[3] + 4 and q[2] - 4 < my < q[4] + 10 for q in FLAT) or math.hypot(mx - 930, my - 560) < 62 or math.hypot(mx - TOWNS[1][0] - 22, (my - TOWNS[1][1] - 14) * 1.2) < 62 or (math.hypot(mx - 330, (my - 566) * 1.5) < 104):
                continue
            h = ground(mx, my)
            if h > 36:
                continue
            fir(mx, my, g.uniform(8.5, 14.0) * (1 - 0.006 * h))
            count += 1
    print("firs", count, flush=True)
    return mesh("woods", verts, faces, NEEDLE)


def crenel(verts, faces, x0, y0, x1, y1, z0, z1):
    i = len(verts)
    verts += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces += [(i, i + 3, i + 2, i + 1), (i + 4, i + 5, i + 6, i + 7), (i, i + 1, i + 5, i + 4), (i + 1, i + 2, i + 6, i + 5), (i + 2, i + 3, i + 7, i + 6), (i + 3, i, i + 4, i + 7)]


class Model:
    """Small buildings, in map units around a place; x to the right, y away from the viewer, z up."""

    def __init__(self, mx, my, scale=1.0, turn=0.0, z=None):
        self.o, self.s, self.t = G(mx, my, PAPER_Z + (ground(mx, my) if z is None else z)), scale, turn
        self.parts, self.objs = {}, []

    def put(self, v):
        c, s = math.cos(self.t), math.sin(self.t)
        return (self.o.x + (v[0] * c - v[1] * s) * self.s * U, self.o.y + (v[0] * s + v[1] * c) * self.s * U, self.o.z + v[2] * self.s * U)

    def _of(self, mat):
        return self.parts.setdefault(mat.name, (mat, [], []))

    def block(self, mat, x0, y0, x1, y1, z0, z1):
        m, v, fs = self._of(mat)
        crenel(v, fs, x0, y0, x1, y1, z0, z1)

    def round(self, mat, x, y, r0, r1, z0, z1, seg=14, top=True):
        m, v, fs = self._of(mat)
        i = len(v)
        for r, z in ((r0, z0), (r1, z1)):
            v += [(x + r * math.cos(2 * math.pi * k / seg), y + r * math.sin(2 * math.pi * k / seg), z) for k in range(seg)]
        fs += [(i + k, i + (k + 1) % seg, i + seg + (k + 1) % seg, i + seg + k) for k in range(seg)]
        if top and r1 > 0.05:
            fs.append(tuple(i + seg + k for k in range(seg)))

    def battlements(self, mat, x0, y0, x1, y1, z, n, d=1.3, h=2.2):
        """Merlons along the line from one corner to the other."""
        l = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / l, (y1 - y0) / l
        for k in range(n):
            a, b = l * (k + 0.2) / n, l * (k + 0.8) / n
            p, q = (x0 + ux * a, y0 + uy * a), (x0 + ux * b, y0 + uy * b)
            self.block(mat, min(p[0], q[0]) - d / 2 * abs(uy), min(p[1], q[1]) - d / 2 * abs(ux), max(p[0], q[0]) + d / 2 * abs(uy), max(p[1], q[1]) + d / 2 * abs(ux), z, z + h)

    def tower(self, x, y, r, h, roof=None):
        self.round(STONE, x, y, r * 1.12, r, 0, h, 16)
        self.round(STONE, x, y, r * 1.18, r * 1.18, h - 1.2, h + 0.6, 16)
        if roof:
            self.round(ROOF, x, y, r * 1.35, 0.01, h + 0.6, h + roof, 16, top=False)
        else:
            for k in range(8):
                a = (k + 0.5) * math.pi / 4
                self.round(STONE, x + math.cos(a) * r * 1.02, y + math.sin(a) * r * 1.02, 1.15, 1.15, h + 0.6, h + 2.8, 5)

    def house(self, x, y, w, d, h, roof, wall=None, cap=None):
        wall, cap = wall or PLANK, cap or ROOF
        self.block(wall, x - w / 2, y - d / 2, x + w / 2, y + d / 2, 0, h)
        m, v, fs = self._of(cap)
        i, e = len(v), 0.8
        v += [(x - w / 2 - e, y - d / 2 - e, h - 0.3), (x + w / 2 + e, y - d / 2 - e, h - 0.3), (x + w / 2 + e, y + d / 2 + e, h - 0.3), (x - w / 2 - e, y + d / 2 + e, h - 0.3), (x - w / 2 - e, y, h + roof), (x + w / 2 + e, y, h + roof)]
        fs += [(i, i + 1, i + 5, i + 4), (i + 2, i + 3, i + 4, i + 5), (i + 1, i + 2, i + 5), (i + 3, i, i + 4), (i, i + 3, i + 2, i + 1)]

    def build(self):
        for mat, v, fs in self.parts.values():
            self.objs.append(mesh("part", [self.put(p) for p in v], fs, mat))
        return self.objs


def make_fort():
    """Vell Toll: curtain walls, four towers, a gatehouse to the south, a keep, roofs huddled in the yard."""
    m = Model(FORT[0], FORT[1] + 6, 1.16, 0.0)
    w, d, h = 27, 21, 13
    for x0, y0, x1, y1 in ((-w, -d, w, -d), (-w, d, w, d)):
        m.block(STONE, x0, y0 - 2, x1, y1 + 2, -4, h)
        m.battlements(STONE, x0, y0 - 1.6, x1, y1 - 1.6, h, 13)
        m.battlements(STONE, x0, y0 + 1.6, x1, y1 + 1.6, h, 13)
    for x0, y0, x1, y1 in ((-w, -d, -w, d), (w, -d, w, d)):
        m.block(STONE, x0 - 2, y0, x1 + 2, y1, -4, h)
        m.battlements(STONE, x0 - 1.6, y0, x1 - 1.6, y1, h, 10)
        m.battlements(STONE, x0 + 1.6, y0, x1 + 1.6, y1, h, 10)
    m.tower(-w, -d, 5.6, 21)
    m.tower(w, -d, 5.6, 21)
    m.tower(-w, d, 5.6, 23, roof=11)
    m.tower(w, d, 5.2, 22, roof=10)
    for x in (-6.4, 6.4):
        m.tower(x, -d - 2.0, 3.7, 19)
    m.block(STONE, -5, -d - 3.4, 5, -d + 3, -2, 16.5)
    m.battlements(STONE, -4, -d - 3.0, 4, -d - 3.0, 16.5, 3)
    m.block(T.INKGLASS, -2.7, -d - 3.75, 2.7, -d - 3.2, -2, 7.2)
    m.round(T.INKGLASS, 0, -d - 3.5, 0.01, 0.01, 0, 0.1, 5)
    k = (-8.5, 5.0)                                                         # the keep
    m.block(STONE, k[0] - 8.5, k[1] - 7.5, k[0] + 8.5, k[1] + 7.5, 0, 33)
    m.block(STONE, k[0] - 9.3, k[1] - 8.3, k[0] + 9.3, k[1] + 8.3, 31.4, 33.4)
    for q in ((-8.8, -7.8, 8.8, -7.8), (-8.8, 7.8, 8.8, 7.8), (-8.8, -7.8, -8.8, 7.8), (8.8, -7.8, 8.8, 7.8)):
        m.battlements(STONE, k[0] + q[0], k[1] + q[1], k[0] + q[2], k[1] + q[3], 33.4, 5, h=2.6)
    m.round(STONE, k[0] + 8.5, k[1] + 7.5, 2.9, 2.7, 0, 38, 12)
    m.round(ROOF, k[0] + 8.5, k[1] + 7.5, 3.9, 0.01, 38, 45, 12, top=False)
    for z in (13, 20, 26.5):
        for x in (-4.2, 0.6, 5.0):
            m.block(WINDOW if (z, x) in ((20, -4.2), (26.5, 5.0), (13, 0.6), (26.5, -4.2)) else T.INKGLASS, k[0] + x - 0.55, k[1] - 7.75, k[0] + x + 0.55, k[1] - 7.4, z, z + 2.9)
    for x, y, a, b, c, e in ((13, 9, 13, 8, 6, 5), (15, -6, 11, 7, 5.4, 4.6), (-17, -9, 10, 8, 5.4, 4.6), (4, -9, 8, 6, 4.6, 4)):
        m.house(x, y, a, b, c, e)
        m.block(WINDOW, x - 0.8, y - b / 2 - 0.2, x + 0.8, y - b / 2, 1.8, 3.6)
    m.build()
    pole = G(FORT[0] + (k[0]) * 1.16, FORT[1] + 6 - k[1] * 1.16 * CT, 0)
    top = m.put((k[0], k[1], 33))
    T.tube("pole", [Vector(top), Vector(top) + Vector((0, 0, 0.17))], 0.004, T.IRON)
    banner(Vector(top) + Vector((0, 0, 0.165)), 0.105, 0.05)
    return pole


def banner(at, length, height, mat=None, wave=0.012):
    """A swallow-tailed pennant flying to the right."""
    n, v, fs = 18, [], []
    for i in range(n + 1):
        q = i / n
        x = at.x + length * q
        dip = 0.55 * height * max(0, (q - 0.7) / 0.3)
        yy = at.y + wave * math.sin(q * 7.5) * (0.3 + q)
        for z in (at.z - 0.1 * height * q, at.z - height / 2, at.z - height + 0.1 * height * q):
            v.append((x if z != at.z - height / 2 or q < 0.7 else at.x + length * 0.7 + (length * 0.3 * (q - 0.7) / 0.3) * 0.35, yy, z))
    for i in range(n):
        for k in (0, 1):
            fs.append((i * 3 + k, i * 3 + 3 + k, i * 3 + 4 + k, i * 3 + 1 + k))
    ob = mesh("flag", v, fs, mat or FLAGRED, True)
    m = ob.modifiers.new("t", "SOLIDIFY")
    m.thickness = 0.0015
    return ob


def make_props():
    """What holds the map down, on the wood around it."""
    q = lambda mx, my: (mx * U, my / CT * U)  # noqa: E731
    dag = T.make_dagger(*q(952, -12), turn=0.62, s=1.0)
    for o in dag:
        o.location.z += 0.10
    T.make_candle(*q(-128, 88), s=1.0)
    T.dial_png(f("_dial.png"))
    n0 = set(bpy.data.objects)
    T.make_compass(*q(1160, 566), 0.50, f("_dial.png"))
    T.make_quill(*q(1130, 150))
    T.make_coins(*q(-150, 560))
    T.make_candle(*q(1212, 716), s=0.86)
    return n0


def camera(cx, cy, w, h, scale, z=0.0):
    """Leaning, without perspective: what is shown is w x h map units around (cx, cy)."""
    cam = bpy.data.cameras.new("cam")
    ob = bpy.data.objects.new("cam", cam)
    scene.collection.objects.link(ob)
    cam.type, cam.ortho_scale = "ORTHO", max(w, h) * U
    aim = G(cx, cy, z)
    ob.location = aim + Vector((0, -ST, CT)) * 40
    ob.rotation_euler = (TILT, 0, 0)
    cam.clip_end = 100
    scene.camera = ob
    scene.render.resolution_x, scene.render.resolution_y = int(round(w * scale)), int(round(h * scale))
    return ob


def light(kind):
    """Day: low winter sun through the tent's mouth, from the upper left, and a cold sky. Night: the moon, and the candles."""
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    w = scene.world or bpy.data.worlds.new("w")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    def sun(direction, power, col, soft):
        l = bpy.data.lights.new("sun", "SUN")
        l.energy, l.color, l.angle = power, col, math.radians(soft)
        o = bpy.data.objects.new("sun", l)
        scene.collection.objects.link(o)
        o.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    def lamp(at, power, col, size=0.5):
        l = bpy.data.lights.new("lamp", "AREA")
        l.energy, l.color, l.size, l.shape = power, col, size, "DISK"
        o = bpy.data.objects.new("lamp", l)
        scene.collection.objects.link(o)
        o.location = at
        o.rotation_euler = (G(500, 320) - at).to_track_quat("-Z", "Y").to_euler()
    if kind == "day":
        bg.inputs[0].default_value, bg.inputs[1].default_value = (0.62, 0.74, 0.95, 1), 0.62
        sun((0.74, -0.42, -0.58), 4.4, (1.0, 0.85, 0.64), 2.4)
        lamp(G(-150, 60, 230), 26, (1.0, 0.56, 0.24), 0.9)
        scene.view_settings.exposure = 0.12
    else:
        bg.inputs[0].default_value, bg.inputs[1].default_value = (0.16, 0.24, 0.46, 1), 0.34
        sun((-0.62, -0.50, -0.62), 0.42, (0.50, 0.66, 1.0), 2.0)
        lamp(G(-150, 60, 230), 62, (1.0, 0.56, 0.24), 0.9)
        lamp(G(1240, 760, 230), 44, (1.0, 0.52, 0.22), 0.9)
        scene.view_settings.exposure = 0.55


def quality(samples):
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.samples, cy.use_denoising, cy.denoiser = samples, True, "OPENIMAGEDENOISE"
    cy.use_adaptive_sampling, cy.adaptive_threshold = True, 0.025
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 5, 3, 2
    cy.caustics_reflective = cy.caustics_refractive = False
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"


def shoot(name):
    scene.render.filepath = f(name + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name, flush=True)


quality(args.samples)
if {"day", "night", "height"} & set(what):
    x0, y0, x1, y1 = [float(v) for v in args.crop.split(",")] if args.crop else VIEW
    T.H, T.W = 9.6, 12.8
    T.make_table()
    make_sheet()
    make_woods()
    make_fort()
    make_props()
    camera((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, args.scale)
    for kind in ("day", "night"):
        if kind in what:
            light(kind)
            shoot(kind)
    if "height" in what:            # how high whatever is seen stands, as grey: the page's fog fills the valleys first
        def build(t, b, out):
            geo, sep, e = N(t, "ShaderNodeNewGeometry"), N(t, "ShaderNodeSeparateXYZ"), N(t, "ShaderNodeEmission")
            k = N(t, "ShaderNodeMath", operation="MULTIPLY")
            k.inputs[1].default_value = 1.25
            t.links.new(geo.outputs["Position"], sep.inputs[0])
            t.links.new(sep.outputs["Z"], k.inputs[0])
            t.links.new(k.outputs[0], e.inputs[0])
            t.links.new(e.outputs[0], out.inputs[0])
        scene.view_layers[0].material_override = material("height", build)
        scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure = "Raw", "None", 0
        scene.cycles.samples, scene.cycles.use_denoising = 12, False
        scene.render.resolution_percentage = int(100 * 0.5 / args.scale)
        shoot("height")


# ------------------------------------------------------------------ the small things
PAPER_Z = 0.0


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)


def catcher():
    fl = T.box("floor", -30, -30, 30, 30, -0.2, 0.0, simple("floorm", (0.5, 0.42, 0.3), rough=0.9, vary=0.0, bump=0.0), 0)
    fl.is_shadow_catcher = True


def small(name, box, scale, floor=True):
    """A picture on a clear background. box: x0, y0, x1, y1 around the thing's own place (0, 0), in map units."""
    if floor:
        catcher()
    x0, y0, x1, y1 = box
    camera((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, scale)
    light("day")
    scene.render.film_transparent = True
    shoot(name)
    with open(f(name + ".txt"), "w") as fh:
        fh.write("%.2f %.2f %.2f %.2f" % (x0, y0, x1 - x0, y1 - y0))
    clear()


def flat(mx, my):
    return 0.0


def make_marker():
    """The company, as it is moved about: a turned foot, a staff, a red swallow-tail."""
    foot = [(0, 0), (8.6, 0), (9.0, 0.8), (8.8, 2.0), (7.4, 2.8), (6.6, 3.0), (6.4, 3.8), (4.4, 4.9), (2.6, 7.0), (2.2, 9.0), (2.9, 10.2), (2.9, 11.0), (1.6, 11.8), (0, 12.0)]
    T.lathe("foot", [(r * U, z * U) for r, z in foot], CARVED, Vector((0, 0, 0)), 56)
    T.lathe("ring", [(r * U, z * U) for r, z in ((8.95, 0.9), (9.15, 1.4), (8.95, 1.9))], T.BRASS, Vector((0, 0, 0)), 56)
    T.lathe("collar", [(r * U, z * U) for r, z in ((2.3, 9.1), (3.2, 9.5), (3.2, 10.0), (2.3, 10.4))], T.BRASS, Vector((0, 0, 0)), 40)
    T.tube("staff", [Vector((0, 0, 0.11)), Vector((0.001, 0, 0.27)), Vector((0, 0, 0.43))], 0.0075, CARVED)
    T.lathe("tip", [(r * U, z * U) for r, z in ((0, 0), (1.2, 0.8), (1.5, 2.0), (0.7, 3.6), (0, 6.0))], T.BRASS, Vector((0, 0, 0.425)), 24)
    banner(Vector((0.006, 0, 0.415)), 0.27, 0.135, wave=0.022)


def make_wax(kind):
    colour = {"seal": "#7d1a13", "seal_new": "#b32616", "seal_open": "#b32616", "seal_wait": "#b9a78a"}[kind]
    T.WAX = simple(kind, srgb(colour), rough=0.30, noise_scale=3, vary=0.16, bump=0.10, coat=0.45, sss=0.10)
    T.R.seed(4)
    ob = T.make_seal(0, 0, 0.32)
    k = 0.36
    ob.scale = (k, k, k * 1.25)
    ob.location = (0, 0, 0.012)
    ob.rotation_euler = (0, 0, 0.12)
    if kind != "seal_open":
        return
    bpy.context.view_layer.update()
    for side in (1, -1):                       # broken across, the halves a little apart
        me = ob.data.copy()
        bm = bmesh.new()
        bm.from_mesh(me)
        no = Vector((0.93, 0.37, 0)) * side
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0.01, 0, 0), plane_no=no, clear_inner=True)
        cut = [e for e in bm.edges if e.is_boundary]
        low = bmesh.ops.extrude_edge_only(bm, edges=cut)["geom"]
        for v in [q for q in low if isinstance(q, bmesh.types.BMVert)]:
            v.co.z = -0.02
        for v in bm.verts:
            jag = 0.012 * noise.noise(Vector((v.co.x * 9, v.co.y * 9, 1.0)))
            v.co += no * (0.022 + jag)
        bm.to_mesh(me)
        bm.free()
        half = bpy.data.objects.new("half", me)
        scene.collection.objects.link(half)
        half.scale, half.location = ob.scale, ob.location
        half.rotation_euler = (0, 0, 0.12 + 0.07 * side)
    bpy.data.objects.remove(ob)


ICONS = {
    # a key, a sword, two links of one chain
    "trust": '<g transform="rotate(38)"><circle cx="0" cy="-92" r="46" fill="none" stroke="#fff" stroke-width="27"/><path d="M-13 -50 H13 V136 H-13z M10 62 H58 V88 H10z M10 104 H48 V130 H10z" fill="#fff"/></g>',
    "respect": '<path d="M0 -152 L21 -118 V52 H-21 V-118z M-66 50 H66 V78 H-66z M-12 78 H12 V126 H-12z" fill="#fff"/><circle cy="140" r="21" fill="#fff"/>',
    "bond": '<g fill="none" stroke="#fff" stroke-width="27"><rect x="-118" y="-46" width="140" height="92" rx="46" transform="rotate(-24)"/><rect x="-22" y="-46" width="140" height="92" rx="46" transform="rotate(-24)"/></g>',
}


def make_token(name):
    """A company token of stamped brass; the groove round it is where the page lets it glow."""
    import cairosvg
    from PIL import Image
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-256 -256 512 512"><rect x="-256" y="-256" width="512" height="512" fill="#000"/>%s</svg>' % ICONS[name]
    cairosvg.svg2png(svg.encode(), write_to=f("_icon.png"), output_width=768)
    icon = gaussian_filter(np.asarray(Image.open(f("_icon.png")).convert("L")).astype(np.float32) / 255, 3.2)
    n, seg = 150, 300
    verts, faces, mark = [], [], []
    for i in range(n + 1):
        d = i / n
        for s in range(seg):
            a = 2 * math.pi * s / seg
            x, y = d * math.cos(a), d * math.sin(a)
            hit = float(icon[int(min(767, max(0, 384 - y * 384))), int(min(767, max(0, 384 + x * 384)))]) if d < 0.76 else 0.0
            z = 0.050 + 0.030 * hit + 0.004 * noise.noise(Vector((x * 5, y * 5, 3)))
            if d > 0.75:
                rim = [(0.75, 0.050), (0.775, 0.082), (0.805, 0.082), (0.83, 0.026), (0.93, 0.026), (0.955, 0.080), (0.985, 0.076), (1.0, 0.0)]
                for (d0, z0), (d1, z1) in zip(rim, rim[1:]):
                    if d0 <= d <= d1:
                        z = z0 + (z1 - z0) * (d - d0) / (d1 - d0)
            verts.append((x * 0.5, y * 0.5, z))
            mark.append(max(hit, 1.0 if 0.76 < d < 0.82 or d > 0.945 else 0.0))
    for i in range(n):
        for s in range(seg):
            a, b = i * seg + s, i * seg + (s + 1) % seg
            faces.append((a, a + seg, b + seg, b))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    at = me.attributes.new("mark", "FLOAT", "POINT")
    at.data.foreach_set("value", mark)
    me.update()

    def build(t, b, out):
        co = T.coords(t, (1, 1, 1))
        n_ = N(t, "ShaderNodeTexNoise", i_Scale=9.0, i_Detail=6.0, i_Roughness=0.65)
        t.links.new(co.outputs[0], n_.inputs["Vector"])
        a_ = N(t, "ShaderNodeAttribute", attribute_name="mark")
        dark = ramp(t, n_.outputs[0], [(0.3, srgb("#2e2114")), (0.7, srgb("#5a4122"))])
        lite = ramp(t, n_.outputs[0], [(0.3, srgb("#b98a44")), (0.7, srgb("#e3bd74"))])
        t.links.new(T.mixcol(t, a_.outputs["Fac"], dark.outputs[0], lite.outputs[0]), b.inputs["Base Color"])
        b.inputs["Metallic"].default_value = 0.92
        t.links.new(ramp(t, a_.outputs["Fac"], [(0.0, (0.55,) * 3), (1.0, (0.30,) * 3)]).outputs[0], b.inputs["Roughness"])
    ob = T.link(me, name, material(name, build))
    ob.rotation_euler = (TILT, 0, 0)


def make_lances():
    """The Lances' camp across the south-east: ranked tents, pikes stacked by the fires."""
    g = random.Random(5)
    spots = []
    for ring, (r, n) in enumerate(((136, 9), (160, 10), (184, 9))):
        for k in range(n):
            a = math.pi * (0.03 + 0.50 * (k + 0.5 * (ring % 2)) / n)
            mx, my = math.cos(a) * r * 1.12 + g.uniform(-3, 3), math.sin(a) * r * 0.60 + g.uniform(-2, 2)
            if mx > 60 and my < 112:
                spots.append((mx, my, a))
    for k, (mx, my, a) in enumerate(spots):
        m = Model(mx, my, g.uniform(0.9, 1.1), g.uniform(-0.35, 0.35), z=0)
        if k % 7 == 3:                                                           # a round pavilion
            m.round(CANVAS, 0, 0, 7, 6.4, 0, 5.5, 14, top=False)
            m.round(CANVAS, 0, 0, 7.8, 0.05, 5.4, 14, 14, top=False)
            top = Vector(m.put((0, 0, 14)))
            T.tube("p", [top, top + Vector((0, 0, 0.05))], 0.002, T.IRON)
            banner(top + Vector((0, 0, 0.05)), 0.06, 0.028, wave=0.006)
        else:                                                                    # a ridge tent
            m_, v, fs = m._of(CANVAS if g.random() < 0.72 else CLOTH)
            i = len(v)
            v += [(-4.6, -6.2, 0), (4.6, -6.2, 0), (4.6, 6.2, 0), (-4.6, 6.2, 0), (0, -6.2, 8.2), (0, 6.2, 8.2)]
            fs += [(i, i + 4, i + 5, i + 3), (i + 1, i + 2, i + 5, i + 4), (i + 2, i + 3, i + 5)]
            m.block(T.INKGLASS, -1.2, -6.0, 1.2, -5.6, 0, 5.2)
            fs += [(i, i + 1, i + 4)]
        m.build()
        if k % 5 == 1:
            q = Model(mx + 10, my + 4, 1.0, 0, z=0)
            q.round(T.INKGLASS, 0, 0, 1.9, 1.5, 0, 0.8, 8)
            q.round(FIRE, 0, 0, 1.25, 0.05, 0.6, 4.2, 7, top=False)
            q.build()
            l = bpy.data.lights.new("fire", "POINT")
            l.energy, l.color, l.shadow_soft_size = 0.10, (1.0, 0.45, 0.14), 0.02
            o = bpy.data.objects.new("lampfire", l)
            scene.collection.objects.link(o)
            o.location = G(mx + 10, my + 4, 5)
        if k % 6 == 0:
            for d in range(5):
                b = G(mx - 9 + d * 0.7, my + 3, 0)
                T.tube("pike", [b, b + Vector((0.022 * (2 - d) * 0.5, 0, 0.17))], 0.0016, PLANK)


def make_town():
    """Grauwacke: roofs under a pit-head and one great stack."""
    g = random.Random(31)
    rows = [(-34, 14), (-22, 9), (-11, 15), (-31, 25), (-18, 23), (-6, 27), (5, 20), (-42, 21), (8, 31), (-26, 35), (-12, 37), (3, 41)]
    for mx, my in rows:
        m = Model(mx + g.uniform(-1.5, 1.5), my + g.uniform(-1, 1), g.uniform(0.85, 1.12), g.uniform(-0.22, 0.22), z=0)
        w = g.uniform(8, 11)
        m.house(0, 0, w, g.uniform(6, 7.5), g.uniform(4.2, 5.4), g.uniform(3.6, 4.8), wall=PLANK if g.random() < 0.6 else STONE)
        if g.random() < 0.7:
            m.block(WINDOW, -1.0, -3.95, 0.9, -3.6, 1.6, 3.4)
        m.block(STONE, w * 0.22, 0.6, w * 0.22 + 1.5, 2.1, 5, 11)
        m.build()
    s = Model(24, 14, 1.0, 0, z=0)
    s.house(0, 4, 19, 11, 9, 5, wall=STONE)
    s.round(STONE, 12.5, 4, 3.3, 2.2, 0, 44, 16)
    s.round(STONE, 12.5, 4, 2.9, 2.9, 42, 44.6, 16)
    s.build()
    h = Model(-2, 3, 1.0, 0, z=0)                                                # the pit-head: four legs and a wheel
    h.build()
    for x, y in ((-5, -4), (5, -4), (-5, 4), (5, 4)):
        a, b = h.put((x, y, 0)), h.put((x * 0.28, y * 0.3, 25))
        T.tube("leg", [Vector(a), Vector(b)], 0.0065, PLANK)
    for z in (8, 16):
        k = 1 - 0.72 * z / 25
        ring = [Vector(h.put((x * k, y * k, z))) for x, y in ((-5, -4), (5, -4), (5, 4), (-5, 4), (-5, -4))]
        for p, q in zip(ring, ring[1:]):
            T.tube("brace", [p, q], 0.004, PLANK)
    c = Vector(h.put((0, -1.4, 26)))
    T.tube("wheel", [c + Vector((0.048 * math.cos(k * math.pi / 8), 0, 0.048 * math.sin(k * math.pi / 8))) for k in range(16)], 0.0045, T.IRON, cyclic=True)
    for k in range(4):
        d = Vector((0.046 * math.cos(k * math.pi / 4), 0, 0.046 * math.sin(k * math.pi / 4)))
        T.tube("spoke", [c - d, c + d], 0.002, T.IRON)


def make_fold():
    """A turned-down piece of the map, held by a tin."""
    HIDE = T.paper("hide", srgb("#8d6b45"), srgb("#6f5030"), srgb("#2e1a0c"), stain=0.7, freckle=0.8)
    s = T.sheet("hide", -1.02, -0.98 / 1, 0.98, 0.86, HIDE, seed=19, ragged=0.06, lift=0.16, curl=(1.4, 0.5, 1.0, 0.7), z=0.03, thick=0.012, wave=0.05)
    s.rotation_euler = (0, 0, 0.46)
    for r0, z0, z1 in ((0.17, 0.0, 0.085), (0.178, 0.085, 0.13)):
        T.lathe("tin", [(0, z0), (r0, z0), (r0, z1 - 0.008), (r0 - 0.012, z1), (r0 - 0.04, z1 - 0.008), (0, z1 - 0.004)], T.STEEL, Vector((-0.20, 0.10, 0.055)), 56)


ONE = {
    "marker": (make_marker, (-16, -40, 66, 36), 1), "seal": (lambda: make_wax("seal"), (-17, -15, 20, 17), 1), "seal_new": (lambda: make_wax("seal_new"), (-17, -15, 20, 17), 1),
    "seal_open": (lambda: make_wax("seal_open"), (-17, -15, 20, 17), 1), "seal_wait": (lambda: make_wax("seal_wait"), (-17, -15, 20, 17), 1),
    "lances": (make_lances, (36, -30, 252, 140), 0.42), "town": (make_town, (-62, -44, 80, 62), 0.6), "fold": (make_fold, (-150, -124, 160, 140), 0.36),
    "token_trust": (lambda: make_token("trust"), (-54, -54, 54, 54), 0.42), "token_respect": (lambda: make_token("respect"), (-54, -54, 54, 54), 0.42), "token_bond": (lambda: make_token("bond"), (-54, -54, 54, 54), 0.42),
}
for name in what:
    if name in ONE:
        clear()
        make, box, k = ONE[name]
        make()
        small(name, box, args.scale * k, floor=not name.startswith("token"))
