"""The older papers. The war table itself is tools/art/camp/wartable.py since D105; of these pictures only slip, bill, spread
and table are still used (the map's plaque, the stall, the ledgers brought close).

Renders the war table's artwork: the table itself and the things that lie on it, each as its own picture.

    python tools/art/table.py OUT_DIR [--only table,sheet,...] [--samples 96] [--scale 1.25]

Needs Blender as a module (pip install bpy). Everything here is modelled and shaded in this file; nothing is downloaded.
One canvas unit is 100 px of the page's 1280 x 620 table (x to the right, y down, as in CSS). Every thing is rendered
with the same camera and lights, with its shadow, on a clear background, so the pieces sit on the table where the page puts
them. The pictures are PNG; tools/art/pack.py crops them and writes the WebP files and the table of positions.
"""
import argparse
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector, noise

W, H = 12.8, 6.2            # the page's table
VIEW_W, VIEW_H = 21.6, 9.6  # what the camera sees: the table goes on past the page's edges
CX, CY = W / 2, -H / 2

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--only", default="")
ap.add_argument("--samples", type=int, default=96)
ap.add_argument("--scale", type=float, default=1.25)
args = ap.parse_args(sys.argv[1:] if __name__ == "__main__" else ["."])  # campaign.py borrows the materials and props
only = [s for s in args.only.split(",") if s]
os.makedirs(args.out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
R = random.Random(41)


def P(x, y, z=0.0):
    """Page position (px / 100, y down) to the scene."""
    return Vector((x, -y, z))


# ------------------------------------------------------------------ materials
def material(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    b = t.nodes.new("ShaderNodeBsdfPrincipled")
    t.links.new(b.outputs[0], out.inputs[0])
    build(t, b, out)
    return m


def N(t, kind, **kw):
    n = t.nodes.new(kind)
    for k, v in kw.items():
        if k.startswith("i_"):
            n.inputs[k[2:].replace("_", " ")].default_value = v
        else:
            setattr(n, k, v)
    return n


def ramp(t, src, stops):
    r = t.nodes.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    while len(e) < len(stops):
        e.new(0.5)
    for el, (pos, col) in zip(e, stops):
        el.position = pos
        el.color = (*col, 1) if len(col) == 3 else col
    t.links.new(src, r.inputs[0])
    return r


def coords(t, scale, obj=True, rot=0.0):
    c = N(t, "ShaderNodeTexCoord")
    m = N(t, "ShaderNodeMapping")
    m.inputs["Scale"].default_value = scale
    m.inputs["Rotation"].default_value = (0, 0, rot)
    t.links.new(c.outputs["Object" if obj else "UV"], m.inputs[0])
    return m


def mixcol(t, fac, a, b, mode="MIX"):
    m = N(t, "ShaderNodeMix", data_type="RGBA", blend_type=mode)
    if isinstance(fac, (int, float)):
        m.inputs[0].default_value = fac
    else:
        t.links.new(fac, m.inputs[0])
    for v, i in ((a, 6), (b, 7)):
        if isinstance(v, tuple):
            m.inputs[i].default_value = (*v, 1) if len(v) == 3 else v
        else:
            t.links.new(v, m.inputs[i])
    return m.outputs[2]


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def wood(name, dark, mid, light, scale=1.0, rough=0.5, bump=0.35):
    """Old oak: long fibres, rings that wander, worn lighter where hands go."""
    def build(t, b, out):
        info = N(t, "ShaderNodeObjectInfo")
        co = coords(t, (0.55 * scale, 7.0 * scale, 1.0))
        off = N(t, "ShaderNodeVectorMath", operation="ADD")
        comb = N(t, "ShaderNodeCombineXYZ")
        mul = N(t, "ShaderNodeMath", operation="MULTIPLY")
        mul.inputs[1].default_value = 57.0
        t.links.new(info.outputs["Random"], mul.inputs[0])
        t.links.new(mul.outputs[0], comb.inputs[0])
        t.links.new(mul.outputs[0], comb.inputs[1])
        t.links.new(co.outputs[0], off.inputs[0])
        t.links.new(comb.outputs[0], off.inputs[1])
        big = N(t, "ShaderNodeTexNoise", i_Scale=0.7, i_Detail=4.0, i_Roughness=0.55, i_Distortion=1.6)
        t.links.new(off.outputs[0], big.inputs["Vector"])
        ring = N(t, "ShaderNodeMath", operation="MULTIPLY_ADD")
        ring.inputs[1].default_value = 7.0
        t.links.new(big.outputs[0], ring.inputs[0])
        frac = N(t, "ShaderNodeMath", operation="PINGPONG")
        frac.inputs[1].default_value = 1.0
        t.links.new(ring.outputs[0], frac.inputs[0])
        fine = N(t, "ShaderNodeTexNoise", i_Scale=5.0, i_Detail=8.0, i_Roughness=0.72)
        co2 = coords(t, (0.5 * scale, 16.0 * scale, 1.0))
        off2 = N(t, "ShaderNodeVectorMath", operation="ADD")
        t.links.new(co2.outputs[0], off2.inputs[0])
        t.links.new(comb.outputs[0], off2.inputs[1])
        t.links.new(off2.outputs[0], fine.inputs["Vector"])
        both = N(t, "ShaderNodeMix", data_type="FLOAT")
        both.inputs[0].default_value = 0.68
        t.links.new(frac.outputs[0], both.inputs[2])
        t.links.new(fine.outputs[0], both.inputs[3])
        col = ramp(t, both.outputs[0], [(0.18, dark), (0.48, mid), (0.82, light)])
        # each board its own shade
        shade = ramp(t, info.outputs["Random"], [(0.0, (0.62, 0.60, 0.58)), (0.5, (0.9, 0.86, 0.82)), (1.0, (1.18, 1.08, 0.98))])
        c2 = mixcol(t, 1.0, col.outputs[0], shade.outputs[0], "MULTIPLY")
        # wear and old spills
        co3 = coords(t, (0.5, 0.5, 1))
        w = N(t, "ShaderNodeTexNoise", i_Scale=1.3, i_Detail=5.0, i_Roughness=0.6)
        t.links.new(co3.outputs[0], w.inputs["Vector"])
        spill = ramp(t, w.outputs[0], [(0.36, (0.45, 0.42, 0.40)), (0.52, (1, 1, 1)), (0.74, (1.25, 1.18, 1.08))])
        c3 = mixcol(t, 0.7, c2, spill.outputs[0], "MULTIPLY")
        t.links.new(c3, b.inputs["Base Color"])
        rr = ramp(t, w.outputs[0], [(0.3, (rough + 0.2,) * 3), (0.7, (rough - 0.12,) * 3)])
        t.links.new(rr.outputs[0], b.inputs["Roughness"])
        bp = N(t, "ShaderNodeBump", i_Strength=bump, i_Distance=0.02)
        t.links.new(both.outputs[0], bp.inputs["Height"])
        t.links.new(bp.outputs[0], b.inputs["Normal"])
    return material(name, build)


def paper(name, light, mid, edge, stain=0.55, freckle=0.5):
    """Old rag paper: cloudy, foxed, browned towards its edges (the 'edge' attribute is 1 at the rim)."""
    def build(t, b, out):
        co = coords(t, (1, 1, 1))
        cloud = N(t, "ShaderNodeTexNoise", i_Scale=0.9, i_Detail=6.0, i_Roughness=0.6)
        t.links.new(co.outputs[0], cloud.inputs["Vector"])
        base = ramp(t, cloud.outputs[0], [(0.30, mid), (0.62, light)])
        fib = N(t, "ShaderNodeTexNoise", i_Scale=46.0, i_Detail=3.0, i_Roughness=0.7)
        t.links.new(co.outputs[0], fib.inputs["Vector"])
        c1 = mixcol(t, 0.14, base.outputs[0], ramp(t, fib.outputs[0], [(0.35, (0.35, 0.28, 0.2)), (0.65, (1, 1, 1))]).outputs[0], "MULTIPLY")
        fox = N(t, "ShaderNodeTexNoise", i_Scale=7.0, i_Detail=2.0, i_Roughness=0.5)
        t.links.new(co.outputs[0], fox.inputs["Vector"])
        c2 = mixcol(t, freckle, c1, ramp(t, fox.outputs[0], [(0.62, (1, 1, 1)), (0.74, (0.72, 0.55, 0.36))]).outputs[0], "MULTIPLY")
        at = N(t, "ShaderNodeAttribute", attribute_name="edge")
        rag = N(t, "ShaderNodeTexNoise", i_Scale=3.4, i_Detail=7.0, i_Roughness=0.68)
        t.links.new(co.outputs[0], rag.inputs["Vector"])
        wob = N(t, "ShaderNodeMath", operation="MULTIPLY_ADD")
        wob.inputs[1].default_value = 1.5
        t.links.new(rag.outputs[0], wob.inputs[0])
        t.links.new(at.outputs["Fac"], wob.inputs[2])
        half = N(t, "ShaderNodeMath", operation="MULTIPLY")
        half.inputs[1].default_value = 0.5
        t.links.new(wob.outputs[0], half.inputs[0])
        e = ramp(t, half.outputs[0], [(0.46, (0, 0, 0)), (0.72, (0.35, 0.35, 0.35)), (0.92, (0.95, 0.95, 0.95))])
        c3 = mixcol(t, e.outputs[0], c2, edge)
        t.links.new(c3, b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.86
        b.inputs["Specular IOR Level"].default_value = 0.18
        bp = N(t, "ShaderNodeBump", i_Strength=0.22, i_Distance=0.01)
        t.links.new(fib.outputs[0], bp.inputs["Height"])
        t.links.new(bp.outputs[0], b.inputs["Normal"])
    return material(name, build)


def simple(name, col, rough=0.5, metal=0.0, noise_scale=6.0, vary=0.35, bump=0.1, coat=0.0, sss=0.0):
    def build(t, b, out):
        co = coords(t, (1, 1, 1))
        n = N(t, "ShaderNodeTexNoise", i_Scale=noise_scale, i_Detail=6.0, i_Roughness=0.62)
        t.links.new(co.outputs[0], n.inputs["Vector"])
        dark = tuple(c * (1 - vary) for c in col)
        lite = tuple(min(1, c * (1 + vary)) for c in col)
        t.links.new(ramp(t, n.outputs[0], [(0.3, dark), (0.7, lite)]).outputs[0], b.inputs["Base Color"])
        t.links.new(ramp(t, n.outputs[0], [(0.3, (min(1, rough + 0.15),) * 3), (0.7, (max(0.05, rough - 0.1),) * 3)]).outputs[0], b.inputs["Roughness"])
        b.inputs["Metallic"].default_value = metal
        b.inputs["Coat Weight"].default_value = coat
        if sss:
            b.inputs["Subsurface Weight"].default_value = sss
            b.inputs["Subsurface Radius"].default_value = (0.1, 0.03, 0.02)
        bp = N(t, "ShaderNodeBump", i_Strength=bump, i_Distance=0.02)
        t.links.new(n.outputs[0], bp.inputs["Height"])
        t.links.new(bp.outputs[0], b.inputs["Normal"])
    return material(name, build)


def glow(name, col, strength):
    def build(t, b, out):
        e = N(t, "ShaderNodeEmission")
        e.inputs[0].default_value = (*col, 1)
        e.inputs[1].default_value = strength
        t.links.new(e.outputs[0], out.inputs[0])
    return material(name, build)


def picture(name, path, rough=0.6, metal=0.0, coat=0.0):
    def build(t, b, out):
        im = N(t, "ShaderNodeTexImage")
        im.image = bpy.data.images.load(path)
        uv = N(t, "ShaderNodeTexCoord")
        t.links.new(uv.outputs["UV"], im.inputs[0])
        t.links.new(im.outputs[0], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        b.inputs["Coat Weight"].default_value = coat
    return material(name, build)


OAK = wood("oak", srgb("#20140d"), srgb("#452c1c"), srgb("#6a472d"))
WALNUT = wood("walnut", srgb("#2a170d"), srgb("#5a351e"), srgb("#8f5c38"), scale=2.6, rough=0.42)
PARCH = paper("parchment", srgb("#d9c598"), srgb("#c0a26c"), srgb("#5a3a1c"))
PARCH2 = paper("letter", srgb("#d2c3a0"), srgb("#bba67c"), srgb("#6b4b27"), freckle=0.35)
VELLUM = paper("vellum", srgb("#c4a970"), srgb("#a5854d"), srgb("#45290f"), freckle=0.7)
PAGE = paper("page", srgb("#dccaa2"), srgb("#c9b27f"), srgb("#775428"), freckle=0.3)
WAX = simple("wax", srgb("#8e1f16"), rough=0.28, noise_scale=3, vary=0.18, bump=0.12, coat=0.5, sss=0.12)
IRON = simple("iron", srgb("#4a4642"), rough=0.5, metal=0.9, noise_scale=9, vary=0.45, bump=0.3)
STEEL = simple("steel", srgb("#a9adb2"), rough=0.26, metal=1.0, noise_scale=5, vary=0.2, bump=0.05)
BRASS = simple("brass", srgb("#b98a3c"), rough=0.3, metal=1.0, noise_scale=7, vary=0.3, bump=0.06)
LEATHER = simple("leather", srgb("#4b2416"), rough=0.55, noise_scale=16, vary=0.35, bump=0.35)
CORD = simple("cord", srgb("#6d2a1b"), rough=0.8, noise_scale=20, vary=0.3, bump=0.4)
INKGLASS = simple("inkglass", srgb("#11151a"), rough=0.08, noise_scale=2, vary=0.1, bump=0.0, coat=1.0)
CANDLE = simple("candle", srgb("#e8d7ac"), rough=0.45, noise_scale=3, vary=0.06, bump=0.05, sss=0.4)
FEATHER = simple("feather", srgb("#cfc6b6"), rough=0.7, noise_scale=10, vary=0.18, bump=0.1)
HERB = simple("herb", srgb("#5d6b3c"), rough=0.8, noise_scale=12, vary=0.4, bump=0.3)
FLAME = glow("flame", (1.0, 0.52, 0.16), 26)


# ------------------------------------------------------------------ geometry
groups = {}   # picture name -> [objects]


def keep(name, *objs):
    groups.setdefault(name, []).extend(objs)
    return objs[0]


def link(me, name, mat, smooth=True):
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    if mat:
        me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob


def box(name, x0, y0, x1, y1, z0, z1, mat, bevel=0.03, seg=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * (x1 - x0), v.co.y * (y1 - y0), v.co.z * (z1 - z0)))
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, affect="EDGES", profile=0.6)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = link(me, name, mat, smooth=False)
    ob.location = P((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    return ob


def lathe(name, profile, mat, at, seg=64, tilt=(0, 0, 0), scale=1.0):
    """profile: [(radius, height)] from the bottom up."""
    verts, faces = [], []
    for r, h in profile:
        for s in range(seg):
            a = 2 * math.pi * s / seg
            verts.append((r * math.cos(a), r * math.sin(a), h))
    for i in range(len(profile) - 1):
        for s in range(seg):
            a, b = i * seg + s, i * seg + (s + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = link(me, name, mat)
    ob.location, ob.rotation_euler, ob.scale = at, tilt, (scale,) * 3
    return ob


def tube(name, pts, radius, mat, cyclic=False, taper=None):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", radius, 4, True
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
        if taper:
            sp.points[i].radius = taper[i]
    sp.use_endpoint_u, sp.order_u, sp.use_cyclic_u, sp.resolution_u = True, 3, cyclic, 10
    ob = bpy.data.objects.new(name, cu)
    cu.materials.append(mat)
    scene.collection.objects.link(ob)
    return ob


def sheet(name, x0, y0, x1, y1, mat, seed=0, ragged=0.035, lift=0.10, curl=(1, 1, 1, 1), z=0.02, thick=0.012, wave=0.02):
    """A sheet of paper: uneven edges, corners that have started to curl (curl: top-left, top-right, bottom-right, bottom-left)."""
    w, h = x1 - x0, y1 - y0
    nx, ny = max(12, int(w * 14)), max(12, int(h * 14))
    verts, faces, edge = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            x, y = x0 + w * u, y0 + h * v
            rx = noise.noise(Vector((seed * 3.1 + 0.5, y * 2.6, 1.7))) + 0.5 * noise.noise(Vector((seed * 5.3, y * 9.0, 4.2)))
            ry = noise.noise(Vector((x * 2.6, seed * 2.7 + 0.2, 8.1))) + 0.5 * noise.noise(Vector((x * 9.0, seed * 4.9, 2.2)))
            fx = (1 - u) ** 10 - u ** 10
            fy = (1 - v) ** 10 - v ** 10
            x += ragged * rx * fx * 1.6
            y += ragged * ry * fy * 1.6
            zz = z + wave * (noise.noise(Vector((x * 0.7 + seed, y * 0.7, seed * 1.3))) + 1) * 0.6
            for c, (cu, cv) in zip(curl, ((0, 0), (1, 0), (1, 1), (0, 1))):
                d = math.hypot((u - cu) * w, (v - cv) * h)
                if c and d < 0.9:
                    zz += lift * c * (1 - d / 0.9) ** 2.2
            verts.append((x, -y, zz))
            dx, dy = min(u, 1 - u) * w, min(v, 1 - v) * h
            edge.append(max(0.0, 1 - min(dx, dy) / 0.30))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + nx + 1, a + nx + 2, a + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    at = me.attributes.new("edge", "FLOAT", "POINT")
    at.data.foreach_set("value", edge)
    me.update()
    ob = link(me, name, mat)
    m = ob.modifiers.new("t", "SOLIDIFY")
    m.thickness, m.offset = thick, -1
    return ob


# ------------------------------------------------------------------ the table
def make_table():
    y, n = -2.2, 0
    while y < H + 2.2:
        h = R.uniform(0.92, 1.28)
        x = -5.4 - R.uniform(0, 3)
        while x < W + 5.4:
            w = R.uniform(9, 15)
            b = box("plank%d" % n, x, y, x + w - 0.012, y + h - 0.02, -0.4, R.uniform(-0.012, 0.012), OAK, bevel=0.022)
            b.rotation_euler = (R.uniform(-0.004, 0.004), 0, 0)
            keep("table", b)
            for ex in (x + 0.16, x + w - 0.2):
                for ey in (y + 0.2, y + h - 0.22):
                    keep("table", lathe("nail", [(0.0, 0.035), (0.03, 0.033), (0.05, 0.018), (0.055, 0.0)], IRON, P(ex, ey, 0.0), 14))
            x += w
            n += 1
        y += h
    keep("table", box("under", -8, -4, W + 8, H + 4, -0.9, -0.5, WALNUT, 0))


def make_candle(x, y, s=1.0):
    """A stub of candle on a brass dish; its light is the scene's key light."""
    prof = [(0.0, 0.02), (0.46, 0.02), (0.52, 0.05), (0.56, 0.12), (0.585, 0.12), (0.55, 0.03), (0.50, 0.0)]
    keep("candle", lathe("dish", prof[::-1], BRASS, P(x, y, 0.01), 72, scale=s))
    keep("candle", lathe("cup", [(0.23, 0.03), (0.21, 0.2), (0.24, 0.24), (0.2, 0.24), (0.18, 0.05)], BRASS, P(x, y, 0.01), 48, scale=s))
    ring = [P(x + 0.6 * s + 0.15 * s * math.cos(a), y + 0.15 * s * math.sin(a), 0.08) for a in [k * math.pi / 5 for k in range(10)]]
    keep("candle", tube("handle", ring, 0.028 * s, BRASS, cyclic=True))
    body = []
    for k in range(18):
        f = k / 17
        body.append((0.165 + 0.012 * math.sin(f * 9) + (0.012 if f > 0.9 else 0), 0.06 + f * 0.62))
    body += [(0.13, 0.665), (0.06, 0.625), (0.0, 0.62)]
    c = lathe("wax", body, CANDLE, P(x, y, 0.0), 48, scale=s)
    for v in c.data.vertices:
        a = math.atan2(v.co.y, v.co.x)
        run = max(0, math.sin(a * 3 + 0.6)) ** 3
        rr = 1 + 0.16 * run * (0.4 + 0.6 * noise.noise(Vector((a * 2, v.co.z * 4, 1))))
        if v.co.z < 0.66:
            v.co.x *= rr
            v.co.y *= rr
    keep("candle", c)
    for a, d in ((0.7, 0.30), (2.4, 0.34), (4.4, 0.27)):
        keep("candle", lathe("drip", [(0.0, 0.05), (0.05, 0.045), (0.085, 0.02), (0.1, 0.0)], CANDLE, P(x + d * s * math.cos(a), y + d * s * math.sin(a), 0.03), 20, scale=s))
    keep("candle", tube("wick", [P(x, y, 0.60 * s), P(x + 0.005, y, 0.70 * s), P(x + 0.02, y - 0.01, 0.75 * s)], 0.011, INKGLASS))
    fl = lathe("flame", [(0.0, 0.0), (0.045, 0.05), (0.062, 0.11), (0.05, 0.19), (0.022, 0.29), (0.0, 0.36)], FLAME, P(x + 0.01, y, 0.70 * s), 24, scale=s)
    fl.visible_shadow = False
    keep("candle", fl)


def make_dagger(x, y, turn=-0.42, s=1.0):
    """Laid across the top of a sheet to hold it flat."""
    d = Vector((math.cos(turn), -math.sin(turn), 0))
    side = Vector((-d.y, d.x, 0))
    base = P(x, y, 0.075)
    def at(a, q=0.0, u=0.0): return base + d * a * s + side * q * s + Vector((0, 0, u * s))
    bm = bmesh.new()
    rows = []
    prof = [(-1.02, 0.0), (-0.86, 0.045), (-0.55, 0.072), (-0.2, 0.082), (0.06, 0.085)]
    for a, w in prof:
        rows.append([bm.verts.new(at(a, -w)), bm.verts.new(at(a, -w * 0.25, 0.022)), bm.verts.new(at(a, w * 0.25, 0.022)), bm.verts.new(at(a, w)), bm.verts.new(at(a, 0, -0.015))])
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(5):
            bm.faces.new((r0[k], r0[(k + 1) % 5], r1[(k + 1) % 5], r1[k]))
    me = bpy.data.meshes.new("blade")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    objs = [link(me, "blade", STEEL, smooth=False)]
    objs.append(tube("guard", [at(0.13, -0.27, 0.02), at(0.08, -0.14, 0.03), at(0.07, 0, 0.035), at(0.08, 0.14, 0.03), at(0.13, 0.27, 0.02)], 0.04 * s, BRASS, taper=[0.75, 1, 1.25, 1, 0.75]))
    for q in (-0.28, 0.28):
        objs.append(lathe("knob", [(0, -0.05), (0.038, -0.036), (0.052, 0), (0.038, 0.036), (0, 0.05)], BRASS, at(0.135, q, 0.02), 20, scale=s))
    objs.append(tube("grip", [at(0.1, 0, 0.03), at(0.26, 0, 0.035), at(0.44, 0, 0.035), at(0.6, 0, 0.03)], 0.06 * s, LEATHER, taper=[0.9, 1.15, 1.1, 0.8]))
    for k in range(9):
        a = 0.14 + k * 0.052
        ring = [base + d * (a + 0.012 * math.cos(q)) * s + side * 0.071 * math.cos(q) * s + Vector((0, 0, (0.033 + 0.071 * math.sin(q)) * s)) for q in [i * math.pi / 4 for i in range(8)]]
        objs.append(tube("wire", ring, 0.007 * s, BRASS, cyclic=True))
    objs.append(lathe("pommel", [(0, -0.07), (0.06, -0.055), (0.088, 0), (0.06, 0.055), (0, 0.07)], BRASS, at(0.67, 0, 0.03), 28, scale=s))
    return objs


def make_seal(x, y, r=0.32, broken=False):
    """Wax, pressed with the company's flame."""
    n, seg = 26, 72
    verts, faces = [], []
    def flame_h(px, py):
        d = math.hypot(px, py)
        ring = 0.7 < d < 0.78
        fx, fy = px / 0.46, (py + 0.06) / 0.62
        w = 0.62 * (1 - max(0, fy)) ** 0.8 * (1 + 0.25 * math.sin(fy * 6)) if fy > -0.55 else 0.62 * max(0, 1 - ((fy + 0.55) / 0.45) ** 2) ** 0.5
        inside = -1 < fy < 1 and abs(fx) < w
        core = math.hypot(fx * 2.2, (fy + 0.45) * 1.9) < 0.5
        return 0.030 if ring or (inside and not core) else 0.0
    for i in range(n + 1):
        d = i / n
        for s in range(seg):
            a = 2 * math.pi * s / seg
            blob = 1 + 0.09 * noise.noise(Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, 3.3))) + 0.05 * math.sin(a * 3 + 1)
            rr = r * d * blob
            if d < 0.80:
                z = 0.045 + flame_h(d * math.cos(a) * 1.0, d * math.sin(a)) * 1.0
            else:
                q = (d - 0.80) / 0.20
                z = 0.045 + 0.05 * math.sin(min(1, q * 1.25) * math.pi) * (1 - q * 0.4) - 0.045 * q ** 3
            verts.append((rr * math.cos(a), rr * math.sin(a), z))
    for i in range(n):
        for s in range(seg):
            a, b = i * seg + s, i * seg + (s + 1) % seg
            faces.append((a, a + seg, b + seg, b))
    me = bpy.data.meshes.new("seal")
    me.from_pydata(verts, [], faces)
    me.update()
    ob = link(me, "seal", WAX)
    ob.location = P(x, y, 0.055)
    ob.rotation_euler = (0, 0, R.uniform(-0.2, 0.2))
    return ob


def make_letter(name, x0, y0, x1, y1, sealed=True):
    keep(name, sheet(name, x0, y0, x1, y1, PARCH2, seed=7, ragged=0.012, lift=0.03, z=0.02, wave=0.012))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    # the flaps' folds
    fold = simple("fold", srgb("#6e5130"), rough=0.9, vary=0.2)
    if sealed:
        apex = (cx, y0 + (y1 - y0) * 0.56)
        bm = bmesh.new()
        n = 20
        top = [bm.verts.new(P(x0 + 0.02 + (x1 - x0 - 0.04) * i / n, y0 + 0.012, 0.055)) for i in range(n + 1)]
        tip = [bm.verts.new(P(x0 + 0.02 + (x1 - x0 - 0.04) * i / n + (cx - (x0 + 0.02 + (x1 - x0 - 0.04) * i / n)) * 0.0,
                              y0 + 0.012 + (apex[1] - y0) * (1 - abs(i / n - 0.5) * 2) ** 0.92, 0.075)) for i in range(n + 1)]
        for i in range(n):
            bm.faces.new((top[i], tip[i], tip[i + 1], top[i + 1]))
        me = bpy.data.meshes.new("flap")
        bm.to_mesh(me)
        bm.free()
        at = me.attributes.new("edge", "FLOAT", "POINT")
        at.data.foreach_set("value", [0.1] * (n + 1) + [0.75] * (n + 1))
        ob = link(me, "flap", PARCH2)
        m = ob.modifiers.new("t", "SOLIDIFY")
        m.thickness = 0.016
        keep(name, ob)
        for sx in (x0, x1):
            keep(name, tube("crease", [P(sx + (0.06 if sx == x0 else -0.06), y1 - 0.05, 0.048), P(cx + (-0.35 if sx == x0 else 0.35), cy + 0.12, 0.05)], 0.004, fold))
        keep(name, make_seal(cx, apex[1] - 0.02, 0.33))


def make_book(x0, y0, x1, y1):
    """The ledger, open: two blocks of pages rising to the gutter, on a leather cover."""
    cx = (x0 + x1) / 2
    keep("book", box("cover", x0 - 0.10, y0 - 0.10, x1 + 0.10, y1 + 0.10, 0.0, 0.05, LEATHER, 0.03))
    for sx, sy in ((x0 - 0.10, y0 - 0.10), (x1 + 0.10, y0 - 0.10), (x0 - 0.10, y1 + 0.10), (x1 + 0.10, y1 + 0.10)):
        dx, dy = (1 if sx < cx else -1), (1 if sy < (y0 + y1) / 2 else -1)
        keep("book", box("corner", min(sx - dx * 0.012, sx + dx * 0.24), min(sy - dy * 0.012, sy + dy * 0.24), max(sx - dx * 0.012, sx + dx * 0.24), max(sy - dy * 0.012, sy + dy * 0.24), 0.0, 0.066, BRASS, 0.015))
    def z_at(d):  # d: 0 at the gutter, 1 at the page's outer edge
        return 0.075 + 0.23 * (1 - math.exp(-d * 16)) * (1 - 0.55 * d ** 1.6)
    for side in (-1, 1):
        w = (cx - x0) if side < 0 else (x1 - cx)
        for layer in range(5):  # the block, then the top leaf, each a little short of the one under it
            inset = 0.075 - layer * 0.0 - (4 - layer) * 0.0 + (layer * 0.012 if layer < 4 else 0.045)
            nx, ny = 46, 34
            verts, faces, edge = [], [], []
            for j in range(ny + 1):
                for i in range(nx + 1):
                    d, v = i / nx, j / ny
                    x = cx + side * d * (w - inset)
                    y = y0 + inset * 0.6 + (y1 - y0 - inset * 1.2) * v
                    k = 0.35 + 0.16 * layer
                    z = 0.055 + (z_at(d) - 0.055) * k + (0.006 * noise.noise(Vector((x * 1.2, y * 1.2, layer))) if layer == 4 else 0)
                    if layer == 4 and d > 0.82:  # the top leaf lifts a little at its lower corner
                        z += 0.05 * ((d - 0.82) / 0.18) ** 2 * max(0, v - 0.55) / 0.45
                    verts.append((x, -y, z))
                    edge.append(max(0, 1 - min((1 - d) * w, v * (y1 - y0), (1 - v) * (y1 - y0)) / 0.22) * 0.9 + 0.75 * math.exp(-d * 13))
            for j in range(ny):
                for i in range(nx):
                    a = j * (nx + 1) + i
                    q = (a, a + 1, a + nx + 2, a + nx + 1)
                    faces.append(q if side < 0 else q[::-1])
            me = bpy.data.meshes.new("leaf")
            me.from_pydata(verts, [], faces)
            at = me.attributes.new("edge", "FLOAT", "POINT")
            at.data.foreach_set("value", edge)
            me.update()
            ob = link(me, "leaf", PAGE)
            m = ob.modifiers.new("t", "SOLIDIFY")
            m.thickness, m.offset = (0.05 if layer < 4 else 0.008), -1
            keep("book", ob)
    # the marker
    pts = [P(cx + 0.02, y0 + 0.02, 0.10), P(cx + 0.03, y0 + 0.9, 0.13), P(cx + 0.02, y1 - 0.3, 0.13), P(cx + 0.06, y1 + 0.05, 0.10), P(cx + 0.18, y1 + 0.26, 0.02)]
    rb = tube("marker", pts, 0.028, CORD)
    keep("book", rb)


def make_compass(x, y, r, dial):
    keep("compass", lathe("case", [(0.0, 0.0), (r * 0.97, 0.0), (r, 0.03), (r, 0.16), (r * 0.975, 0.2), (r * 0.9, 0.205), (r * 0.875, 0.18), (r * 0.87, 0.10), (0.0, 0.10)], BRASS, P(x, y, 0.01), 96))
    n = 72
    verts, faces, uvs = [(0, 0, 0)], [], [(0.5, 0.5)]
    for s in range(n):
        a = 2 * math.pi * s / n
        verts.append((r * 0.872 * math.cos(a), r * 0.872 * math.sin(a), 0))
        uvs.append((0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
    for s in range(n):
        faces.append((0, 1 + s, 1 + (s + 1) % n))
    me = bpy.data.meshes.new("dial")
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new()
    for lp in me.loops:
        uv.data[lp.index].uv = uvs[lp.vertex_index]
    me.update()
    d = link(me, "dial", picture("dial", dial, 0.55))
    d.location = P(x, y, 0.125)
    keep("compass", d)
    a = math.radians(-24)
    for sgn, mat, ln in ((1, WAX, 0.70), (-1, STEEL, 0.62)):
        bm = bmesh.new()
        dirv, nrm = Vector((-math.sin(a), math.cos(a), 0)) * sgn, Vector((math.cos(a), math.sin(a), 0))
        c = P(x, y, 0.17)
        vs = [bm.verts.new(c + nrm * r * 0.085), bm.verts.new(c + dirv * r * ln), bm.verts.new(c - nrm * r * 0.085), bm.verts.new(c + Vector((0, 0, 0.022)))]
        bm.faces.new((vs[0], vs[1], vs[3]))
        bm.faces.new((vs[1], vs[2], vs[3]))
        me = bpy.data.meshes.new("needle")
        bm.to_mesh(me)
        bm.free()
        keep("compass", link(me, "needle", mat, smooth=False))
    keep("compass", lathe("pin", [(0.03, 0), (0.03, 0.03), (0.0, 0.045)], BRASS, P(x, y, 0.18), 20))
    glass = bpy.data.materials.new("lens")
    glass.use_nodes = True
    b = glass.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Transmission Weight"].default_value, b.inputs["IOR"].default_value = 0.02, 1.0, 1.12
    g = lathe("lens", [(r * 0.88, 0.0), (r * 0.7, 0.03), (r * 0.4, 0.05), (0.0, 0.055)], glass, P(x, y, 0.2), 64)
    g.visible_shadow = False
    keep("compass", g)
    ring = [P(x + (r + 0.13) * math.sin(0.5) + 0.12 * math.cos(q), y - (r + 0.13) * math.cos(0.5) + 0.12 * math.sin(q), 0.07) for q in [k * math.pi / 5 for k in range(10)]]
    keep("compass", tube("loop", ring, 0.022, BRASS, cyclic=True))


def make_chest(x, y, s=1.0):
    """An iron-bound chest, tipped towards the reader so that its front shows."""
    parts = []
    w, d, h = 1.75, 1.05, 0.72
    def bx(n, a, b, c, e, f, g, m, bev=0.02): parts.append(box(n, a, b, c, e, f, g, m, bev))
    for k in range(3):
        bx("front", -w / 2, d / 2 - 0.06, w / 2, d / 2, h * k / 3 + 0.004, h * (k + 1) / 3 - 0.004, WALNUT)
        bx("back", -w / 2, -d / 2, w / 2, -d / 2 + 0.06, h * k / 3, h * (k + 1) / 3, WALNUT)
        for sx in (-w / 2, w / 2 - 0.06):
            bx("side", sx, -d / 2 + 0.06, sx + 0.06, d / 2 - 0.06, h * k / 3, h * (k + 1) / 3, WALNUT)
    # the lid: a shallow barrel of boards
    n = 6
    for k in range(n):
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        am = (a0 + a1) / 2
        yy, zz = -math.cos(am) * d / 2, h + 0.02 + math.sin(am) * 0.30
        ob = box("stave", -w / 2 - 0.02, -0.13, w / 2 + 0.02, 0.13, -0.035, 0.035, WALNUT, 0.018)
        slope = math.atan2(math.cos(am) * 0.30, math.sin(am) * d / 2)
        ob.rotation_euler = (-slope, 0, 0)
        ob.location = (0, -yy, zz)
        parts.append(ob)
    for bxw in (-0.62, 0.62):
        pts = [Vector((bxw, math.cos(math.pi * q / 14) * (d / 2 + 0.03), h + 0.03 + math.sin(math.pi * q / 14) * 0.335)) for q in range(15)]
        for off in (-0.05, 0.0, 0.05):
            parts.append(tube("band", [p + Vector((off, 0, 0)) for p in pts], 0.03, IRON))
        bx("strap", bxw - 0.075, d / 2 - 0.02, bxw + 0.075, d / 2 + 0.03, 0.0, h, IRON, 0.012)
        for zz in (0.1, 0.36, 0.62):
            nb = lathe("stud", [(0.036, 0), (0.03, 0.02), (0, 0.03)], BRASS, Vector((bxw, -(d / 2 + 0.03), zz)), 14, tilt=(math.pi / 2, 0, 0))
            parts.append(nb)
    bx("rim", -w / 2 - 0.03, d / 2 - 0.03, w / 2 + 0.03, d / 2 + 0.03, h - 0.03, h + 0.04, IRON, 0.012)
    bx("lock", -0.16, d / 2, 0.16, d / 2 + 0.06, h - 0.30, h + 0.06, BRASS, 0.02)
    parts.append(lathe("hole", [(0.0, 0.012), (0.034, 0.012), (0.036, 0)], INKGLASS, Vector((0, -(d / 2 + 0.06), h - 0.14)), 20, tilt=(math.pi / 2, 0, 0)))
    root = bpy.data.objects.new("chest", None)
    scene.collection.objects.link(root)
    for p in parts:
        p.parent = root
    root.rotation_euler = (math.radians(-50), 0, math.radians(-6))
    root.scale = (s,) * 3
    root.location = P(x, y, 0.36 * s)
    keep("chest", *parts)


def make_quill(x, y):
    """An inkwell and a pen lying by it."""
    keep("quill", lathe("well", [(0.0, 0.0), (0.24, 0.0), (0.27, 0.05), (0.26, 0.2), (0.16, 0.27), (0.13, 0.33), (0.155, 0.36), (0.12, 0.36), (0.10, 0.28), (0.0, 0.26)], INKGLASS, P(x, y, 0.0), 56))
    keep("quill", lathe("collar", [(0.158, 0.30), (0.17, 0.32), (0.17, 0.35), (0.155, 0.37)], BRASS, P(x, y, 0.0), 48))
    a, b = P(x + 0.35, y + 0.42, 0.03), P(x + 1.5, y - 0.75, 0.16)
    n = 40
    mid = a.lerp(b, 0.5) + Vector((0.13, 0.14, 0.05))
    def at(t): return a * (1 - t) ** 2 + mid * 2 * t * (1 - t) + b * t * t
    keep("quill", tube("shaft", [at(k / 8) for k in range(9)], 0.017, CANDLE, taper=[0.7, 1, 1, 1, .9, .8, .6, .45, .2]))
    verts, faces = [], []
    for k in range(n + 1):
        t = 0.24 + 0.76 * k / n
        p, q = at(t), at(min(1, t + 0.01)) if t < 0.99 else at(1.0)
        dirv = (at(min(1, t + 0.02)) - at(t - 0.02)).normalized()
        nr = Vector((-dirv.y, dirv.x, 0))
        f = math.sin(min(1, k / n * 1.02) * math.pi) ** 0.5
        wl = 0.17 * f * (1 + 0.10 * noise.noise(Vector((k * 0.9, 0, 0))))
        wr = 0.09 * f * (1 + 0.16 * noise.noise(Vector((k * 1.1, 5, 0))))
        for off, up in ((wl, 0.035), (wl * 0.5, 0.045), (0, 0.02), (-wr * 0.5, 0.04), (-wr, 0.03)):
            verts.append(p + nr * off - dirv * abs(off) * 0.55 + Vector((0, 0, up)))
    for k in range(n):
        for i in range(4):
            q = k * 5 + i
            faces.append((q, q + 1, q + 6, q + 5))
    me = bpy.data.meshes.new("vane")
    me.from_pydata(verts, [], faces)
    me.update()
    keep("quill", link(me, "vane", FEATHER))


def make_coins(x, y):
    spots = [(0, 0, 0), (0.03, 0.02, 1), (-0.01, 0.03, 2), (0.34, 0.12, 0), (0.33, 0.1, 1), (0.12, 0.36, 0), (-0.32, 0.22, 0), (0.62, 0.38, 0)]
    for dx, dy, k in spots:
        keep("coins", lathe("coin", [(0.0, 0.0), (0.135, 0.0), (0.14, 0.012), (0.14, 0.03), (0.126, 0.036), (0.118, 0.028), (0.05, 0.028), (0.045, 0.036), (0.0, 0.036)],
                            BRASS if (dx * 7 + k) % 2 < 1.2 else IRON, P(x + dx, y + dy, 0.036 * k), 40, tilt=(R.uniform(-0.05, 0.05), R.uniform(-0.05, 0.05), 0)))


def lean(objs, x, y, deg, turn=0.0, lift=0.0):
    """Tip a thing that was modelled standing at (x, y) towards the reader."""
    root = bpy.data.objects.new("lean", None)
    scene.collection.objects.link(root)
    for o in objs:
        o.location = o.location - P(x, y)
        o.parent = root
    root.location = P(x, y, lift)
    root.rotation_euler = (math.radians(-deg), 0, math.radians(turn))
    return objs


def make_kit():
    """What the chest gives: each stands on the table once it is owned."""
    # the brass bell
    prof = [(0.27, 0.0), (0.275, 0.02), (0.25, 0.06), (0.205, 0.16), (0.18, 0.30), (0.15, 0.40), (0.07, 0.45), (0.05, 0.47)]
    keep("bell", *lean([lathe("bell", prof, BRASS, P(0.5, 0.5, 0.0), 56), lathe("handle", [(0.045, 0.46), (0.035, 0.52), (0.05, 0.60), (0.06, 0.68), (0.045, 0.74), (0.0, 0.76)], WALNUT, P(0.5, 0.5, 0), 32)], 0.5, 0.62, 52, -8, 0.22))
    # the sandglass, lying on its side
    g = bpy.data.materials.new("bulb")
    g.use_nodes = True
    b = g.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Transmission Weight"].default_value, b.inputs["IOR"].default_value = 0.03, 0.96, 1.25
    b.inputs["Base Color"].default_value = (0.9, 0.95, 0.9, 1)
    sand = simple("sand", srgb("#c99848"), rough=0.9, noise_scale=30, vary=0.2)
    root = bpy.data.objects.new("glassroot", None)
    scene.collection.objects.link(root)
    prof = []
    for k in range(25):
        q = k / 24 * 2 - 1
        prof.append((0.035 + 0.17 * math.sin(min(1, abs(q) * 1.15) * math.pi * 0.62) ** 1.1, q * 0.36))
    ps = [lathe("bulb", prof, g, (0, 0, 0), 48), lathe("sand1", [(0, -0.345), (0.15, -0.34), (0.165, -0.26), (0.12, -0.2), (0.0, -0.13)], sand, (0, 0, 0), 40),
          lathe("sand2", [(0.0, 0.03), (0.06, 0.12), (0.13, 0.2), (0.0, 0.215)], sand, (0, 0, 0), 40)]
    for z in (-0.42, 0.38):
        ps.append(lathe("cap", [(0, z), (0.25, z), (0.26, z + 0.02), (0.25, z + 0.045), (0, z + 0.045)], WALNUT, (0, 0, 0), 48))
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        ps.append(tube("post", [Vector((0.21 * math.cos(a), 0.21 * math.sin(a), -0.4)), Vector((0.21 * math.cos(a), 0.21 * math.sin(a), 0.0)), Vector((0.21 * math.cos(a), 0.21 * math.sin(a), 0.4))], 0.02, BRASS))
    for p in ps:
        p.parent = root
    root.rotation_euler = (math.radians(62), 0, math.radians(-14))
    root.location = P(0.5, 0.55, 0.30)
    keep("glass", *ps)
    # the kettle, from above
    kb = [(0.0, 0.0), (0.30, 0.0), (0.40, 0.08), (0.44, 0.2), (0.40, 0.33), (0.28, 0.42), (0.23, 0.44), (0.23, 0.46), (0.2, 0.47), (0.1, 0.50), (0.0, 0.51)]
    keep("kettle", lathe("kettle", kb, IRON, P(0.7, 0.75, 0.0), 64), lathe("kknob", [(0.03, 0.5), (0.03, 0.54), (0.06, 0.57), (0.05, 0.62), (0, 0.63)], BRASS, P(0.7, 0.75, 0), 28))
    keep("kettle", tube("spout", [P(1.05, 0.6, 0.18), P(1.25, 0.52, 0.24), P(1.34, 0.46, 0.40)], 0.07, IRON, taper=[1.4, 0.9, 0.65]))
    keep("kettle", tube("bail", [P(0.7 + 0.36 * math.cos(q), 0.75 + 0.30 * math.sin(q) * 0.25 - 0.06, 0.38 + 0.42 * math.sin(q)) for q in [k * math.pi / 8 for k in range(9)]], 0.024, IRON))
    # a bunch of dried herbs, tied
    for k in range(26):
        a = R.uniform(-0.42, 0.42)
        L = R.uniform(0.7, 1.15)
        z = R.uniform(0.03, 0.16)
        sx, sy = 0.35, 0.62
        end = P(sx + L * math.cos(a), sy + L * math.sin(a) * 0.8, z + 0.02)
        keep("herbs", tube("stem", [P(sx - 0.24, sy - a * 0.12, z), P(sx, sy, 0.08), P(sx + L * 0.5 * math.cos(a * 0.7), sy + L * 0.5 * math.sin(a * 0.7) * 0.8, z + 0.04), end], 0.009, HERB))
        for q in range(7):
            t = 0.45 + q * 0.085
            c = P(sx, sy, 0.08).lerp(end, t) + Vector((R.uniform(-0.03, 0.03), R.uniform(-0.03, 0.03), 0.02))
            lf = lathe("leaf", [(0, -0.055), (0.018, -0.02), (0.02, 0.015), (0, 0.06)], HERB, c, 8, tilt=(R.uniform(0, 3), R.uniform(0, 3), R.uniform(0, 6)))
            keep("herbs", lf)
    keep("herbs", tube("tie", [P(0.33 + 0.02 * k, 0.62 + 0.09 * math.sin(k * 2.2), 0.08 + 0.09 * math.cos(k * 2.2)) for k in range(12)], 0.016, CORD))
    # the storm lantern
    LX, LY = 0.75, 0.8
    keep("lamp", lathe("base", [(0, 0), (0.34, 0), (0.36, 0.04), (0.33, 0.12), (0.2, 0.16), (0.2, 0.2)], BRASS, P(LX, LY, 0), 56))
    keep("lamp", lathe("cap", [(0.16, 0.72), (0.25, 0.70), (0.26, 0.74), (0.17, 0.84), (0.09, 0.90), (0.09, 0.96), (0.0, 0.97)], BRASS, P(LX, LY, 0), 56))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        keep("lamp", tube("cage", [P(LX + 0.27 * math.cos(a), LY + 0.27 * math.sin(a), 0.1), P(LX + 0.33 * math.cos(a), LY + 0.33 * math.sin(a), 0.42), P(LX + 0.24 * math.cos(a), LY + 0.24 * math.sin(a), 0.73)], 0.014, BRASS))
    keep("lamp", lathe("pane", [(0.2, 0.18), (0.27, 0.32), (0.27, 0.5), (0.18, 0.72)], g, P(LX, LY, 0), 48))
    lf = lathe("lflame", [(0.0, 0.0), (0.06, 0.05), (0.08, 0.13), (0.05, 0.24), (0.0, 0.34)], FLAME, P(LX, LY, 0.24), 20)
    lf.visible_shadow = False
    keep("lamp", lf)
    lean(groups["lamp"], LX, LY, 48, 6, 0.28)
    # a stick of wax and the company's stamp
    keep("wax", box("stick", 0.12, 0.40, 1.0, 0.54, 0.0, 0.12, WAX, 0.03))
    keep("wax", lathe("stamp", [(0.0, 0.0), (0.13, 0.0), (0.135, 0.05), (0.07, 0.1), (0.05, 0.2), (0.075, 0.34), (0.06, 0.42), (0, 0.44)], BRASS, P(0.55, 0.86, 0.12), 40, tilt=(math.radians(74), 0, math.radians(70))))


def make_bowl(x, y, r=0.54):
    """A dark glazed bowl of black water: the way into Reflection. The lights on it are the page's own (table.js)."""
    glaze = simple("glaze", (0.020, 0.017, 0.016), rough=0.24, noise_scale=9, vary=0.5, bump=0.12, coat=0.6)
    rim = simple("bowlrim", (0.34, 0.19, 0.085), rough=0.36, metal=0.9, noise_scale=14, vary=0.5, bump=0.18)

    def deep(t, b, out):
        b.inputs["Base Color"].default_value = (0.0018, 0.0026, 0.0034, 1)
        b.inputs["Roughness"].default_value = 0.035
        b.inputs["Specular IOR Level"].default_value = 0.7
        co = coords(t, (1, 1, 1))
        w = N(t, "ShaderNodeTexWave", i_Scale=1.35, i_Distortion=2.2, i_Detail=2.0)
        w.wave_type = "RINGS"
        w.rings_direction = "Z"
        t.links.new(co.outputs[0], w.inputs["Vector"])
        bp = N(t, "ShaderNodeBump", i_Strength=0.22, i_Distance=0.02)
        t.links.new(w.outputs[0], bp.inputs["Height"])
        t.links.new(bp.outputs[0], b.inputs["Normal"])
    water = material("blackwater", deep)
    out = [(0.0, 0.0), (0.24, 0.0), (0.26, 0.03), (0.40, 0.10), (0.50, 0.22), (0.545, 0.33)]
    lip = [(0.545, 0.33), (0.552, 0.348), (0.545, 0.366), (0.525, 0.372), (0.508, 0.362), (0.500, 0.345)]
    inside = [(0.500, 0.345), (0.465, 0.24), (0.40, 0.14), (0.25, 0.08), (0.0, 0.07)]
    k = r / 0.552
    for name, prof, mat in (("bowlout", out, glaze), ("bowllip", lip, rim), ("bowlin", inside, glaze)):
        keep("bowl", lathe(name, prof, mat, P(x, y, 0.0), 96, scale=k))
    keep("bowl", lathe("bowlwater", [(0.478, 0.282), (0.30, 0.2815), (0.0, 0.281)], water, P(x, y, 0.0), 96, scale=k))


def make_things():
    keep("sheet", sheet("order", 0.0, 0.0, 4.30, 4.46, PARCH, seed=3, ragged=0.045, lift=0.16, curl=(0.4, 1.0, 1.2, 0.8)))
    keep("sheet", *make_dagger(3.55, 0.10, turn=-0.30, s=0.95))
    keep("slip", sheet("slip", 0.0, 0.0, 4.50, 0.94, PARCH, seed=11, ragged=0.03, lift=0.08, curl=(0.5, 1, 0.7, 1)))
    keep("report", sheet("report", 0.0, 0.0, 6.6, 4.9, PARCH, seed=17, ragged=0.045, lift=0.16, curl=(0.7, 1.0, 1.2, 0.9)))
    keep("report", *make_dagger(5.75, 0.12, turn=-0.30, s=0.95))
    keep("note", sheet("note", 0.0, 0.0, 4.6, 1.9, PARCH2, seed=23, ragged=0.03, lift=0.10, curl=(1, 0.6, 1, 0.6)))
    keep("bill", sheet("bill", 0.0, 0.0, 3.94, 5.96, PARCH, seed=37, ragged=0.04, lift=0.14, curl=(0.3, 0.5, 1.2, 0.9)))  # Dagmar's, on the stall (stall.py)
    make_letter("letter", 0.0, 0.0, 2.50, 1.86)
    keep("letter_open", sheet("letter_open", 0.0, 0.0, 2.50, 1.86, PARCH2, seed=31, ragged=0.014, lift=0.10, curl=(0.6, 1.0, 1.0, 0.7)))
    keep("map", sheet("map", 0.0, 0.0, 2.05, 1.86, VELLUM, seed=29, ragged=0.05, lift=0.22, curl=(1.1, 0.5, 1.1, 0.7)))
    make_book(0.12, 0.12, 4.56, 2.80)


# ------------------------------------------------------------------ camera, light, render
def dial_png(path):
    """The compass card, drawn here."""
    import cairosvg
    marks = "".join('<path d="M0 -%d V-%d" transform="rotate(%d)" stroke="#2a1a10" stroke-width="%s"/>' % (236, 222 if k % 9 else 206, k * 5, 2 if k % 9 else 4) for k in range(72))
    rose = "".join('<g transform="rotate(%d)"><path d="M0 -%d L%d -%d L0 0z" fill="%s"/><path d="M0 -%d L-%d -%d L0 0z" fill="%s"/></g>' % (a, L, w, w, c1, L, w, w, c2)
                   for a, L, w, c1, c2 in [(45 + 90 * k, 128, 22, "#6d4a2a", "#caa873") for k in range(4)] + [(90 * k, 186, 30, "#23150c", "#a4562c") for k in range(4)])
    letters = "".join('<text x="0" y="-190" transform="rotate(%d)" font-family="Georgia" font-weight="bold" font-size="40" text-anchor="middle" fill="#2a1a10">%s</text>' % (90 * k, s) for k, s in enumerate("NESW"))
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-256 -256 512 512"><rect x="-256" y="-256" width="512" height="512" fill="#e2cf9f"/><circle r="250" fill="none" stroke="#2a1a10" stroke-width="5"/><circle r="200" fill="none" stroke="#2a1a10" stroke-width="2"/>%s%s%s<circle r="14" fill="#23150c"/></svg>' % (marks, rose, letters)
    cairosvg.svg2png(svg.encode(), write_to=path, output_width=768)


def setup():
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.samples, cy.use_denoising, cy.denoiser = args.samples, True, "OPENIMAGEDENOISE"
    cy.use_adaptive_sampling, cy.adaptive_threshold = True, 0.02
    cy.max_bounces, cy.caustics_reflective, cy.caustics_refractive = 6, False, False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.38
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    cam = bpy.data.cameras.new("cam")
    ob = bpy.data.objects.new("cam", cam)
    scene.collection.objects.link(ob)
    dist = 34.0
    cam.sensor_width, cam.lens = 36, 36 * dist / VIEW_W
    ob.location = (CX, CY, dist)
    scene.camera = ob
    scene.render.resolution_x, scene.render.resolution_y = int(VIEW_W * 100 * args.scale), int(VIEW_H * 100 * args.scale)
    w = bpy.data.worlds.new("w")
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.30, 0.36, 0.48, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.10
    def area(name, at, look, size, power, col):
        l = bpy.data.lights.new(name, "AREA")
        l.energy, l.size, l.color, l.shape = power, size, col, "DISK"
        o = bpy.data.objects.new(name, l)
        scene.collection.objects.link(o)
        o.location = at
        o.rotation_euler = (look - at).to_track_quat("-Z", "Y").to_euler()
        return o
    # a lantern hung over the table, up and to the left; the cold from the tent's mouth on the other side
    area("key", P(4.6, -0.9, 7.2), P(6.8, 3.2, 0), 1.5, 1500, (1.0, 0.68, 0.38))
    area("reader", P(5.5, 13.0, 6.5), P(6.4, 3.4, 0), 5.0, 420, (1.0, 0.80, 0.58))
    area("fill", P(17.5, -3.5, 8.0), P(8, 3, 0), 6.0, 260, (0.48, 0.62, 1.0))


def shadow_floor():
    f = box("floor", -30, -30, 40, 40, -0.2, 0.0, simple("floor", (0.05, 0.03, 0.02), rough=0.8, vary=0.0, bump=0.0), 0)
    f.is_shadow_catcher = True
    return f


def render(name, at=None):
    """One picture. Things are modelled near the origin and moved to `at` (page px / 100) so the light falls as it will on the table."""
    for obs in groups.values():
        for o in obs:
            o.hide_render = True
    shown = groups[name]
    roots = {o.parent or o for o in shown}
    if at:
        for o in roots:
            o.location = o.location + P(*at)
    bpy.context.view_layer.update()
    for o in shown:
        o.hide_render = False
    floor.hide_render = name in ("table",)
    scene.render.film_transparent = name != "table"
    bpy.context.view_layer.update()
    if name != "table":
        xs, ys = [], []
        dg = bpy.context.evaluated_depsgraph_get()
        for o in shown:
            for c in o.evaluated_get(dg).bound_box:
                v = o.matrix_world @ Vector(c)
                xs.append(v.x)
                ys.append(-v.y)
        x0, x1, y0, y1 = min(xs) - 0.8, max(xs) + 1.25, min(ys) - 0.8, max(ys) + 1.35  # room for the shadow
        ox, oy = CX - VIEW_W / 2, -CY - VIEW_H / 2
        rd = scene.render
        rd.use_border, rd.use_crop_to_border = True, True
        rd.border_min_x, rd.border_max_x = max(0, (x0 - ox) / VIEW_W), min(1, (x1 - ox) / VIEW_W)
        rd.border_min_y, rd.border_max_y = max(0, 1 - (y1 - oy) / VIEW_H), min(1, 1 - (y0 - oy) / VIEW_H)
        px = [ox + rd.border_min_x * VIEW_W, oy + (1 - rd.border_max_y) * VIEW_H, ox + rd.border_max_x * VIEW_W, oy + (1 - rd.border_min_y) * VIEW_H]
        a = at or (0, 0)
        with open(os.path.join(args.out, name + ".txt"), "w") as fh:  # where the picture's corner is, from the thing's own corner, in page px
            fh.write("%.2f %.2f %.2f %.2f" % ((px[0] - a[0]) * 100, (px[1] - a[1]) * 100, (px[2] - px[0]) * 100, (px[3] - px[1]) * 100))
    else:
        scene.render.use_border = False
    scene.render.filepath = os.path.join(args.out, name + ".png")
    bpy.ops.render.render(write_still=True)
    if at:
        for o in roots:
            o.location = o.location - P(*at)


# where each thing lies (page px / 100); the page may move them a little, the light is made for here
PLACE = {"sheet": (3.70, 0.20), "slip": (8.20, 2.26), "report": (4.4, 0.4), "note": (8.1, 0.3), "bill": (4.4, 0.12), "letter": (8.20, 0.14), "letter_open": (8.20, 0.14), "map": (10.70, 0.14),
         "book": (8.12, 3.20), "compass": (11.9, 1.2), "chest": (3.8, 4.55), "candle": (6.6, 4.9), "quill": (12.9, 2.4), "coins": (6.0, 5.6),
         "bell": (2.2, 5.0), "glass": (2.9, 5.0), "kettle": (13.0, 4.2), "herbs": (12.9, 0.3), "lamp": (7.4, 0.2), "wax": (13.0, 5.4), "bowl": (6.92, 2.85)}


def main():
    global floor
    setup()
    make_table()
    dial_png(os.path.join(args.out, "_dial.png"))
    make_things()
    make_candle(0.7, 0.7)
    make_compass(0.6, 0.7, 0.42, os.path.join(args.out, "_dial.png"))
    make_chest(1.1, 0.85)
    make_quill(0.4, 1.0)
    make_coins(0.5, 0.3)
    make_kit()
    make_bowl(0.56, 0.56)
    floor = shadow_floor()
    for name in ["table"] + list(PLACE):
        if only and name not in only:
            continue
        render(name, PLACE.get(name))
        print("rendered", name, flush=True)


if __name__ == "__main__":
    main()
