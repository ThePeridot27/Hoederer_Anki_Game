"""Renders Dagmar's stall: the shelf and the counter under canvas, and everything that can stand on them, each on its own.

    python tools/art/stall.py OUT_DIR [--only stall,tea,...] [--samples 64] [--scale 1.25]

Needs Blender as a module (pip install bpy). Everything is modelled here and in table.py (materials and helpers); nothing is
downloaded. One scene unit is 100 px of the page's 1280 x 620. The camera is orthographic and looks 20 degrees down, so a
thing looks the same wherever the page puts it: its picture is placed by the point where it stands. tools/art/pack.py --stall
crops the pictures and writes where each belongs.
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import table as T  # noqa: E402
from mathutils import Matrix  # noqa: E402
from table import (BRASS, CORD, FLAME, HERB, INKGLASS, IRON, LEATHER, PAGE, PARCH, PARCH2, STEEL, WAX,  # noqa: E402
                   Vector, bmesh, bpy, box, lathe, link, scene, sheet, simple, srgb, tube, wood)

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--only", default="")
ap.add_argument("--samples", type=int, default=64)
ap.add_argument("--scale", type=float, default=1.25)
args = ap.parse_args()
only = [s for s in args.only.split(",") if s]
os.makedirs(args.out, exist_ok=True)

TILT = math.radians(20)
R = random.Random(7)
VIEW = (-4.4, -1.7, 21.6, 9.6)  # the whole picture: its corner and size in page units, wider than the page
SHELF = (1.9, 2.1)   # where things stand: depth and height of the shelf...
COUNTER = (0.75, 0.0)  # ...and of the counter
COUNTER_Y = 5.02  # the page's y (in units) of the line things stand on at the counter

# table.py's boards lie flat; here most of them stand, so the grain has to run along them on every side
_flat = T.coords
T.coords = lambda t, scale, *a, **k: _flat(t, (scale[0], scale[1], scale[1]) if scale[1] > 3 else scale, *a, **k)
OAK = wood("oak2", srgb("#1c110a"), srgb("#3c2516"), srgb("#5d3d26"))
WALNUT = wood("walnut2", srgb("#2a170d"), srgb("#5a351e"), srgb("#8f5c38"), scale=2.6, rough=0.42)
LINEN = simple("linen", srgb("#a08c68"), rough=0.95, noise_scale=26, vary=0.22, bump=0.35)
CANVAS = simple("canvas", srgb("#3d3022"), rough=0.95, noise_scale=14, vary=0.20, bump=0.25)
STONE = simple("stone", srgb("#77746c"), rough=0.85, noise_scale=9, vary=0.25, bump=0.4)
PINE = wood("pine", srgb("#4a3019"), srgb("#8a6236"), srgb("#b98d55"), scale=2.0, rough=0.55)
T.coords = _flat
RED = simple("red", srgb("#6e130c"), rough=0.6, noise_scale=20, vary=0.22, bump=0.12)
SILK = simple("silk", srgb("#86150e"), rough=0.28, noise_scale=8, vary=0.14, bump=0.03, coat=0.3)
LEAD = simple("lead", srgb("#6f7276"), rough=0.6, metal=0.8, noise_scale=12, vary=0.25, bump=0.3)
HORN = simple("horn", srgb("#a97f4a"), rough=0.35, noise_scale=3, vary=0.4, bump=0.05, coat=0.4)
BONE = simple("bone", srgb("#d9c9a4"), rough=0.4, noise_scale=6, vary=0.15, bump=0.08, coat=0.2)
WOOL = simple("wool", srgb("#6d6458"), rough=1.0, noise_scale=40, vary=0.3, bump=0.7)
WOOL2 = simple("wool2", srgb("#7a3a2c"), rough=1.0, noise_scale=40, vary=0.3, bump=0.7)
ROPE = simple("rope", srgb("#8a6d40"), rough=0.9, noise_scale=50, vary=0.35, bump=0.6)
TAR = simple("tar", srgb("#2c2a27"), rough=0.6, noise_scale=8, vary=0.3, bump=0.4)
CHAR = simple("charcoal", srgb("#1b1816"), rough=0.9, noise_scale=20, vary=0.2, bump=0.2)
SAND = simple("sand", srgb("#c99848"), rough=0.9, noise_scale=30, vary=0.2)


def clear(name, col, ior=1.3):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Transmission Weight"].default_value, b.inputs["IOR"].default_value = 0.03, 0.95, ior
    b.inputs["Base Color"].default_value = (*col, 1)
    return m


def pane(name):
    """Thin glass: what is behind it shows, and only the lights lie on it."""
    m = clear(name, (0.9, 0.95, 0.92))
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value, b.inputs["Alpha"].default_value, b.inputs["Coat Weight"].default_value = 0.0, 0.14, 1.0
    return m


GLASS, BLUE = pane("glass"), clear("blueglass", (0.03, 0.12, 0.42), 1.45)


# ------------------------------------------------------------------ geometry: x right, y away from the reader, z up
def V(x, y, z):
    return Vector((x, y, z))


def bx(x0, x1, y0, y1, z0, z1, mat, bevel=0.025):
    return box("b", x0, -y1, x1, -y0, z0, z1, mat, bevel)


def turn(objs, at=(0, 0, 0), rot=(0, 0, 0), scale=1.0, pivot=(0, 0, 0)):
    """Move, turn (degrees) and size some things as one."""
    root = bpy.data.objects.new("root", None)
    scene.collection.objects.link(root)
    tops = []
    for o in objs:  # what was turned before keeps its own turn inside this one
        while o.parent:
            o = o.parent
        if o not in tops:
            tops.append(o)
    for o in tops:
        o.location = o.location - Vector(pivot)
        o.parent = root
    root.location, root.rotation_euler, root.scale = Vector(at), tuple(math.radians(a) for a in rot), (scale,) * 3
    return objs


def ring(r, at, mat, wide=0.02, tilt=(0, 0, 0), n=24, sy=1.0):
    return tube("ring", [V(*at) + (V(r * math.cos(a), r * math.sin(a) * sy, 0) if not any(tilt) else rot3(V(r * math.cos(a), r * math.sin(a) * sy, 0), tilt))
                         for a in [2 * math.pi * k / n for k in range(n)]], wide, mat, cyclic=True)


def rot3(v, deg):
    from mathutils import Euler
    v = v.copy()
    v.rotate(Euler([math.radians(a) for a in deg]))
    return v


def pleated(profile, mat, at=(0, 0, 0), n=11, amp=0.09, seg=132, scale=1.0, squash=1.0):
    """A lathe of cloth: folds that deepen where the profile's third number says."""
    verts, faces = [], []
    for r, h, fold in profile:
        for s in range(seg):
            a = 2 * math.pi * s / seg
            k = r * (1 + amp * fold * (math.sin(a * n) + 0.5 * math.sin(a * (n * 2 + 1) + h * 5)))
            verts.append((k * math.cos(a), k * math.sin(a) * squash, h + 0.02 * fold * math.sin(a * 3)))
    for i in range(len(profile) - 1):
        for s in range(seg):
            a, b = i * seg + s, i * seg + (s + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    me = bpy.data.meshes.new("cloth")
    me.from_pydata(verts, [], faces)
    me.update()
    ob = link(me, "cloth", mat)
    ob.location, ob.scale = V(*at), (scale,) * 3
    return ob


def ball(at, size, mat, rot=(0, 0, 0), rough=0.0, seed=0, sub=4):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    for v in bm.verts:
        if rough:
            v.co *= 1 + rough * (T.noise.noise(v.co * 1.6 + Vector((seed, 0, 0))) + 0.5 * T.noise.noise(v.co * 4 + Vector((seed, 3, 0))))
    me = bpy.data.meshes.new("ball")
    bm.to_mesh(me)
    bm.free()
    ob = link(me, "ball", mat)
    ob.location, ob.scale, ob.rotation_euler = V(*at), size, tuple(math.radians(a) for a in rot)
    return ob


def melt(objs, mat, voxel=0.028, smooth=14):
    """Several solids become one smooth body."""
    bpy.context.view_layer.update()
    bm = bmesh.new()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        bm.from_mesh(me)
        bpy.data.objects.remove(o)
    me = bpy.data.meshes.new("body")
    bm.to_mesh(me)
    bm.free()
    ob = link(me, "body", mat)
    a = ob.modifiers.new("r", "REMESH")
    a.mode, a.voxel_size, a.use_smooth_shade = "VOXEL", voxel, True
    b = ob.modifiers.new("s", "SMOOTH")
    b.factor, b.iterations = 0.5, smooth
    return ob


def strip(pts, wide, mat, thick=0.008, up=(0, 0, 1)):
    """A ribbon along a path, lying across `up`."""
    verts, faces = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = d.cross(Vector(up)).normalized() * wide / 2
        verts += [p - side, p + side]
    for i in range(len(pts) - 1):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    me = bpy.data.meshes.new("strip")
    me.from_pydata(verts, [], faces)
    me.update()
    ob = link(me, "strip", mat)
    m = ob.modifiers.new("t", "SOLIDIFY")
    m.thickness = thick
    s = ob.modifiers.new("u", "SUBSURF")
    s.levels = s.render_levels = 2
    return ob


def slab(w, h, mat, tilt, thick=0.03, at=(0, 0, 0), **kw):
    """A sheet that stands leaning back: modelled flat, then raised. Returns its things for turn()."""
    return sheet("leaf", -w / 2, -h, w / 2, 0, mat, thick=thick, **kw)


# ------------------------------------------------------------------ provisions
def tea():
    bag = pleated([(0.02, 0.0, 0), (0.40, 0.01, 0.1), (0.52, 0.14, 0.2), (0.53, 0.32, 0.4), (0.42, 0.52, 0.8), (0.22, 0.68, 1.3), (0.10, 0.76, 1.2), (0.09, 0.80, 1.0),
                   (0.15, 0.90, 1.6), (0.27, 1.03, 2.0), (0.34, 1.10, 2.2)], LINEN, (-0.18, 0.1, 0), n=9, amp=0.10)
    cup = [lathe("cup", [(0.0, 0.0), (0.17, 0.0), (0.18, 0.02), (0.20, 0.36), (0.215, 0.37), (0.20, 0.385), (0.185, 0.36), (0.165, 0.05), (0.0, 0.05)], IRON, V(0.58, -0.22, 0), 48),
           tube("ear", [V(0.76, -0.24, 0.30), V(0.90, -0.26, 0.29), V(0.92, -0.26, 0.16), V(0.77, -0.24, 0.10)], 0.018, IRON),
           lathe("tea", [(0.18, 0.27), (0.0, 0.27)], simple("tea", srgb("#5a2c10"), rough=0.1, bump=0.0, coat=1.0), V(0.58, -0.22, 0), 32)]
    cord = tube("cord", [V(-0.18 + 0.115 * math.cos(a), 0.1 + 0.115 * math.sin(a), 0.77 + 0.012 * a / 6) for a in [k * 0.6 for k in range(24)]] + [V(-0.10, -0.06, 0.66), V(-0.12, -0.20, 0.50)], 0.016, CORD)
    return [bag, cord] + cup


def candle():
    out = [lathe("dish", [(0.0, 0.02), (0.40, 0.02), (0.46, 0.08), (0.48, 0.08), (0.42, 0.0), (0.0, 0.0)], IRON, V(0, 0, 0), 64),
           lathe("cup", [(0.19, 0.02), (0.20, 0.16), (0.185, 0.17), (0.17, 0.05)], IRON, V(0, 0, 0), 48),
           tube("ear", [V(0.42, -0.1, 0.06), V(0.62, -0.16, 0.12), V(0.66, -0.17, 0.26), V(0.52, -0.13, 0.28), V(0.44, -0.11, 0.10)], 0.024, IRON),
           lathe("wax", [(0.0, 0.04), (0.155, 0.04), (0.155, 1.22), (0.13, 1.27), (0.07, 1.25), (0.0, 1.24)], simple("beeswax", srgb("#d6a24a"), rough=0.4, noise_scale=3, vary=0.1, bump=0.06, sss=0.3), V(0, 0, 0), 56),
           tube("wick", [V(0, 0, 1.22), V(0.0, 0, 1.33), V(0.03, 0, 1.40)], 0.014, CHAR)]
    for k in range(5):
        z = 0.30 + k * 0.205
        out.append(lathe("mark", [(0.1555, z), (0.160, z + 0.008), (0.160, z + 0.028), (0.1555, z + 0.036)], RED, V(0, 0, 0), 56))
    return out


def sledge():
    out = []
    for y in (-0.34, 0.34):
        out.append(tube("runner", [V(-0.95, y, 0.045), V(-0.3, y, 0.04), V(0.5, y, 0.04), V(0.86, y, 0.06), V(1.02, y, 0.24), V(0.98, y, 0.44)], 0.042, PINE))
        for x in (-0.65, 0.0, 0.6):
            out.append(tube("post", [V(x, y, 0.05), V(x, y * 0.97, 0.18), V(x, y * 0.94, 0.30)], 0.036, PINE))
        out.append(tube("rail", [V(-0.92, y * 0.94, 0.31), V(0.1, y * 0.94, 0.31), V(0.78, y * 0.94, 0.32), V(0.98, y, 0.44)], 0.034, PINE))
    for k in range(7):
        out.append(bx(-0.86 + k * 0.255, -0.86 + k * 0.255 + 0.18, -0.36, 0.36, 0.325, 0.365, PINE, 0.012))
    out.append(tube("bar", [V(0.98, -0.40, 0.44), V(0.98, 0.0, 0.44), V(0.98, 0.40, 0.44)], 0.032, PINE))
    out.append(ball((-0.28, 0.02, 0.62), (0.46, 0.30, 0.27), CANVAS, rough=0.12, seed=3))
    out.append(ball((0.34, 0.0, 0.54), (0.24, 0.24, 0.19), LINEN, rough=0.12, seed=8))
    for x in (-0.48, -0.10):
        out.append(tube("tie", [V(x, 0.36 * math.cos(a), 0.36 + 0.55 * math.sin(a)) for a in [math.pi * k / 10 for k in range(11)]], 0.016, ROPE))
    out.append(tube("pull", [V(1.0, -0.30, 0.44), V(1.12, -0.42, 0.20), V(0.98, -0.60, 0.02), V(0.60, -0.66, 0.02), V(0.42, -0.56, 0.02), V(0.62, -0.50, 0.02)], 0.018, ROPE))
    return turn(out, rot=(0, 0, 14), scale=0.92)


def shield():
    r = 0.72
    out = [lathe("wood", [(0, -0.03), (r, -0.03), (r, 0.03), (r * 0.6, 0.075), (0, 0.10)], WALNUT, V(0, 0, 0), 96), ring(r, (0, 0, 0), IRON, 0.042, n=36),
           lathe("boss", [(0.27, 0.07), (0.26, 0.10), (0.19, 0.12), (0.17, 0.19), (0.10, 0.25), (0, 0.27)], IRON, V(0, 0, 0), 56)]
    band = [(0.33, 0.081), (0.35, 0.087), (0.47, 0.079), (0.49, 0.068)]
    out.append(lathe("paint", band, RED, V(0, 0, 0), 96))
    for k in range(10):
        a = 2 * math.pi * k / 10
        out.append(lathe("stud", [(0.035, 0), (0.03, 0.018), (0, 0.028)], BRASS, V(0.61 * math.cos(a), 0.61 * math.sin(a), 0.052), 16))
    for k in range(2):  # what it has already stopped
        a = 0.7 + k * 0.5
        out.append(tube("cut", [V(0.30 + 0.1 * k, 0.12 + 0.2 * k, 0.082), V(0.42 + 0.1 * k, 0.24 + 0.16 * k, 0.074)], 0.010, CHAR))
    turn(out, at=(0, 0.10, r * math.sin(math.radians(72)) + 0.02), rot=(72, 0, -10))
    return out


def order():
    leaf = sheet("order", -0.62, -0.44, 0.62, 0.44, PARCH2, seed=5, ragged=0.012, lift=0.03, z=0.02, thick=0.03)
    folds = [sheet("flap", -0.60, -0.42, 0.60, 0.10, PARCH2, seed=9, ragged=0.01, lift=0.02, z=0.045, thick=0.012), T.make_seal(0.0, 0.08, 0.20), strip([V(-0.60, 0.02, 0.066), V(0, 0.0, 0.07), V(0.60, 0.02, 0.066)], 0.05, SILK)]
    folds[1].location.z = 0.075
    back = [bx(-0.10, 0.10, 0.30, 0.36, 0, 0.5, WALNUT)]
    turn([leaf] + folds, at=(0, 0.05, 0.47), rot=(64, 0, -7))
    return [leaf] + folds + back


def letter():
    leaf = [sheet("page", -0.46, -0.60, 0.46, 0.60, PAGE, seed=13, ragged=0.012, lift=0.05, z=0.02, thick=0.012), sheet("page2", -0.44, -0.62, 0.48, 0.56, PAGE, seed=14, ragged=0.012, lift=0.03, z=0.0, thick=0.012)]
    pencil = [tube("pencil", [V(-0.30, -0.42, 0.10), V(0.0, -0.1, 0.10), V(0.34, 0.26, 0.10)], 0.036, RED), tube("tip", [V(-0.30, -0.42, 0.10), V(-0.34, -0.463, 0.10), V(-0.385, -0.51, 0.10)], 0.034, PINE, taper=[1, 0.55, 0.12]),
              tube("end", [V(0.34, 0.26, 0.10), V(0.37, 0.292, 0.10), V(0.40, 0.324, 0.10)], 0.038, BRASS)]
    turn(leaf + pencil, at=(0, 0, 0.42), rot=(42, 0, 10))
    return leaf + pencil + [bx(-0.12, 0.12, 0.30, 0.42, 0, 0.62, WALNUT)]


# ------------------------------------------------------------------ tools
def board():
    out = [bx(-0.62, 0.62, -0.72, 0.72, -0.03, 0.03, WALNUT), sheet("copy", -0.50, -0.52, 0.50, 0.62, PAGE, seed=21, ragged=0.012, lift=0.05, z=0.035, thick=0.01, curl=(0, 0, 1, 0.6)),
           bx(-0.24, 0.24, 0.52, 0.66, 0.03, 0.09, BRASS, 0.02)]
    for k in range(7):
        y = 0.34 - k * 0.125
        n = 0.30 if k % 3 == 2 else 0.40
        out.append(tube("line", [V(-0.40 + 0.8 * n / 0.40 * q / 9, y + 0.012 * math.sin(q * 2.1 + k), 0.058) for q in range(10)], 0.0085, CHAR))
        if k in (1, 4):
            out.append(tube("strike", [V(-0.42, y - 0.01, 0.066), V(0.0, y + 0.015, 0.068), V(0.40, y + 0.03, 0.066)], 0.011, RED))
    turn(out, at=(0, 0.12, 0.70), rot=(70, 0, 8))
    return out + [bx(-0.09, 0.09, 0.42, 0.50, 0, 0.8, WALNUT), tube("coal", [V(0.50, -0.34, 0.04), V(0.62, -0.40, 0.04), V(0.78, -0.46, 0.04)], 0.036, CHAR)]


def pins():
    out = [bx(-0.62, 0.62, -0.42, 0.42, 0, 0.05, WALNUT)]
    for a in ((-0.62, 0.62, -0.42, -0.36), (-0.62, 0.62, 0.36, 0.42), (-0.62, -0.56, -0.36, 0.36), (0.56, 0.62, -0.36, 0.36)):
        out.append(bx(*a, 0.0, 0.34, WALNUT, 0.012))
    out.append(ball((0, 0, 0.27), (0.54, 0.35, 0.19), RED, rough=0.05, seed=4))
    lid = [bx(-0.62, 0.62, 0, 0.84, 0, 0.05, WALNUT), bx(-0.62, 0.62, 0, 0.05, 0.0, 0.10, WALNUT, 0.01)]
    turn(lid, at=(0, 0.42, 0.34), rot=(74, 0, 0))
    out += lid
    rr = random.Random(5)
    for k in range(24):
        a, d = rr.uniform(0, 6.28), rr.uniform(0.05, 1) ** 0.6
        x, y = 0.46 * d * math.cos(a), 0.28 * d * math.sin(a)
        z = 0.27 + 0.18 * math.sqrt(max(0, 1 - (x / 0.54) ** 2 - (y / 0.35) ** 2))
        lx, ly, h = rr.uniform(-0.09, 0.09), rr.uniform(-0.09, 0.05), rr.uniform(0.16, 0.30)
        out.append(tube("pin", [V(x, y, z - 0.03), V(x + lx / 2, y + ly / 2, z + h / 2), V(x + lx, y + ly, z + h)], 0.0085, STEEL))
        out.append(ball((x + lx, y + ly, z + h), (0.03, 0.03, 0.03), (BRASS, STEEL, BONE, INKGLASS)[k % 4], sub=2))
    return turn(out, rot=(0, 0, 10))


def index():
    out = [bx(-0.66, 0.66, -0.34, 0.50, 0, 0.06, WALNUT), bx(-0.66, 0.66, -0.34, 0.50, 1.14, 1.20, WALNUT), bx(-0.66, -0.60, -0.34, 0.50, 0.06, 1.14, WALNUT), bx(0.60, 0.66, -0.34, 0.50, 0.06, 1.14, WALNUT),
           bx(-0.6, 0.6, 0.44, 0.50, 0.06, 1.14, WALNUT), bx(-0.6, 0.6, -0.34, 0.44, 0.575, 0.625, WALNUT)]
    def drawer(z, pull):
        y = -0.36 - pull
        out.extend([bx(-0.585, 0.585, y, y + 0.06, z, z + 0.49, WALNUT, 0.018), bx(-0.55, -0.51, y + 0.05, 0.40, z + 0.02, z + 0.36, OAK, 0.008), bx(0.51, 0.55, y + 0.05, 0.40, z + 0.02, z + 0.36, OAK, 0.008),
                    bx(-0.20, 0.20, y - 0.012, y + 0.01, z + 0.26, z + 0.42, PAGE, 0.004), tube("pull", [V(-0.10, y, z + 0.14), V(-0.09, y - 0.09, z + 0.11), V(0.09, y - 0.09, z + 0.11), V(0.10, y, z + 0.14)], 0.02, BRASS)])
        for k in range(int(pull * 34)):
            yy = y + 0.10 + k * 0.03
            c = bx(-0.49, 0.49, yy, yy + 0.008, z + 0.04, z + 0.40 + 0.03 * math.sin(k * 1.7), (PAGE, PARCH2, PARCH)[k % 3], 0.002)
            out.append(c)
            if k % 4 == 1:
                q = -0.36 + 0.22 * ((k // 4) % 4)
                out.append(bx(q, q + 0.18, yy, yy + 0.01, z + 0.38, z + 0.50, RED if k % 8 == 1 else PARCH2, 0.003))
    drawer(0.07, 0.0)
    drawer(0.635, 0.36)
    return turn(out, rot=(0, 0, -16), scale=0.98)


def slips():
    out = [lathe("tin", [(0.0, 0.0), (0.42, 0.0), (0.43, 0.02), (0.43, 0.60), (0.445, 0.61), (0.43, 0.625), (0.415, 0.60), (0.41, 0.05), (0.0, 0.05)], LEAD, V(-0.08, 0.05, 0), 72),
           lathe("band", [(0.431, 0.17), (0.437, 0.18), (0.437, 0.44), (0.431, 0.45)], RED, V(-0.08, 0.05, 0), 72)]
    lid = lathe("lid", [(0.0, 0.0), (0.45, 0.0), (0.455, 0.02), (0.455, 0.12), (0.44, 0.12), (0.43, 0.02), (0.0, 0.02)], LEAD, V(0, 0, 0), 72)
    out += turn([lid], at=(0.56, -0.20, 0.24), rot=(-62, 22, 0))
    rr = random.Random(9)
    for k in range(15):
        h = rr.uniform(0.30, 0.62)
        p = [bx(-0.075, 0.075, -0.004, 0.004, 0, 0.42 + h, (PAGE, PARCH2, PARCH)[k % 3], 0.002)]
        a, d = rr.uniform(0, 6.28), rr.uniform(0, 0.24)
        out += turn(p, at=(-0.08 + d * math.cos(a), 0.05 + d * math.sin(a), 0.08), rot=(rr.uniform(-12, 10), rr.uniform(-15, 15), rr.uniform(-50, 50)))
    return out


def almanac():
    w, h = 0.98, 1.32
    out = [bx(-w / 2, w / 2, -0.115, -0.085, 0, h, LEATHER, 0.012), bx(-w / 2, w / 2, 0.085, 0.115, 0, h, LEATHER, 0.012), bx(-w / 2 - 0.02, -w / 2 + 0.03, -0.11, 0.11, 0, h, LEATHER, 0.02), bx(-w / 2 + 0.03, w / 2 - 0.04, -0.085, 0.085, 0.03, h - 0.03, PAGE, 0.006)]
    sun = lathe("sun", [(0, 0.02), (0.13, 0.018), (0.15, 0)], BRASS, V(0.02, -0.115, 0.82), 48, tilt=(math.pi / 2, 0, 0))
    out.append(sun)
    for k in range(16):
        a, L = 2 * math.pi * k / 16, 0.32 if k % 2 == 0 else 0.25
        out.append(tube("ray", [V(0.02 + q * math.cos(a), -0.122, 0.82 + q * math.sin(a)) for q in (0.18, 0.22, L)], 0.013, BRASS, taper=[1, 0.8, 0.3]))
    for k in range(5):  # the moon, growing and going
        out.append(lathe("moon", [(0, 0.012), (0.042 - 0.012 * abs(k - 2), 0.012), (0.05 - 0.012 * abs(k - 2), 0)], BRASS, V(-0.30 + k * 0.16, -0.115, 0.27), 24, tilt=(math.pi / 2, 0, 0)))
    for x, z in ((w / 2, 0), (w / 2, h), (-w / 2 + 0.05, 0), (-w / 2 + 0.05, h)):
        s = 1 if z == 0 else -1
        out.append(bx(min(x, x - 0.14 if x > 0 else x + 0.14), max(x, x - 0.14 if x > 0 else x + 0.14), -0.124, -0.10, min(z, z + s * 0.14), max(z, z + s * 0.14), BRASS, 0.008))
    out.append(strip([V(0.16, 0, h - 0.05), V(0.18, -0.05, h + 0.05), V(0.20, -0.14, h - 0.02), V(0.19, -0.135, h - 0.30)], 0.05, SILK, up=(0, 1, 0.3)))
    return turn(out, at=(0, 0.02, 0.01), rot=(-9, 0, 15))


def pot():
    prof = [(0, 0.16), (0.24, 0.17), (0.44, 0.26), (0.54, 0.44), (0.53, 0.64), (0.45, 0.80), (0.42, 0.86), (0.48, 0.91), (0.47, 0.94), (0.40, 0.92)]
    out = [lathe("pot", prof, IRON, V(0, 0, 0), 80), lathe("lid", [(0.45, 0.93), (0.44, 0.96), (0.30, 1.03), (0.08, 1.07), (0, 1.07)], IRON, V(0, 0, 0), 72), lathe("knob", [(0.03, 1.06), (0.03, 1.10), (0.07, 1.14), (0.05, 1.19), (0, 1.20)], WALNUT, V(0, 0, 0), 28)]
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        out.append(tube("foot", [V(0.30 * math.cos(a), 0.30 * math.sin(a), 0.24), V(0.40 * math.cos(a), 0.40 * math.sin(a), 0.10), V(0.44 * math.cos(a), 0.44 * math.sin(a), 0.0)], 0.05, IRON, taper=[1.2, 1, 0.8]))
    for s in (-1, 1):
        out.append(tube("ear", [V(s * 0.42, 0, 0.84), V(s * 0.56, 0, 0.88), V(s * 0.56, 0, 0.76), V(s * 0.50, 0, 0.72)], 0.03, IRON))
    out.append(tube("bail", [V(0.55 * math.cos(a), -0.30 * math.sin(a) - 0.04, 0.84 - 0.34 * math.sin(a)) for a in [math.pi * k / 10 for k in range(11)]], 0.022, IRON))
    return out


def baskets():
    out = []
    for x in (-0.60, 0.60):
        for k in range(10):
            z, r = 0.03 + k * 0.058, 0.30 + 0.10 * math.sin(k / 9 * 1.7)
            n = 30
            out.append(tube("weave", [V(x + (r + 0.018 * (1 if (q + k) % 2 else -1)) * math.cos(2 * math.pi * q / n), (r + 0.018 * (1 if (q + k) % 2 else -1)) * math.sin(2 * math.pi * q / n), z) for q in range(n)], 0.03, (PINE, HORN)[k % 2], cyclic=True))
        out.append(lathe("in", [(0, 0.02), (0.29, 0.02), (0.37, 0.50)], OAK, V(x, 0, 0), 40))
        out.append(ring(0.40, (x, 0, 0.60), PINE, 0.036, n=30))
        for s in (-1, 1):
            out.append(tube("rope", [V(x + 0.38 * s, 0, 0.60), V(x + 0.20 * s, 0.03, 1.00), V(x, 0.06, 1.34)], 0.015, ROPE))
    for k in range(4):
        out.append(ball((-0.60 + 0.14 * math.cos(k * 1.7), 0.13 * math.sin(k * 1.7), 0.56), (0.17, 0.15, 0.13), (LINEN, WOOL2, LINEN, CANVAS)[k], rough=0.1, seed=k))
    for k in range(5):
        b = [bx(-0.16, 0.16, -0.05, 0.05, 0, 0.42, (LEATHER, RED, LEATHER, TAR, PARCH)[k], 0.01), bx(-0.145, 0.15, -0.038, 0.038, 0.012, 0.425, PAGE, 0.004)]
        out += turn(b, at=(0.60 + (k - 2) * 0.115, 0.02 * (k % 2), 0.30), rot=(4 - 3 * k, 5 - 2 * k, 82 + 4 * k))
    out.append(tube("yoke", [V(-1.02, 0.06, 1.34), V(-0.62, 0.06, 1.42), V(-0.2, 0.06, 1.52), V(0.2, 0.06, 1.52), V(0.62, 0.06, 1.42), V(1.02, 0.06, 1.34)], 0.055, PINE, taper=[0.7, 0.9, 1.25, 1.25, 0.9, 0.7]))
    return turn(out, scale=0.84)


def whetstone():
    out = [bx(-0.80, 0.80, -0.30, 0.30, 0, 0.13, WALNUT), bx(-0.68, 0.68, -0.21, 0.21, 0.10, 0.36, STONE, 0.045)]
    pts = [V(-0.02, 0, 0), V(0.40, 0, 0), V(0.66, 0, 0.0), V(0.80, 0, 0.04)]
    me = bpy.data.meshes.new("blade")
    vs, fs = [], []
    for i in range(13):
        t = i / 12
        x, top, low = 0.86 * t, 0.10 * (1 - 0.15 * t) - 0.10 * max(0, t - 0.7) / 0.3, -0.10 * (1 - max(0, (t - 0.55) / 0.45) ** 2)
        vs += [(x, -0.012, top), (x, 0.012, top), (x, 0, low)]
    for i in range(12):
        a = i * 3
        fs += [(a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2), (a + 2, a + 5, a + 3, a)]
    me.from_pydata(vs, [], fs)
    me.update()
    knife = [link(me, "blade", STEEL, smooth=False), tube("grip", [V(-0.02, 0, 0), V(-0.25, 0, 0.01), V(-0.52, 0, -0.03)], 0.062, LEATHER, taper=[0.9, 1.0, 1.15]), lathe("ferrule", [(0.0, 0), (0.07, 0), (0.07, 0.07), (0, 0.07)], BRASS, V(-0.05, 0, 0), 28, tilt=(0, math.pi / 2, 0))]
    turn(knife, at=(0.02, -0.03, 0.44), rot=(76, 6, 12))
    return out + knife


def satchel():
    body = melt([ball((0, 0.05, 0.42), (0.68, 0.27, 0.44), LEATHER), bx(-0.62, 0.62, -0.17, 0.27, 0.03, 0.72, LEATHER, 0.10)], LEATHER, 0.03, 16)
    flap = [V(-0.0, 0.18, 0.86), V(0, 0.0, 0.90), V(0, -0.17, 0.84), V(0, -0.255, 0.66), V(0, -0.275, 0.44), V(0, -0.27, 0.34)]
    out = [body, strip(flap, 1.24, LEATHER, thick=0.035, up=(0, -0.6, 1))]
    for x in (-0.34, 0.34):
        out.append(strip([p + V(x, -0.022, 0.012) for p in flap[2:]] + [V(x, -0.285, 0.22)], 0.10, simple("strap", srgb("#2e150c"), rough=0.5, noise_scale=16, bump=0.2), thick=0.022, up=(0, -0.6, 1)))
        out.append(tube("buckle", [V(x - 0.085, -0.305, 0.36), V(x + 0.085, -0.305, 0.36), V(x + 0.085, -0.305, 0.50), V(x - 0.085, -0.305, 0.50)], 0.016, BRASS, cyclic=True))
    out.append(tube("strap", [V(-0.66, 0.10, 0.62), V(-0.78, 0.14, 1.0), V(-0.42, 0.20, 1.40), V(0.20, 0.22, 1.44), V(0.70, 0.18, 1.14), V(0.70, 0.12, 0.62)], 0.032, LEATHER))
    return turn(out, rot=(0, 0, 8))


def boots():
    out = []
    for n, (x, y, a) in enumerate(((-0.42, 0.16, -8), (0.22, -0.16, 10))):
        leather = simple("bootleather", srgb("#3c2113" if n else "#432616"), rough=0.5, noise_scale=12, vary=0.35, bump=0.3)
        body = melt([lathe("shaft", [(0, 0.10), (0.20, 0.10), (0.205, 0.50), (0.235, 1.02), (0, 1.02)], leather, V(0, 0, 0), 40), ball((0.24, 0, 0.20), (0.38, 0.185, 0.16), leather), ball((0.44, 0, 0.17), (0.21, 0.18, 0.125), leather), ball((0.0, 0, 0.22), (0.23, 0.19, 0.18), leather)], leather, 0.026, 12)
        one = [body, melt([lathe("s", [(0, 0), (0.205, 0), (0.205, 0.07), (0, 0.07)], TAR, V(0.44, 0, 0), 40), lathe("s", [(0, 0), (0.185, 0), (0.185, 0.07), (0, 0.07)], TAR, V(-0.04, 0, 0), 40), bx(-0.04, 0.44, -0.165, 0.165, 0, 0.07, TAR, 0.01)], TAR, 0.018, 3)]
        for k in range(3):
            one.append(ring(0.235 + 0.012 * k, (0, 0, 1.00 + 0.045 * k), WOOL, 0.055, n=20))
        for k in range(5):
            z = 0.40 + 0.115 * k
            one.append(tube("lace", [V(0.17 + 0.012 * k, -0.10, z), V(0.225 + 0.004 * k, 0.0, z + 0.05), V(0.17 + 0.012 * k, 0.10, z + 0.10)], 0.012, ROPE))
            one.append(tube("lace", [V(0.17 + 0.012 * k, 0.10, z), V(0.225 + 0.004 * k, 0.0, z + 0.05), V(0.17 + 0.012 * k, -0.10, z + 0.10)], 0.012, ROPE))
        turn(one, at=(x, y, 0), rot=(0, 0, a), scale=1.02)
        out += one
    return out


# ------------------------------------------------------------------ comforts
def ribbon():
    out = [lathe("spool", [(0, 0), (0.36, 0), (0.37, 0.03), (0.36, 0.08), (0.15, 0.10), (0.15, 0.62), (0.36, 0.64), (0.37, 0.69), (0.36, 0.72), (0, 0.72)], PINE, V(-0.18, 0.1, 0), 64),
           lathe("wound", [(0.15, 0.11), (0.30, 0.12), (0.315, 0.2), (0.32, 0.5), (0.30, 0.60), (0.15, 0.61)], SILK, V(-0.18, 0.1, 0), 72)]
    path = [V(0.10, -0.02, 0.36), V(0.22, -0.20, 0.34), V(0.30, -0.34, 0.20), V(0.40, -0.42, 0.13), V(0.56, -0.40, 0.17), V(0.70, -0.30, 0.13), V(0.80, -0.36, 0.13), V(0.92, -0.48, 0.13)]
    fine = []
    for i in range(len(path) - 1):
        for q in range(5):
            fine.append(path[i].lerp(path[i + 1], q / 5))
    out.append(strip(fine, 0.24, SILK, thick=0.01, up=(0.25, 1, 0.2)))
    return out


def herbs():
    out, rr = [], random.Random(12)
    for k in range(30):
        a, lean_ = rr.uniform(0, 6.28), rr.uniform(0.02, 0.44)
        L = rr.uniform(0.85, 1.2)
        end = V(lean_ * math.cos(a), lean_ * math.sin(a) * 0.6 + 0.05, 0.42 + L * 0.85)
        out.append(tube("stem", [V(-0.12 * math.cos(a), -0.10 * math.sin(a), 0.0), V(0, 0, 0.36), V(0.0, 0, 0.42).lerp(end, 0.5) + V(0, 0, 0.05), end], 0.010, HERB))
        for q in range(9):
            c = V(0, 0, 0.42).lerp(end, 0.36 + q * 0.075) + V(rr.uniform(-0.03, 0.03), rr.uniform(-0.03, 0.03), 0.02)
            out.append(lathe("leaf", [(0, -0.06), (0.022, -0.02), (0.024, 0.018), (0, 0.075)], HERB if k % 5 else HORN, c, 8, tilt=(rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(0, 6))))
    out.append(tube("tie", [V(0.075 * math.cos(q * 0.9), 0.075 * math.sin(q * 0.9), 0.33 + 0.006 * q) for q in range(20)], 0.018, CORD))
    return out


def lamp():
    out = [lathe("base", [(0, 0), (0.34, 0), (0.36, 0.04), (0.33, 0.12), (0.2, 0.16), (0.2, 0.2)], BRASS, V(0, 0, 0), 64), lathe("cap", [(0.16, 0.76), (0.27, 0.74), (0.28, 0.78), (0.18, 0.90), (0.10, 0.96), (0.10, 1.04), (0.0, 1.05)], BRASS, V(0, 0, 0), 64),
           lathe("pane", [(0.2, 0.18), (0.27, 0.32), (0.27, 0.52), (0.18, 0.76)], GLASS, V(0, 0, 0), 56), tube("bail", [V(0.30 * math.cos(a), 0.05, 0.76 + 0.58 * math.sin(a)) for a in [math.pi * k / 10 for k in range(11)]], 0.018, BRASS)]
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        out.append(tube("cage", [V(0.27 * math.cos(a), 0.27 * math.sin(a), 0.1), V(0.33 * math.cos(a), 0.33 * math.sin(a), 0.44), V(0.24 * math.cos(a), 0.24 * math.sin(a), 0.77)], 0.016, BRASS))
    f = lathe("lflame", [(0.0, 0.0), (0.05, 0.05), (0.066, 0.12), (0.045, 0.22), (0.0, 0.32)], FLAME, V(0, 0, 0.24), 20)
    f.visible_shadow = False
    return turn(out + [f], scale=1.18)


def bell():
    prof = [(0.40, 0.02), (0.415, 0.0), (0.42, 0.04), (0.38, 0.10), (0.31, 0.24), (0.27, 0.46), (0.22, 0.62), (0.10, 0.69), (0.07, 0.71)]
    return [lathe("bell", prof, BRASS, V(0, 0, 0.05), 80), lathe("handle", [(0.06, 0.70), (0.05, 0.80), (0.075, 0.92), (0.09, 1.04), (0.07, 1.14), (0.0, 1.17)], WALNUT, V(0, 0, 0.05), 40), ball((0.05, -0.04, 0.05), (0.06, 0.06, 0.06), IRON, sub=3)]


def glass():
    prof = []
    for k in range(33):
        q = k / 32 * 2 - 1
        prof.append((0.035 + 0.17 * math.sin(min(1, abs(q) * 1.15) * math.pi * 0.62) ** 1.1, q * 0.36 + 0.42))
    out = [lathe("bulb", prof, GLASS, V(0, 0, 0), 64), lathe("sand1", [(0, 0.075), (0.15, 0.08), (0.165, 0.16), (0.12, 0.21), (0.0, 0.29)], SAND, V(0, 0, 0), 48), lathe("sand2", [(0.0, 0.45), (0.06, 0.54), (0.13, 0.60), (0.0, 0.615)], SAND, V(0, 0, 0), 48)]
    for z in (0.0, 0.795):
        out.append(lathe("cap", [(0, z), (0.27, z), (0.28, z + 0.02), (0.27, z + 0.05), (0, z + 0.05)], WALNUT, V(0, 0, 0), 56))
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.35
        out.append(tube("post", [V(0.225 * math.cos(a), 0.225 * math.sin(a), 0.03), V(0.225 * math.cos(a), 0.225 * math.sin(a), 0.42), V(0.225 * math.cos(a), 0.225 * math.sin(a), 0.80)], 0.022, BRASS))
    return turn(out, scale=1.5)


def kettle():
    kb = [(0.0, 0.0), (0.36, 0.0), (0.47, 0.09), (0.51, 0.25), (0.46, 0.43), (0.32, 0.56), (0.26, 0.58), (0.26, 0.61), (0.22, 0.62), (0.10, 0.66), (0.0, 0.67)]
    return [lathe("kettle", kb, IRON, V(0, 0, 0), 80), lathe("knob", [(0.03, 0.66), (0.03, 0.70), (0.065, 0.74), (0.05, 0.80), (0, 0.81)], BRASS, V(0, 0, 0), 32),
            tube("spout", [V(0.42, 0, 0.20), V(0.64, -0.02, 0.28), V(0.76, -0.03, 0.54), V(0.82, -0.03, 0.62)], 0.075, IRON, taper=[1.5, 1.0, 0.72, 0.66]),
            tube("bail", [V(0.40 * math.cos(a), 0, 0.46 + 0.66 * math.sin(a)) for a in [math.pi * k / 12 for k in range(13)]], 0.026, IRON)]


def wax():
    stamp = [lathe("stamp", [(0.0, 0.0), (0.18, 0.0), (0.19, 0.06), (0.10, 0.13), (0.07, 0.24), (0.10, 0.46), (0.085, 0.60), (0.0, 0.64)], BRASS, V(0, 0, 0), 48)]
    sticks = [bx(-0.09, 0.09, -0.065, 0.065, 0, 1.12, WAX, 0.03), bx(-0.09, 0.09, -0.065, 0.065, 0, 0.94, WAX, 0.03)]
    turn([sticks[0]], at=(-0.42, 0.20, 0.0), rot=(-8, 6, 12))
    turn([sticks[1]], at=(-0.14, 0.10, 0.0), rot=(-6, -4, -10))
    turn(stamp, at=(0.40, 0.02, 0))
    s = T.make_seal(0.30, 0.42, 0.24)
    s.location.z = 0.05
    return stamp + sticks + [s, bx(-0.70, 0.75, 0.24, 0.30, 0, 0.10, WALNUT)]


# ------------------------------------------------------------------ what the pair takes
def rope():
    out = []
    for k in range(6):
        out.append(ring(0.52 - 0.03 * (k % 2), (0.012 * k, 0.01 * k, 0.07 + 0.085 * k), ROPE, 0.058, n=36, sy=0.92))
    out.append(tube("end", [V(0.44, -0.24, 0.50), V(0.62, -0.42, 0.20), V(0.78, -0.50, 0.06), V(0.98, -0.44, 0.06)], 0.056, ROPE))
    return out


def blankets():
    out = []
    for k, m in enumerate((WOOL, WOOL2, WOOL)):
        out.append(bx(-0.62 + 0.03 * (k % 2), 0.60 - 0.02 * k, -0.38, 0.38, 0.27 * k, 0.27 * k + 0.26, m, 0.115))
        out.append(bx(-0.64 + 0.03 * (k % 2), 0.62 - 0.02 * k, -0.395, 0.36, 0.27 * k + 0.115, 0.27 * k + 0.145, simple("fold", srgb("#3b332b"), rough=1), 0.012))
    for x in (-0.27, 0.25):
        out.append(tube("cord", [V(x, -0.40, 0.02), V(x, -0.405, 0.40), V(x, -0.40, 0.76), V(x, -0.34, 0.815), V(x, 0.0, 0.82), V(x, 0.34, 0.815), V(x, 0.40, 0.76), V(x, 0.40, 0.02)], 0.026, ROPE))
    return out


def snowshoes():
    out = []
    for n, (x, y, a) in enumerate(((-0.26, 0.14, 8), (0.28, -0.06, -7))):
        hoop = [(0, 0.0), (0.05, 0.10), (0.16, 0.45), (0.27, 0.85), (0.27, 1.18), (0.14, 1.42), (0, 1.48)]
        pts = [V(px, 0, pz) for px, pz in hoop] + [V(-px, 0, pz) for px, pz in reversed(hoop[1:-1])]
        one = [tube("hoop", pts, 0.032, PINE, cyclic=True)]
        def wide(z): return max(0.0, 0.26 * math.sin(min(1, max(0, (z - 0.06) / 1.42)) ** 1.25 * math.pi) ** 0.8)
        for k in range(12):
            z = 0.36 + k * 0.095
            w = wide(z)
            one.append(tube("net", [V(-w, 0, z), V(0, 0.01, z + 0.05), V(wide(z + 0.13), 0, min(1.42, z + 0.13))], 0.0085, BONE))
            one.append(tube("net", [V(w, 0, z), V(0, -0.01, z + 0.05), V(-wide(z + 0.13), 0, min(1.42, z + 0.13))], 0.0085, BONE))
        for z in (0.62, 1.08):
            one.append(tube("bar", [V(-wide(z), 0, z), V(0, 0, z), V(wide(z), 0, z)], 0.024, PINE))
        one.append(strip([V(-0.16, -0.03, 0.86), V(0, -0.12, 0.90), V(0.16, -0.03, 0.86)], 0.09, LEATHER, thick=0.02, up=(0, 0.3, 1)))
        turn(one, at=(x, y, 0.02), rot=(-12, a, 0), scale=0.98)
        out += one
    return out


def canvas():
    out = [lathe("roll", [(0, -0.72), (0.27, -0.72), (0.285, -0.69), (0.285, 0.69), (0.27, 0.72), (0, 0.72)], TAR, V(0, 0, 0), 48)]
    spiral = [V(0.02 * a * math.cos(a), 0.02 * a * math.sin(a), -0.728) for a in [k * 0.5 for k in range(3, 27)]]
    out.append(tube("spiral", spiral, 0.010, CANVAS))
    for z in (-0.38, 0.36):
        out.append(lathe("strap", [(0.286, z - 0.045), (0.302, z - 0.04), (0.302, z + 0.04), (0.286, z + 0.045)], LEATHER, V(0, 0, 0), 56))
    turn(out, at=(0, 0, 0.29), rot=(0, 90, -18))
    return out


# ------------------------------------------------------------------ what they find
def bird():
    body = melt([ball((0, 0, 0.42), (0.46, 0.24, 0.25), PINE, rot=(0, 12, 0)), ball((0.36, 0, 0.62), (0.19, 0.165, 0.175), PINE), tube("tail", [V(-0.30, 0, 0.46), V(-0.62, 0, 0.52), V(-0.86, 0, 0.60)], 0.12, PINE, taper=[1, 0.75, 0.6])], PINE, 0.024, 10)
    out = [body, lathe("beak", [(0.055, 0), (0.03, 0.10), (0, 0.17)], PINE, V(0.53, 0, 0.62), 20, tilt=(0, math.radians(98), 0)), ball((0.44, -0.145, 0.66), (0.022, 0.015, 0.022), CHAR, sub=2)]
    for k in range(6):  # the finished wing
        out.append(tube("feather", [V(0.18 - 0.03 * k, -0.225 - 0.004 * k, 0.52 - 0.045 * k), V(-0.10 - 0.05 * k, -0.27, 0.47 - 0.05 * k), V(-0.44 - 0.03 * k, -0.22, 0.50 - 0.055 * k)], 0.030, PINE, taper=[0.9, 1, 0.5]))
    for x in (-0.03, 0.10):
        out.append(tube("leg", [V(x, 0, 0.22), V(x, 0, 0.10), V(x, 0, 0.02)], 0.02, PINE))
    out.append(bx(-0.26, 0.32, -0.16, 0.16, 0, 0.05, PINE, 0.02))
    return out


def spoon():
    bowl = ball((0, 0, 0), (0.30, 0.22, 0.10), HORN)
    out = [bowl, tube("handle", [V(0.24, 0, 0.02), V(0.52, 0, 0.09), V(0.90, 0, 0.10), V(1.22, 0, 0.04)], 0.05, HORN, taper=[1.1, 0.7, 0.75, 1.1])]
    hollow = ball((-0.01, 0, 0.055), (0.25, 0.175, 0.075), simple("hornin", srgb("#6d4a25"), rough=0.3, noise_scale=4, vary=0.3, coat=0.4))
    out.append(hollow)
    for k in range(9):
        out.append(tube("stitch", [V(0.02 + 0.045 * k - 0.03, -0.03, 0.135 - 0.006 * k), V(0.02 + 0.045 * k, 0.0, 0.145 - 0.006 * k), V(0.02 + 0.045 * k + 0.02, 0.035, 0.135 - 0.006 * k)], 0.008, STEEL))
    return turn(out, at=(-0.42, 0, 0.24), rot=(38, -10, 16), scale=1.0)


def tooth():
    out = [tube("tooth", [V(-0.05, 0, 0.98), V(-0.12, 0, 0.62), V(-0.06, 0, 0.28), V(0.16, 0, 0.04)], 0.17, BONE, taper=[0.8, 1.0, 0.72, 0.10])]
    for x, z in ((-0.08, 0.80), (0.03, 0.73)):
        out.append(lathe("hole", [(0.0, 0.004), (0.032, 0.004), (0.036, 0)], CHAR, V(x, -0.172, z), 20, tilt=(math.pi / 2, 0, 0)))
    out.append(tube("cord", [V(-0.08, -0.17, 0.80), V(-0.22, -0.26, 0.86), V(-0.46, -0.22, 0.40), V(-0.62, -0.26, 0.05), V(-0.20, -0.44, 0.03), V(0.40, -0.40, 0.03), V(0.62, -0.10, 0.03), V(0.42, 0.24, 0.10), V(0.06, 0.24, 0.70), V(-0.08, 0.16, 0.80)], 0.022, CORD))
    return turn(out, at=(0, 0, 0.02), scale=1.05)


def stopper():
    out = [lathe("ball", [(0, 0.98), (0.18, 0.93), (0.30, 0.78), (0.32, 0.64), (0.26, 0.50), (0.16, 0.44), (0.17, 0.40), (0.19, 0.38), (0.155, 0.02), (0.13, 0.0), (0, 0.0)], BLUE, V(0, 0, 0), 14)]
    turn(out, at=(-0.30, 0, 0.20), rot=(0, 68, 12), scale=1.05)
    return out


def token():
    out = [lathe("disc", [(0, 0), (0.50, 0), (0.53, 0.03), (0.53, 0.09), (0.49, 0.11), (0.45, 0.08), (0, 0.08)], LEAD, V(0, 0, 0), 80)]
    for y in (0.17, 0.10):
        out.append(tube("deck", [V(-0.39, y, 0.09), V(0, y, 0.09), V(0.39, y, 0.09)], 0.018, LEAD))
    for k in range(9):
        out.append(tube("rail", [V(-0.36 + 0.09 * k, 0.10, 0.09), V(-0.36 + 0.09 * k, 0.135, 0.09), V(-0.36 + 0.09 * k, 0.17, 0.09)], 0.010, LEAD))
    for x in (-0.26, 0.0, 0.26):
        out.append(tube("arch", [V(x + 0.105 * math.cos(a), -0.13 + 0.20 * math.sin(a), 0.085) for a in [math.pi * k / 8 for k in range(9)]], 0.017, LEAD))
    for k, w in enumerate((0.40, 0.36, 0.28)):
        out.append(tube("water", [V(-w + 2 * w * q / 12, -0.19 - 0.055 * k + 0.011 * (-1) ** q, 0.085) for q in range(13)], 0.009, LEAD))
    turn(out, at=(0, 0, 0.50), rot=(66, 0, 9))
    return out + [bx(-0.08, 0.08, 0.20, 0.28, 0, 0.55, WALNUT)]


def shoe():
    pts = [V(0.46 * math.cos(a), 0.52 * math.sin(a), 0) for a in [math.radians(-62 + 304 * k / 20) for k in range(21)]]
    out = [tube("shoe", pts, 0.10, IRON, taper=[0.7 + 0.5 * math.sin(math.pi * k / 20) - (0.35 if k > 12 else 0) * math.sin(math.pi * (k - 12) / 9 if k > 12 else 0) for k in range(21)])]
    out[0].scale = (1, 1, 0.55)
    for k in (3, 5, 7, 13, 15, 18):
        out.append(lathe("nail", [(0.0, 0.0), (0.030, 0.0), (0.028, 0.022), (0, 0.03)], STEEL, pts[k] + V(0, 0, 0.045), 4))
    turn(out, at=(0, 0.05, 0.54), rot=(68, 0, 90 - 78))
    return out + [bx(-0.08, 0.08, 0.26, 0.34, 0, 0.55, WALNUT)]


def lens():
    out = [ring(0.36, (0, 0, 0), BRASS, 0.026, n=36), lathe("glass", [(0, -0.03), (0.2, -0.022), (0.35, 0), (0.2, 0.022), (0, 0.03)], GLASS, V(0, 0, 0), 56),
           tube("wire", [V(0.36, 0, 0), V(0.60, 0.02, -0.10), V(0.98, 0.0, -0.30), V(1.16, -0.02, -0.34), V(1.24, -0.12, -0.30), V(1.20, -0.22, -0.26)], 0.016, BRASS), tube("nose", [V(-0.35, 0.04, 0), V(-0.46, 0.12, 0.02), V(-0.56, 0.10, 0.02)], 0.018, BRASS)]
    turn(out, at=(-0.24, 0, 0.42), rot=(70, 0, 8))
    return out


def tally():
    out = [box("stick", -0.86, -0.085, 0.86, 0.085, 0.0, 0.13, PINE, 0.035)]
    x = -0.74
    for n in (9, 9, 4):
        for _ in range(n):
            out.append(bx(x, x + 0.022, -0.098, 0.0, 0.085, 0.142, CHAR, 0.003))
            x += 0.052
        x += 0.10
    turn(out, at=(0, 0, 0.16), rot=(30, -8, 14))
    return out + [bx(0.28, 0.44, -0.02, 0.18, 0, 0.16, WALNUT)]


def plumb():
    out = [lathe("bob", [(0, 0), (0.05, 0.12), (0.20, 0.52), (0.235, 0.66), (0.22, 0.76), (0.12, 0.82), (0.09, 0.86), (0.12, 0.90), (0.12, 0.95), (0.05, 1.0), (0, 1.0)], BRASS, V(0, 0, 0), 64)]
    turn(out, at=(0.42, -0.08, 0.13), rot=(0, -78, 14), scale=1.05)
    s = tube("string", [V(-0.60, 0.03, 0.33), V(-0.78, 0.06, 0.30), V(-0.84, -0.10, 0.06), V(-0.60, -0.30, 0.02), V(-0.28, -0.34, 0.02), V(-0.24, -0.50, 0.02), V(0.05, -0.48, 0.02)], 0.018, ROPE)
    return out + [s]


def shell():
    out = [ball((0, 0, 0.42), (0.62, 0.44, 0.46), STONE, rough=0.22, seed=11, sub=5)]
    pts = [V(0.040 * a * math.cos(a), 0.040 * a * math.sin(a), 0) for a in [k * 0.42 for k in range(2, 21)]]
    sp = tube("spiral", pts, 0.085, BONE, taper=[0.18 + 0.86 * k / 18 for k in range(19)])
    turn([sp], at=(-0.02, -0.52, 0.50), rot=(72, 0, -4), scale=0.92)
    return out + [sp]


def mirror():
    out = [lathe("mirror", [(0.05, 0.02), (0.44, 0.02), (0.47, 0.035), (0.49, 0.03), (0.49, 0.0), (0.05, 0.0), (0.05, 0.02)], STEEL, V(0, 0, 0), 80), ring(0.48, (0, 0, 0.015), BRASS, 0.026, n=40)]
    turn(out, at=(0, 0.04, 0.48), rot=(70, 0, -12))
    return out + [bx(-0.08, 0.08, 0.24, 0.32, 0, 0.6, WALNUT), tube("cord", [V(0.30, 0.0, 0.10), V(0.56, -0.22, 0.03), V(0.30, -0.42, 0.02), V(-0.12, -0.36, 0.02)], 0.018, CORD)]


def key():
    out = [ring(0.21, (0, 0, 0), IRON, 0.045, n=28), tube("shaft", [V(0.21, 0, 0), V(0.7, 0, 0), V(1.22, 0, 0)], 0.052, IRON), lathe("collar", [(0.052, 0), (0.085, 0.01), (0.085, 0.05), (0.052, 0.06)], IRON, V(0.26, 0, 0), 32, tilt=(0, math.pi / 2, 0)),
           bx(0.90, 0.99, -0.30, -0.02, -0.022, 0.022, IRON, 0.008), bx(1.06, 1.16, -0.26, -0.02, -0.022, 0.022, IRON, 0.008), bx(0.88, 1.18, -0.12, -0.02, -0.022, 0.022, IRON, 0.008)]
    turn(out, at=(-0.52, 0.06, 0.34), rot=(52, 8, 6), scale=0.98)
    return out + [bx(0.18, 0.32, 0.10, 0.22, 0, 0.26, WALNUT)]


THINGS = [tea, candle, sledge, shield, order, letter, board, pins, index, slips, almanac, pot, baskets, whetstone, satchel, boots, ribbon, herbs, lamp, bell, glass, kettle, wax,
          rope, blankets, snowshoes, canvas, bird, spoon, tooth, stopper, token, shoe, lens, tally, plumb, shell, mirror, key]


# ------------------------------------------------------------------ the stall itself
def stall():
    rr = random.Random(3)
    out = []
    # the counter: two thick boards, worn; its front is planks on posts
    out += [bx(-5.2, 18, 0.0, 0.78, -0.14, 0.0, OAK, 0.035), bx(-5.2, 18, 0.80, 1.62, -0.14, 0.0, OAK, 0.035)]
    x = -5.2
    while x < 18:
        w = rr.uniform(0.75, 1.15)
        o = bx(-1.6, 1.6, -w / 2, w / 2, -0.035, 0.035, OAK, 0.02)  # along x, then stood on end
        o.rotation_euler = Matrix(((0, 1, 0), (0, 0, 1), (1, 0, 0))).to_euler()
        o.location = V(x + w / 2, 0.14 + rr.uniform(-0.012, 0.012), -1.76)
        out.append(o)
        x += w + 0.02
    out.append(bx(-5.4, 18.2, 0.26, 0.32, -3.4, -0.1, CHAR, 0))  # no daylight between the planks
    # the back shelf on its brackets, and the boards behind the counter
    out.append(bx(-5.2, 18, 1.42, 2.36, 2.0, 2.1, OAK, 0.03))
    for bxk in (-2.9, -0.35, 4.55, 9.6, 13.8):
        out += [bx(bxk, bxk + 0.16, 2.20, 2.36, 0.0, 2.0, OAK, 0.02)]
        out.append(tube("brace", [V(bxk + 0.08, 2.2, 1.25), V(bxk + 0.08, 1.85, 1.62), V(bxk + 0.08, 1.55, 1.98)], 0.06, OAK))
    # canvas behind and overhead, hung in folds
    nx, nz = 380, 60
    verts, faces = [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            X, Z = -5.4 + 24 * i / nx, -1.5 + 9.9 * j / nz
            f = (1 - abs(math.sin(X * 1.35 + 0.8 * math.sin(X * 0.6) + 0.12 * Z))) ** 1.4 * -0.42 + math.sin(X * 6.1 + 1.3) * 0.035 + 0.25 * T.noise.noise(Vector((X * 0.6, Z * 0.35, 1)))
            verts.append((X, 2.86 + f * (0.75 + Z / 12) - 0.022 * max(0, Z - 4.6) ** 2.4, Z))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new("back")
    me.from_pydata(verts, [], faces)
    me.update()
    out.append(link(me, "back", CANVAS))
    # a pole across, and what hangs from it
    out.append(tube("pole", [V(-5.3, 1.75, 4.62), V(4, 1.72, 4.66), V(18, 1.75, 4.60)], 0.075, PINE))
    def hang(x, z, objs, drop):
        out.append(tube("line", [V(x, 1.74, 4.62), V(x, 1.74, (4.62 + z) / 2), V(x, 1.74, z)], 0.014, ROPE))
        out.extend(objs)
    lampx = -0.75
    ls = lamp()
    ls[0].parent.location = V(lampx, 1.5, 2.95)
    hang(lampx, 4.44, ls, 0)
    for x, s in ((7.9, 1), (8.35, 0.86), (9.9, 1.0)):
        h = herbs()
        turn(h, at=(x, 1.72, 4.60), rot=(180, 0, 30 * s), scale=0.86 * s)
        out.extend(h)
    for x, r in ((-2.2, 0.5), (11.3, 0.45)):
        for k in range(4):
            out.append(ring(r - 0.035 * k, (x + 0.02 * k, 1.62 - 0.045 * k, 4.60 - r - 0.03 * k), ROPE, 0.028, tilt=(90, 0, 8), n=30))
    # goods that aren't for sale to clerks: crates, sacks, a barrel, folded blankets
    def crate(x0, y0, z0, w, d, h, m):
        n = max(2, round(h / 0.3))
        for k in range(n):
            out.append(bx(x0, x0 + w, y0, y0 + 0.05, z0 + h * k / n + 0.008, z0 + h * (k + 1) / n - 0.008, m, 0.012))
            out.append(bx(x0 + w - 0.05, x0 + w, y0, y0 + d, z0 + h * k / n + 0.008, z0 + h * (k + 1) / n - 0.008, m, 0.012))
            out.append(bx(x0, x0 + 0.05, y0, y0 + d, z0 + h * k / n + 0.008, z0 + h * (k + 1) / n - 0.008, m, 0.012))
        for a in (x0 + 0.03, x0 + w - 0.15):
            out.append(bx(a, a + 0.12, y0 - 0.035, y0 + 0.01, z0, z0 + h, m, 0.01))
        out.append(bx(x0, x0 + w, y0, y0 + d, z0, z0 + 0.04, m, 0.01))
        out.append(bx(x0 + 0.03, x0 + w - 0.03, y0 + 0.03, y0 + d, z0 + h * 0.75, z0 + h * 0.8, LINEN, 0.02))
    crate(-4.6, 0.35, 0.0, 1.6, 1.0, 0.95, PINE)
    crate(-2.75, 0.45, 0.0, 1.25, 0.95, 0.7, OAK)
    crate(-4.2, 1.5, 2.1, 1.3, 0.8, 0.75, PINE)
    for x, y, z, k in ((-2.12, 0.95, 0.72, 0.86), (-1.2, 1.0, 0.0, 0.95), (9.72, 1.15, 0.0, 1.05), (13.5, 0.9, 0.0, 1.35)):
        t = tea()
        for o in t[2:]:
            bpy.data.objects.remove(o)
        turn(t[:2], at=(x, y, z), rot=(0, 0, 40 * k), scale=k)
        out.extend(t[:2])
    crate(10.2, 0.4, 0.0, 1.5, 1.0, 1.0, PINE)
    crate(9.8, 1.5, 2.1, 1.4, 0.8, 0.8, OAK)
    out.append(lathe("barrel", [(0, 0), (0.50, 0), (0.58, 0.35), (0.60, 0.65), (0.57, 0.95), (0.49, 1.28), (0.45, 1.28), (0.45, 1.22), (0, 1.22)], OAK, V(12.35, 0.95, 0), 64))
    for z in (0.14, 0.42, 0.90, 1.16):
        r = 0.605 - 0.36 * abs(z - 0.65) ** 1.9
        out.append(lathe("hoop", [(r, z - 0.05), (r + 0.015, z - 0.045), (r + 0.015, z + 0.045), (r, z + 0.05)], IRON, V(12.35, 0.95, 0), 64))
    bl = blankets()
    turn([o for o in bl], at=(-1.95, 1.9, 2.1), rot=(0, 0, 6), scale=0.82)
    out.extend(bl)
    for k, (x, c) in enumerate(((8.7, BLUE), (9.05, INKGLASS), (9.35, GLASS))):
        out.append(lathe("bottle", [(0, 0), (0.13, 0), (0.14, 0.03), (0.14, 0.36), (0.05, 0.50), (0.05, 0.62), (0.065, 0.63), (0.065, 0.66), (0, 0.66)], c, V(x, 1.85 + 0.05 * k, 2.1), 40))
    # her scales, at the counter's far end, and a stack of coppers
    sx = 8.42
    out += [lathe("stand", [(0, 0), (0.28, 0), (0.29, 0.04), (0.10, 0.08), (0.04, 0.14), (0.035, 1.18), (0.06, 1.22), (0, 1.27)], BRASS, V(sx, 0.95, 0), 40), tube("beam", [V(sx - 0.55, 0.95, 1.13), V(sx, 0.95, 1.18), V(sx + 0.55, 0.95, 1.09)], 0.022, BRASS)]
    for s, z in ((-0.55, 1.13), (0.55, 1.09)):
        out.append(lathe("pan", [(0, 0.0), (0.16, 0.015), (0.24, 0.06), (0.235, 0.065), (0.15, 0.03), (0, 0.015)], BRASS, V(sx + s, 0.95, z - 0.72), 40))
        for q in range(3):
            a = 2 * math.pi * q / 3 + 0.4
            out.append(tube("chain", [V(sx + s, 0.95, z), V(sx + s + 0.12 * math.cos(a), 0.95 + 0.12 * math.sin(a), z - 0.33), V(sx + s + 0.235 * math.cos(a), 0.95 + 0.235 * math.sin(a), z - 0.66)], 0.007, BRASS))
    return out


# ------------------------------------------------------------------ camera, light, render
def setup():
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.samples, cy.use_denoising, cy.denoiser = args.samples, True, "OPENIMAGEDENOISE"
    cy.use_adaptive_sampling, cy.adaptive_threshold = True, 0.02
    cy.max_bounces, cy.caustics_reflective, cy.caustics_refractive = 6, False, False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.45
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    ob = bpy.data.objects.new("cam", cam)
    scene.collection.objects.link(ob)
    ob.rotation_euler = (math.pi / 2 - TILT, 0, 0)
    scene.camera = ob
    w = bpy.data.worlds.new("w")
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.30, 0.36, 0.48, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.12


def lights(at):
    """The same light for every thing: a lantern up and to the left, the reader's fire low in front, the cold from the right."""
    def area(where, size, power, col):
        l = bpy.data.lights.new("l", "AREA")
        l.energy, l.size, l.color, l.shape = power, size, col, "DISK"
        o = bpy.data.objects.new("l", l)
        scene.collection.objects.link(o)
        o.location = at + where
        o.rotation_euler = (-where + V(0, 0.4, 0.4)).to_track_quat("-Z", "Y").to_euler()
        return o
    return [area(V(-3.4, -3.2, 5.4), 1.1, 900, (1.0, 0.68, 0.38)), area(V(1.2, -7.0, 1.6), 3.0, 330, (1.0, 0.78, 0.55)), area(V(5.5, 1.5, 4.5), 2.5, 260, (0.48, 0.62, 1.0))]


def aim(centre, wide, high, px):
    """Look at a point; the picture is wide x high units."""
    cam = scene.camera
    d = Vector((0, math.cos(TILT), -math.sin(TILT)))
    cam.location = centre - d * 40
    cam.data.ortho_scale = max(wide, high)
    scene.render.resolution_x, scene.render.resolution_y = round(wide * px), round(high * px)


def shoot(name):
    scene.render.filepath = os.path.join(args.out, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name, flush=True)


def wipe():
    for o in list(scene.collection.objects):
        if o != scene.camera:
            bpy.data.objects.remove(o)


def main():
    setup()
    s, c = math.sin(TILT), math.cos(TILT)
    if not only or "stall" in only:
        stall()
        x, y, w, h = VIEW
        # page y -> height along the picture: COUNTER_Y is where (COUNTER depth, height 0) shows
        up = (COUNTER_Y - (y + h / 2)) + COUNTER[0] * s
        centre = V(x + w / 2, up * s, up * c)
        aim(centre, w, h, 100 * args.scale)
        ls = lights(V(3.4, 0.6, 1.3))
        for l, k in zip(ls, (2.6, 3.4, 1.6)):
            l.data.energy *= k
        ls[0].location, ls[0].data.size = V(1.4, -3.6, 7.4), 1.6
        ls[0].rotation_euler = (V(4.0, 1.2, 0.8) - ls[0].location).to_track_quat("-Z", "Y").to_euler()
        ls[1].location = V(5.0, -9.5, 3.0)
        ls[1].rotation_euler = (V(4.5, 1.0, 1.4) - ls[1].location).to_track_quat("-Z", "Y").to_euler()
        ls[2].location = V(17.0, -3.0, 6.0)
        ls[2].rotation_euler = (V(8.0, 1.0, 1.4) - ls[2].location).to_track_quat("-Z", "Y").to_euler()
        l = bpy.data.lights.new("lamp", "POINT")  # the lantern on the pole
        l.energy, l.color, l.shadow_soft_size = 110, (1.0, 0.60, 0.28), 0.12
        o = bpy.data.objects.new("lamp", l)
        scene.collection.objects.link(o)
        o.location = V(-0.75, 1.1, 3.4)
        scene.render.film_transparent = False
        shoot("stall")
        wipe()
    for make in THINGS:
        name = make.__name__
        if only and name not in only:
            continue
        make()
        lights(V(0, 0, 0.4))
        f = box("floor", -9, -9, 9, 9, -0.1, 0.0, simple("floor", (0.05, 0.03, 0.02), rough=0.8, vary=0.0, bump=0.0), 0)
        f.is_shadow_catcher = True
        w, h, low = 3.2, 2.6, 0.75  # the picture: how much of it lies below the point the thing stands on
        aim(V(0, 0, 0) + V(0, s, c) * (h / 2 - low), w, h, 200 * args.scale / 1.25)
        scene.render.film_transparent = True
        shoot(name)
        with open(os.path.join(args.out, name + ".txt"), "w") as fh:
            fh.write("%.1f %.1f %.1f %.1f" % (-w * 50, -(h - low) * 100, w * 100, h * 100))
        wipe()


if __name__ == "__main__":
    main()
