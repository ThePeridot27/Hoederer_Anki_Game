"""Models the places of the Reflection and bakes them: one stretch ("bay") per word, repeated along a corridor.

    python places.py OUT KIND VARIANT [--size 2048] [--light 1024] [--samples 64]

KIND: hall | station | office | library (the medic's shelf).  VARIANT: 0 unfinished (a word not met yet), 1 plain, 2 lived in (a word held for long).
Every lamp is baked on its own: what the lamp of this bay and those of two bays before and after throw on it, plus the
light of a dim sky from everywhere. The page adds them up, so each word's lamp can be dimmed by itself and still lights
the walls the way real light does. Needs bpy. Nothing is downloaded.
"""
import argparse, json, math, os, random, struct, sys, time
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector

ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("kind"); ap.add_argument("variant", type=int)
ap.add_argument("--size", type=int, default=2048); ap.add_argument("--light", type=int, default=512)
ap.add_argument("--samples", type=int, default=64); ap.add_argument("--look", action="store_true"); ap.add_argument("--recolour", action="store_true")
A = ap.parse_args()
os.makedirs(A.out, exist_ok=True)
R = random.Random({"hall": 3, "station": 5, "office": 8, "library": 13}[A.kind] * 10 + A.variant)
DIM = {"hall": (2.4, 3.6, 3.1), "station": (5.4, 4.8, 4.3), "office": (5.6, 4.2, 3.0), "library": (4.4, 4.2, 3.5)}[A.kind]
W, L, H = DIM
LAMP = {"hall": (0, 0, 2.52), "station": (0, 0, 3.05), "office": (0, 0, 2.5), "library": (0, 0, 2.62)}[A.kind]

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = A.samples; S.cycles.use_denoising = True
S.cycles.max_bounces = 6; S.cycles.diffuse_bounces = 5; S.cycles.caustics_reflective = False; S.cycles.caustics_refractive = False


def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


MATS = {}


def mat(name, col, col2=None, scale=4.0, vary=.5, stretch=(1, 1, 1), pattern=None, grime=.55, spots=0.0):
    """Paint, wood, tile...: a colour wandering to a second one, darker in the corners, with an optional pattern."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; K = nt.links; b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = .8
    geo = N.new("ShaderNodeNewGeometry"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch
    K.new(geo.outputs["Position"], mp.inputs["Vector"])
    no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale; no.inputs["Detail"].default_value = 9; no.inputs["Roughness"].default_value = .62
    K.new(mp.outputs[0], no.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = .5 - vary / 2.4; rp.color_ramp.elements[1].position = .5 + vary / 2.4
    rp.color_ramp.elements[0].color = (*hexc(col2 or col), 1); rp.color_ramp.elements[1].color = (*hexc(col), 1)
    K.new(no.outputs[0], rp.inputs[0]); out = rp.outputs[0]

    def mix(a, bcol, fac, mode="MIX"):
        x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = mode
        cs = [i for i in x.inputs if i.type == "RGBA"]; K.new(a, cs[0])
        if hasattr(bcol, "links"): K.new(bcol, cs[1])
        else: cs[1].default_value = (*bcol, 1)
        f = [i for i in x.inputs if i.type == "VALUE"][0]
        if hasattr(fac, "links"): K.new(fac, f)
        else: f.default_value = fac
        return [o for o in x.outputs if o.type == "RGBA"][0]

    def math_(op, a, c, clamp=False):
        x = N.new("ShaderNodeMath"); x.operation = op; x.use_clamp = clamp
        for i, v in enumerate((a, c)):
            if hasattr(v, "links"): K.new(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    if pattern:
        out = pattern(N, K, geo.outputs["Position"], out, mix, math_)
    if spots:
        n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = .8; n2.inputs["Detail"].default_value = 5; n2.inputs["Roughness"].default_value = .55; n2.inputs["Distortion"].default_value = .25
        K.new(geo.outputs["Position"], n2.inputs["Vector"])
        damp = math_("MULTIPLY", math_("SUBTRACT", n2.outputs[0], .56), 9.0, True)  # damp soaks in: soft inside, a faint line where it dried
        out = mix(out, hexc("#7a6644"), math_("MULTIPLY", damp, spots * .55))
        line = math_("SUBTRACT", 1.0, math_("MULTIPLY", math_("ABSOLUTE", math_("SUBTRACT", n2.outputs[0], .585), 0), 60.0, True), True)
        out = mix(out, hexc("#57442a"), math_("MULTIPLY", line, spots * .38))
    if grime and A.look:
        ao = N.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = .28; ao.samples = 8
        dirt = math_("MULTIPLY", math_("SUBTRACT", 1.0, math_("POWER", ao.outputs["AO"], 1.6)), grime, True)
        out = mix(out, hexc("#1c1813"), dirt)
    K.new(out, b.inputs["Base Color"])
    MATS[name] = m
    return m


def tiles(sx, sy, line="#3a352c", joint=.05, axes="xy", check=None, offset=False, shade=.18):
    """A grid of tiles or bricks along two axes, each tile a little different from the next."""
    def f(N, K, pos, out, mix, M):
        sep = N.new("ShaderNodeSeparateXYZ"); K.new(pos, sep.inputs[0])
        g = {"x": sep.outputs[0], "y": sep.outputs[1], "z": sep.outputs[2]}
        if axes == "wall":  # whichever of x and y runs along the wall
            nrm = N.new("ShaderNodeNewGeometry"); s2 = N.new("ShaderNodeSeparateXYZ"); K.new(nrm.outputs["Normal"], s2.inputs[0])
            side = M("GREATER_THAN", M("ABSOLUTE", s2.outputs[0], 0), .5)
            u = M("ADD", M("MULTIPLY", g["y"], side), M("MULTIPLY", g["x"], M("SUBTRACT", 1.0, side))); v = g["z"]
        else:
            u, v = g[axes[0]], g[axes[1]]
        u, v = M("DIVIDE", M("ADD", u, 40 * sx), sx), M("DIVIDE", M("ADD", v, 40 * sy), sy)
        if offset:
            u = M("ADD", u, M("MULTIPLY", M("MODULO", M("FLOOR", v, 0), 2), .5))
        iu, iv = M("FLOOR", u, 0), M("FLOOR", v, 0); fu, fv = M("SUBTRACT", u, iu), M("SUBTRACT", v, iv)
        if check:
            odd = M("MODULO", M("ADD", iu, iv), 2)
            out = mix(out, hexc(check), M("MULTIPLY", odd, .93))
        w = N.new("ShaderNodeTexWhiteNoise"); w.noise_dimensions = "2D"; cb = N.new("ShaderNodeCombineXYZ"); K.new(iu, cb.inputs[0]); K.new(iv, cb.inputs[1]); K.new(cb.outputs[0], w.inputs["Vector"])
        out = mix(out, (0, 0, 0), M("MULTIPLY", w.outputs["Value"], shade))
        eu = M("MINIMUM", fu, M("SUBTRACT", 1.0, fu)); ev = M("MINIMUM", fv, M("SUBTRACT", 1.0, fv))
        edge = M("LESS_THAN", M("MINIMUM", M("MULTIPLY", eu, sx), M("MULTIPLY", ev, sy)), joint * min(sx, sy))
        return mix(out, hexc(line), M("MULTIPLY", edge, .85))
    return f


def weave(a, b, half):
    def f(N, K, pos, out, mix, M):
        sep = N.new("ShaderNodeSeparateXYZ"); K.new(pos, sep.inputs[0]); x, y = sep.outputs[0], sep.outputs[1]
        fr = lambda v: M("SUBTRACT", v, M("FLOOR", v, 0))
        u, v = fr(M("ADD", M("DIVIDE", x, .30), 40.5)), fr(M("ADD", M("DIVIDE", y, .30), 40.5))
        d = M("ADD", M("ABSOLUTE", M("SUBTRACT", u, .5), 0), M("ABSOLUTE", M("SUBTRACT", v, .5), 0))
        out = mix(out, hexc(a), M("MULTIPLY", M("LESS_THAN", M("ABSOLUTE", M("SUBTRACT", d, .33), 0), .045), .7))
        out = mix(out, hexc(b), M("MULTIPLY", M("LESS_THAN", d, .13), .8))
        e = M("ABSOLUTE", x, 0)
        return mix(out, hexc(a), M("MULTIPLY", M("LESS_THAN", M("ABSOLUTE", M("SUBTRACT", e, half - .07), 0), .014), .8))
    return f


def stripes(col, period, width):
    def f(N, K, pos, out, mix, M):
        sep = N.new("ShaderNodeSeparateXYZ"); K.new(pos, sep.inputs[0])
        u = M("DIVIDE", M("ADD", sep.outputs[1], 40 * period), period); fr = M("SUBTRACT", u, M("FLOOR", u, 0))
        return mix(out, hexc(col), M("MULTIPLY", M("LESS_THAN", fr, width), .5))
    return f


PARTS = []


def add(bm, m, smooth=False, bevel=0.0):
    me = bpy.data.meshes.new("p"); bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("p", me); S.collection.objects.link(o); me.materials.append(m)
    if bevel:
        mod = o.modifiers.new("b", "BEVEL"); mod.width = bevel; mod.segments = 1; mod.limit_method = "ANGLE"
    for p in me.polygons: p.use_smooth = smooth
    PARTS.append(o); return o


def box(m, x0, y0, z0, x1, y1, z1, bevel=0.0, rot=0, skip=""):
    """An upright box; `skip` leaves out faces nobody sees (any of l r f b d u)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    dirs = {"l": (-1, 0, 0), "r": (1, 0, 0), "f": (0, -1, 0), "b": (0, 1, 0), "d": (0, 0, -1), "u": (0, 0, 1)}
    bm.normal_update()
    gone = [f for f in bm.faces if any((f.normal - Vector(dirs[k])).length < .1 for k in skip)]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.transform(Matrix.Translation(c) @ Matrix.Rotation(rot, 4, "Z") @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1)))
    return add(bm, m, bevel=bevel)


def quad(m, pts, cuts=0):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new(p) for p in pts])
    if cuts: bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    return add(bm, m)


def lathe(m, prof, x, y, z, n=20, axis="z"):
    bm = bmesh.new(); rings = []
    for r, h in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), h)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    M = Matrix.Translation((x, y, z))
    if axis == "x": M = M @ Matrix.Rotation(math.pi / 2, 4, "Y")
    if axis == "y": M = M @ Matrix.Rotation(-math.pi / 2, 4, "X")
    bm.transform(M); return add(bm, m, smooth=True)


def tube(m, pts, r, n=8):
    bm = bmesh.new(); rings = []; pts = [Vector(p) for p in pts]
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a = d.orthogonal().normalized(); b = d.cross(a)
        if i and rings: a = (rings[-1][0].co - pts[i - 1]).normalized(); a = (a - d * a.dot(d)).normalized(); b = d.cross(a)
        rings.append([bm.verts.new(p + r * (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n))) for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return add(bm, m, smooth=True)


V = A.variant
w2, l2 = W / 2, L / 2
DARKWOOD = mat("darkwood", "#4a2f1c", "#2a190e", 3, .7, (9, 9, .7), grime=.5)
OAK = mat("oak", "#7d5530", "#53351c", 3, .7, (8, 8, .8), grime=.5)
BRASS = mat("brass", "#a07c3a", "#6d5122", 9, .5, grime=.5)
IRON = mat("iron", "#3a3937", "#252423", 8, .5, grime=.4)
RAW = mat("raw", "#8d877c", "#6f6a61", 2.2, .8, grime=.7, spots=.5)
LATH = mat("lath", "#8a7452", "#66533a", 3, .7, (1, .8, 12), grime=.6)
CEIL = mat("ceil", "#c9c3b2", "#aca48f", 1.6, .8, grime=.6, spots=.9)
LEAF = mat("leaf", "#4c6b3a", "#2d4423", 6, .6, grime=.4)
CLAY = mat("clay", "#9a5a3a", "#74402a", 6, .5, grime=.4)
PAPER = mat("paper", "#d8cfb8", "#bdb294", 5, .5, grime=.4)
GOLD = mat("gold", "#9b7a3e", "#5f4820", 9, .6, grime=.6)
GLASSES = []  # where the word is painted: centre, half size, facing -x


def door(x, y, wide, high, m, glass, frame, bare=False):
    """A half-glazed door in the right wall, its face towards -x. The glass itself is drawn by the page."""
    t = .05
    box(frame, x - .05, y - wide / 2 - .11, 0, x + .03, y - wide / 2, high + .46, .008, skip="r")
    box(frame, x - .05, y + wide / 2, 0, x + .03, y + wide / 2 + .11, high + .46, .008, skip="r")
    box(frame, x - .055, y - wide / 2 - .14, high + .46, x + .03, y + wide / 2 + .14, high + .58, .01, skip="r")
    if bare:  # boarded, no glass, no name
        for i in range(5):
            z = .12 + i * .46
            box(LATH, x - .03, y - wide / 2, z, x, y + wide / 2, z + .40 - .05 * (i % 2), .006, skip="r")
        quad(mat("void", "#0c0b0a", grime=0), [(x + .02, y - wide / 2, 0), (x + .02, y + wide / 2, 0), (x + .02, y + wide / 2, high + .46), (x + .02, y - wide / 2, high + .46)][::-1])
        return
    box(frame, x - .05, y - wide / 2, high, x + .02, y + wide / 2, high + .07, .006, skip="r")
    gw, gh, gz = glass
    f = x - .02
    box(m, f, y - wide / 2, 0, x + .02, y + wide / 2, gz - gh, .004, skip="rd")
    box(m, f, y - wide / 2, gz + gh, x + .02, y + wide / 2, high, .004, skip="r")
    box(m, f, y - wide / 2, gz - gh, x + .02, y - gw, gz + gh, .004, skip="r")
    box(m, f, y + gw, gz - gh, x + .02, y + wide / 2, gz + gh, .004, skip="r")
    for z0, z1 in ((.16, .16 + (gz - gh - .30)),):  # one raised panel below the glass
        box(m, f - .012, y - wide / 2 + .13, z0, f, y + wide / 2 - .13, z1, .008, skip="r")
    lathe(BRASS, [(0, -.075), (.028, -.07), (.032, -.045), (.014, -.03), (.014, 0)], f, y - wide / 2 + .065, 1.02, 14, "x")
    box(BRASS, f - .006, y - wide / 2 + .03, .88, f, y - wide / 2 + .10, 1.12, .003, skip="r")
    GLASSES.append([x - .004, y, gz, gw, gh, 1])
    GLASSES.append([x - .004, y, (high + .07 + high + .46) / 2, wide / 2, .195, 0])  # the light over the door


def frame_pic(x, y, z, w, h, face, seed):
    s = 1 if face > 0 else -1
    a, b = sorted((x, x + s * .035))
    for (y0, z0, y1, z1) in ((y - w / 2, z - h / 2, y + w / 2, z - h / 2 + .045), (y - w / 2, z + h / 2 - .045, y + w / 2, z + h / 2),
                             (y - w / 2, z - h / 2 + .045, y - w / 2 + .045, z + h / 2 - .045), (y + w / 2 - .045, z - h / 2 + .045, y + w / 2, z + h / 2 - .045)):
        box(GOLD, a, y0, z0, b, y1, z1, .006)
    col = [("#1f2c33", "#5d6a62"), ("#232b1e", "#6d6a3e"), ("#33221a", "#7a5636"), ("#1c2536", "#56657c")][seed % 4]
    xx = x + s * .012
    p = [(xx, y - w / 2, z - h / 2), (xx, y + w / 2, z - h / 2), (xx, y + w / 2, z + h / 2), (xx, y - w / 2, z + h / 2)]
    quad(mat("pic%d" % seed, col[0], col[1], 1.7, .9, (1, 1.2, 4), grime=.3), p if s > 0 else p[::-1])


def chair(x, y, rot, m=None):
    m = m or DARKWOOD; n0 = len(PARTS)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(m, sx * .19 - .018, sy * .19 - .018, 0, sx * .19 + .018, sy * .19 + .018, .45 if sx > 0 else .95, .004)
    box(m, -.22, -.22, .43, .22, .22, .47, .01)
    for z in (.62, .74, .86): box(m, -.205, -.19, z, -.18, .19, z + .055, .004)
    for o in PARTS[n0:]: o.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rot, 4, "Z")


def plant(x, y, s=1.0):
    lathe(CLAY, [(0, 0), (.13 * s, 0), (.17 * s, .28 * s), (.19 * s, .28 * s), (.19 * s, .33 * s), (.155 * s, .33 * s), (.15 * s, .27 * s), (0, .27 * s)], x, y, 0, 18)
    for i in range(13):
        a = i * 2.4 + R.random(); r = (.18 + R.random() * .30) * s; h = (.55 + R.random() * .65) * s
        bm = bmesh.new(); n = 7; vs = []
        for k in range(n + 1):
            t = k / n; rr = r * t ** 1.5; zz = .27 * s + h * (t - .28 * t ** 3); ww = .045 * s * math.sin(math.pi * min(1, .12 + t * .9))
            c = Vector((x + rr * math.cos(a), y + rr * math.sin(a), zz)); d = Vector((-math.sin(a), math.cos(a), 0)) * ww
            vs.append((bm.verts.new(c - d), bm.verts.new(c + d)))
        for p, q in zip(vs, vs[1:]): bm.faces.new((p[0], p[1], q[1], q[0]))
        g = bm.faces[:]; bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])
        bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f not in g])
        add(bm, LEAF)


def radiator(x, y, n=9, h=.66):
    for i in range(n):
        yy = y + (i - (n - 1) / 2) * .072
        box(IRONP, x + .035, yy - .027, .12, x + .16, yy + .027, .12 + h, .022)
    tube(IRONP, [(x + .1, y - .072 * (n / 2 + .6), .2), (x + .1, y - .072 * n / 2, .2)], .02)
    tube(IRONP, [(x + .1, y - .072 * (n / 2 + .5), .2), (x + .1, y - .072 * (n / 2 + .5), 0)], .02)


def books(x, y, z, n, along="y", m=None):
    p = 0
    cols = ["#5b2a22", "#2e3f3a", "#6a5232", "#33384a", "#4a4136"]
    for i in range(n):
        t = .025 + R.random() * .03; h = .17 + R.random() * .07; c = cols[R.randrange(5)]; mm = mat("bk" + c, c, None, 9, .4, grime=.4)
        if along == "z": box(mm, x - .09, y - .13, z + p, x + .09, y + .13, z + p + t, .004, R.uniform(-.25, .25)); p += t
        else: box(mm, x - .08, y + p, z, x + .08, y + p + t, z + h, .004); p += t + .001


IRONP = mat("ironp", "#8d8a7b", "#6e6b5e", 7, .5, grime=.7)


def spines(N, K, pos, out, mix, M):
    """Books seen from the front: narrow strips of leather and cloth, each its own colour, with a gilt line or two."""
    sep = N.new("ShaderNodeSeparateXYZ"); K.new(pos, sep.inputs[0]); y, z = sep.outputs[1], sep.outputs[2]
    row = M("FLOOR", M("DIVIDE", z, .44), 0); u = M("DIVIDE", M("ADD", M("ADD", y, 40.0), M("MULTIPLY", row, .37)), .043)
    wob = M("MULTIPLY", M("SINE", M("MULTIPLY", u, 1.7), 0), .34); u = M("ADD", u, wob); iu = M("FLOOR", u, 0); fu = M("SUBTRACT", u, iu)
    w = N.new("ShaderNodeTexWhiteNoise"); w.noise_dimensions = "2D"; cb = N.new("ShaderNodeCombineXYZ"); K.new(iu, cb.inputs[0]); K.new(row, cb.inputs[1]); K.new(cb.outputs[0], w.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"; e = rp.color_ramp.elements
    cols = ["#5b2a22", "#2e3f3a", "#6a5232", "#33384a", "#7a5a34", "#45241c", "#59584a", "#26302f"]
    e[0].position = 0; e[0].color = (*hexc(cols[0]), 1); e[1].position = 1 / 8; e[1].color = (*hexc(cols[1]), 1)
    for i in range(2, 8): q = e.new(i / 8); q.color = (*hexc(cols[i]), 1)
    K.new(w.outputs["Value"], rp.inputs[0]); out = mix(out, rp.outputs[0], .86)
    fz = M("SUBTRACT", M("DIVIDE", z, .44), row)
    gilt = M("MULTIPLY", M("LESS_THAN", M("ABSOLUTE", M("SUBTRACT", M("ABSOLUTE", M("SUBTRACT", fz, .42), 0), .20), 0), .010), M("GREATER_THAN", M("FRACT", M("MULTIPLY", w.outputs["Value"], 7.0), 0), .45))
    out = mix(out, hexc("#a8843f"), M("MULTIPLY", gilt, .75))
    edge = M("LESS_THAN", M("MINIMUM", fu, M("SUBTRACT", 1.0, fu)), .07)
    return mix(out, hexc("#0c0907"), M("MULTIPLY", edge, .85))


def library():
    """The stacks: shelves to the ceiling on one side, the doors between card drawers on the other."""
    wall = RAW if V == 0 else mat("libwall", "#7d3a2c", "#5c281f", 1.6, .7, grime=.55, spots=.22 if V == 1 else 0, pattern=stripes("#8e4b38", .12, .5))
    low = RAW if V == 0 else mat("liblow", "#5a3a22", "#3a2414", 2.6, .7, (6, 6, .8), grime=.5, pattern=tiles(.55, 1.05, "#1a0f08", .014, "wall", shade=.18))
    fl = mat("board2", "#7e6a4e", "#5b4a34", 2.5, .8, (7, .7, 7), pattern=tiles(.2, 4.2, "#2a2118", .05, "xy", shade=.3), grime=.6) if V == 0 else mat("parquet", "#8a5d36", "#5f3d20", 2.6, .8, (5, 1.1, 5), pattern=tiles(.12, .70, "#1d1109", .05, "xy", offset=True, shade=.36), grime=.45)
    ceil = CEIL if V else RAW
    quad(fl, [(-w2, -l2, 0), (w2, -l2, 0), (w2, l2, 0), (-w2, l2, 0)]); quad(ceil, [(-w2, -l2, H), (-w2, l2, H), (w2, l2, H), (w2, -l2, H)])
    dw, dh = .95, 2.12
    for z0, z1, m in ((0, 1.05, low), (1.05, H, wall)):
        quad(m, [(-w2, -l2, z0), (-w2, l2, z0), (-w2, l2, z1), (-w2, -l2, z1)])
        quad(m, [(w2, -l2, z0), (w2, -l2, z1), (w2, -dw / 2 - .05, z1), (w2, -dw / 2 - .05, z0)]); quad(m, [(w2, dw / 2 + .05, z0), (w2, dw / 2 + .05, z1), (w2, l2, z1), (w2, l2, z0)])
    quad(wall, [(w2, -dw / 2 - .05, dh + .5), (w2, -dw / 2 - .05, H), (w2, dw / 2 + .05, H), (w2, dw / 2 + .05, dh + .5)])
    door(w2, 0, dw, dh, DARKWOOD if V else LATH, (.30, .44, 1.45), DARKWOOD if V else LATH, bare=V == 0)
    beam = DARKWOOD if V else LATH
    for y in (-l2, l2 - .13): box(beam, -w2, y, H - .24, w2, y + .13, H, 0, skip="ulr" + ("f" if y < 0 else "b"))
    for y in (-.75, .62): box(beam, -w2, y, H - .13, w2, y + .13, H, .006, skip="ulr")
    if V:
        for s in (-1, 1):
            for y in (-l2, l2 - .13):
                a, b = sorted((s * w2, s * (w2 - (.40 if s < 0 else .10)))); box(DARKWOOD, a, y, 0, b, y + .13, H - .24, 0, skip="ud" + ("r" if s > 0 else "l") + ("f" if y < 0 else "b"))
        box(DARKWOOD, w2 - .035, -l2 + .13, 1.03, w2, -dw / 2 - .12, 1.09, .008, skip="r"); box(DARKWOOD, w2 - .035, dw / 2 + .12, 1.03, w2, l2 - .13, 1.09, .008, skip="r")
    # the shelves
    wood = OAK if V else LATH; x0, x1, top, y0, y1 = -w2, -w2 + .36, 2.86, -l2 + .13, l2 - .13; n = 3; step = (y1 - y0) / n; book = mat("spines", "#5a4030", "#3a2820", 8, .5, grime=.35, pattern=spines) if V else None
    for i in range(1, n): box(wood, x0, y0 + i * step - .02, 0, x1, y0 + i * step + .02, top, .004, skip="ld")
    for k in range(7):
        z = .10 + k * .44
        box(wood, x0, y0, z - .03, x1 + (.02 if k == 0 else 0), y1, z, .004, skip="lfb")
        if k == 6 or not V: continue
        for i in range(n):
            y, end = y0 + i * step + .03, y0 + (i + 1) * step - .03; full = .98 if V == 2 else (.95 if R.random() < .62 else R.uniform(.25, .7))
            stop = y + (end - y) * full
            while y < stop - .05:
                w_ = min(R.uniform(.13, .42), stop - y); h = R.uniform(.27, .36); back = R.uniform(.02, .07)
                box(book, x0 + .06, y, z, x1 - back, y + w_, z + h, 0, skip="ld"); y += w_ + (0 if R.random() < .8 else R.uniform(.02, .10))
            if V == 1 and full < .8 and R.random() < .6: books(x0 + .2, end - .3, z, 3, "z")
    if V: box(DARKWOOD, x0, y0, top - .03, x1 + .05, y1, top + .10, .012, skip="lfb")
    if V:  # drawers of cards on either side of the door
        for ya, yb in ((-l2 + .13, -dw / 2 - .16), (dw / 2 + .16, l2 - .13)):
            box(OAK, w2 - .42, ya, .0, w2, yb, .96, .008, skip="rd"); m_ = max(2, round((yb - ya) / .27)); s_ = (yb - ya) / m_
            for c in range(m_):
                for q in range(4):
                    yy, zz = ya + c * s_, .10 + q * .21
                    box(OAK, w2 - .432, yy + .018, zz, w2 - .42, yy + s_ - .018, zz + .19, .005, skip="r"); box(BRASS, w2 - .45, yy + s_ / 2 - .03, zz + .06, w2 - .432, yy + s_ / 2 + .03, zz + .078, .003, skip="r"); box(PAPER, w2 - .436, yy + s_ / 2 - .035, zz + .10, w2 - .432, yy + s_ / 2 + .035, zz + .135, 0, skip="r")
    if V == 0:
        box(LATH, -w2 + .75, -1.3, 0, -w2 + 1.35, -.75, .42, .01, .25); box(LATH, -w2 + .8, .7, 0, -w2 + 1.5, 1.3, .55, .01, -.12); books(-w2 + 1.1, .95, .55, 4, "z")
        for i in range(4): box(LATH, w2 - .08 - i * .06, 1.05, 0, w2 - .04 - i * .06, 1.2, 2.5 - i * .12, .004)
    if V == 2:
        run = mat("runner4", "#2f3f57", "#202c40", 6, .6, grime=.2, pattern=weave("#a8854a", "#5a1f1a", .55)); box(run, -.55, -l2, 0, .55, l2, .014, 0, skip="dfb")
        for s in (0, .42):  # the ladder on its rail
            a = (-w2 + .95, -.62 + s, 0); b = (-w2 + .42, -.62 + s, 2.55); tube(OAK, [a, b], .022, 8)
        for i in range(8): t = (i + .7) / 8.6; tube(OAK, [(-w2 + .95 - .53 * t, -.62, 2.55 * t), (-w2 + .95 - .53 * t, -.20, 2.55 * t)], .014, 6)
        tube(BRASS, [(-w2 + .42, -l2, 2.60), (-w2 + .42, l2, 2.60)], .014, 8)
        # a globe on the drawers, a lamp, a chart on the wall
        gx, gy = w2 - .22, 1.30; lathe(mat("globe", "#7f8a72", "#a08a58", 3.2, .8, grime=.2), [(.001, -.15)] + [(.15 * math.cos(a), .15 * math.sin(a)) for a in [(-80 + 16 * i) * math.pi / 180 for i in range(11)]] + [(.001, .15)], gx, gy, 1.22, 22); lathe(BRASS, [(0, 0), (.09, 0), (.09, .015), (.016, .03), (.016, .10), (0, .10)], gx, gy, .96, 18)
        lathe(BRASS, [(0, 0), (.08, 0), (.08, .02), (.012, .035), (.012, .28), (0, .28)], w2 - .22, -1.35, .96, 18); lathe(mat("shade2", "#2f6a4c", "#1e4a34", 4, .4, grime=.2), [(.12, .26), (.125, .255), (.05, .37), (.012, .38)], w2 - .22, -1.35, .96, 20)
        frame_pic(w2 - .10 + .10, 1.30, 1.95, .60, .78, -1, 2); frame_pic(w2, -1.28, 1.98, .66, .5, -1, 0)
        plant(-w2 + .72, 1.62, 1.0)
        chair(-w2 + .85, .55, math.pi * .9)


def hall():
    green, cream = ("#3d5a50", "#2c453c"), ("#c8bd9c", "#aa9d7a")
    if V == 0:
        lower = upper = mat("plaster0", "#9b958a", "#7b766c", 1.7, .9, grime=.7, spots=.7); fl = mat("board0", "#7e6a4e", "#5b4a34", 2.5, .8, (7, .7, 7), pattern=tiles(.2, 3.6, "#2a2118", .05, "xy", shade=.3), grime=.6)
    else:
        lower = mat("gloss", *green, 1.6, .6, grime=.6); upper = mat("distemper", *cream, 1.3, .8, grime=.6, spots=.45 if V == 1 else .12, pattern=stripes("#a4a07e", .16, .5) if V == 2 else None)
        fl = mat("lino", "#b3a88c", "#968a6e", 5, .6, pattern=tiles(.4, .4, "#241f1a", .012, "xy", check="#40302a", shade=.22), grime=.5)
    quad(fl, [(-w2, -l2, 0), (w2, -l2, 0), (w2, l2, 0), (-w2, l2, 0)])
    quad(CEIL if V else RAW, [(-w2, -l2, H), (-w2, l2, H), (w2, l2, H), (w2, -l2, H)])
    dw, dh = .92, 2.08
    # walls: left whole, right around the doorway
    for z0, z1, m in ((0, 1.2, lower), (1.2, H, upper)):
        quad(m, [(-w2, -l2, z0), (-w2, l2, z0), (-w2, l2, z1), (-w2, -l2, z1)])
        quad(m, [(w2, -l2, z0), (w2, -l2, z1), (w2, -dw / 2 - .05, z1), (w2, -dw / 2 - .05, z0)])
        quad(m, [(w2, dw / 2 + .05, z0), (w2, dw / 2 + .05, z1), (w2, l2, z1), (w2, l2, z0)])
    quad(upper, [(w2, -dw / 2 - .05, dh + .5), (w2, -dw / 2 - .05, H), (w2, dw / 2 + .05, H), (w2, dw / 2 + .05, dh + .5)])
    door(w2, 0, dw, dh, DARKWOOD, (.27, .42, 1.42), DARKWOOD if V else LATH, bare=V == 0)
    rib = upper if V else RAW
    for s in (-1, 1):
        for y in (-l2, l2 - .16):  # half a pilaster at each end; the next bay brings the other half
            a, b = sorted((s * w2, s * (w2 - .09)))
            box(lower if V else RAW, a, y, 0, b, y + .16, 1.2, 0, skip="ud" + ("r" if s > 0 else "l") + ("f" if y < 0 else "b"))
            box(rib, a, y, 1.2, b, y + .16, H - .2, 0, skip="ud" + ("r" if s > 0 else "l") + ("f" if y < 0 else "b"))
        if V:
            y0s = ((-l2 + .16, l2 - .16),) if s < 0 else ((-l2 + .16, -dw / 2 - .11), (dw / 2 + .11, l2 - .16))
            for y0, y1 in y0s:
                a, b = sorted((s * w2, s * (w2 - .03)))
                box(DARKWOOD, a, y0, 0, b, y1, .17, .006, skip="d" + ("r" if s > 0 else "l")); box(DARKWOOD, a, y0, 1.18, b, y1, 1.245, .008, skip="r" if s > 0 else "l")
                box(DARKWOOD, a, y0, 2.62, b, y1, 2.66, .006, skip="r" if s > 0 else "l")
    for y in (-l2, l2 - .16):
        box(rib, -w2, y, H - .2, w2, y + .16, H, 0, skip="ulr" + ("f" if y < 0 else "b"))
    pm = IRONP if V else IRON
    for s in (-1, 1): tube(pm, [(s * (w2 - .16), -l2, H - .30), (s * (w2 - .16), l2, H - .30)], .042, 10); tube(pm, [(s * (w2 - .28), -l2, H - .26), (s * (w2 - .28), l2, H - .26)], .022, 8)
    if V == 1:
        radiator(-w2, .0)
    if V == 0:
        box(LATH, -w2 + .05, -.9, 0, -w2 + .45, -.5, .32, .01, .3); box(RAW, -w2 + .1, .3, 0, -w2 + .5, 1.0, .11, .01, -.15)
        for i in range(4): box(LATH, -w2 + .02 + i * .05, .9, 0, -w2 + .05 + i * .05, 1.02, 2.3 - i * .13, .004)
    if V == 2:
        run = mat("runner", "#7a2f27", "#5a1f1a", 6, .6, grime=.25, pattern=weave("#a8854a", "#2a2430", .52)); edge = mat("runedge", "#2e2a33", "#201d24", 9, .4, grime=.2)
        box(run, -.52, -l2, 0, .52, l2, .014, 0, skip="dfb")
        for s in (-1, 1): box(edge, s * .56 - .05, -l2, 0, s * .56 + .05, l2, .016, 0, skip="dfb")
        frame_pic(-w2, -.95, 1.85, .62, .5, 1, 0); frame_pic(-w2, .95, 1.9, .42, .56, 1, 1)
        # a narrow table with a few of his things, a chair, a plant
        box(DARKWOOD, -w2 + .02, -.42, .74, -w2 + .34, .42, .78, .008)
        for y in (-.37, .33): box(DARKWOOD, -w2 + .27, y, 0, -w2 + .31, y + .04, .74, .004); box(DARKWOOD, -w2 + .04, y, 0, -w2 + .08, y + .04, .74, .004)
        books(-w2 + .17, -.33, .78, 5); books(-w2 + .19, .18, .78, 3, "z")
        lathe(PAPER, [(0, 0), (.03, 0), (.042, .075), (.036, .075), (.026, .01), (0, .01)], -w2 + .23, .0, .78, 16)
        plant(-w2 + .28, 1.30, .85); chair(w2 - .30, -1.15, math.pi)


def station():
    n = 12; spring = 2.7; rise = H - spring
    white = mat("glazed0" if V == 0 else "glazed", "#8d887d" if V == 0 else "#d5d3c4", "#746f66" if V == 0 else "#b9b6a4", 1.8, .8, grime=.6, spots=.25 if V != 2 else 0,
                pattern=None if V == 0 else tiles(.2, .1, "#6f6a5c", .07, "wall", offset=True, shade=.12))
    band = RAW if V == 0 else mat("band", "#2f4f52", "#22393c", 3, .5, grime=.5, pattern=tiles(.2, .1, "#15201f", .07, "wall", offset=True, shade=.25))
    fl = mat("terr0", "#6d675c", "#55504a", 1.6, .9, grime=.6) if V == 0 else mat("terrazzo", "#a59f8f", "#7d786b", 34, .9, grime=.4, pattern=tiles(.9, .96, "#3b362e", .010, "xy", shade=.16))
    vault = mat("vault", "#c4beab", "#a39c87", 1.1, .8, grime=.55, spots=.8) if V else RAW
    quad(fl, [(-w2, -l2, 0), (w2, -l2, 0), (w2, l2, 0), (-w2, l2, 0)])
    dw, dh = 1.15, 2.2
    for z0, z1, m in ((0, 1.1, band), (1.1, spring, white)):
        quad(m, [(-w2, -l2, z0), (-w2, l2, z0), (-w2, l2, z1), (-w2, -l2, z1)])
        quad(m, [(w2, -l2, z0), (w2, -l2, z1), (w2, -dw / 2 - .05, z1), (w2, -dw / 2 - .05, z0)])
        quad(m, [(w2, dw / 2 + .05, z0), (w2, dw / 2 + .05, z1), (w2, l2, z1), (w2, l2, z0)])
    quad(white, [(w2, -dw / 2 - .05, dh + .46), (w2, -dw / 2 - .05, spring), (w2, dw / 2 + .05, spring), (w2, dw / 2 + .05, dh + .46)])
    arc = [(-w2 * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    bm = bmesh.new(); a = [bm.verts.new((x, -l2, z)) for x, z in arc]; b = [bm.verts.new((x, l2, z)) for x, z in arc]
    for i in range(n): bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    add(bm, vault, smooth=True)
    # ribs: half at each end
    k = (w2 - .16) / w2
    for y0, y1, back in ((-l2, -l2 + .24, False), (l2 - .24, l2, True)):
        full = [(-w2, 0), (-w2, 1.1)] + arc + [(w2, 1.1), (w2, 0)]
        inner = [(-w2 + .16, 0), (-w2 + .16, 1.1)] + [(x * k, spring + (z - spring) * .93) for x, z in arc] + [(w2 - .16, 1.1), (w2 - .16, 0)]
        yi = y0 if back else y1
        for mm, rng in ((band, (0, len(full) - 2)), (white if V else RAW, range(1, len(full) - 2))):
            bm = bmesh.new()
            for i in rng:
                p, q = inner[i], inner[i + 1]; P, Q = full[i], full[i + 1]
                v = [bm.verts.new((p[0], y0, p[1])), bm.verts.new((p[0], y1, p[1])), bm.verts.new((q[0], y1, q[1])), bm.verts.new((q[0], y0, q[1]))]; bm.faces.new(v)
                u = [bm.verts.new((p[0], yi, p[1])), bm.verts.new((P[0], yi, P[1])), bm.verts.new((Q[0], yi, Q[1])), bm.verts.new((q[0], yi, q[1]))]
                bm.faces.new(u if not back else u[::-1])
            add(bm, mm)
    door(w2, 0, dw, dh, OAK if V else LATH, (.36, .46, 1.46), OAK if V else LATH, bare=V == 0)
    if V:
        for s in (-1,): box(OAK, -w2, -l2 + .24, 1.08, -w2 + .04, l2 - .24, 1.14, .01, skip="l")
        # the long bench
        bx = -w2 + .06
        for y in (-1.5, -.02, 1.46): box(OAK, bx, y, 0, bx + .5, y + .05, .44, .006); box(OAK, bx, y, .44, bx + .06, y + .05, .95, .006)
        for i in range(4): box(OAK, bx + .07 + i * .11, -1.62, .44, bx + .165 + i * .11, 1.62, .475, .006)
        for i in range(3): box(OAK, bx + .06, -1.62, .56 + i * .13, bx + .085, 1.62, .66 + i * .13, .006)
        # a clock with no hands
        lathe(IRON, [(0, .0), (.29, .0), (.29, .07), (.25, .085), (.25, .05), (0, .05)], -w2, 0, 2.15, 36, "x")
        lathe(PAPER, [(.25, .056), (0, .056)], -w2, 0, 2.15, 36, "x")
        for i in range(12):
            a_ = i * math.pi / 6; yy, zz = .205 * math.sin(a_), 2.15 + .205 * math.cos(a_); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
            bm.transform(Matrix.Translation((-w2 + .06, yy, zz)) @ Matrix.Rotation(-a_, 4, "X") @ Matrix.Diagonal((.006, .012, .05 if i % 3 else .075, 1))); add(bm, IRON)
    if V == 0:
        box(LATH, -w2 + .3, -1.4, 0, -w2 + 1.2, -.9, .5, .01, .2); box(LATH, -w2 + .5, -1.3, .5, -w2 + 1.1, -1.0, .8, .01, -.1)
        for i in range(5): box(LATH, -w2 + .05 + i * .07, .8, 0, -w2 + .09 + i * .07, .95, 2.5 - i * .1, .004)
    if V == 2:
        frame_pic(-w2, -1.35, 1.85, .7, .9, 1, 2); frame_pic(-w2, 1.35, 1.85, .7, .9, 1, 3)
        plant(w2 - .42, -1.62, 1.25); plant(w2 - .42, 1.62, 1.1)
        case = mat("case", "#6b4527", "#4a2e19", 6, .5, grime=.4)
        box(case, -w2 + .75, .55, 0, -w2 + 1.0, 1.15, .42, .02); box(case, -w2 + .78, -.4, .475, -w2 + .5, -.05, .60, .02, .2)
        for y in (.68, .98): box(DARKWOOD, -w2 + .742, y, 0, -w2 + 1.008, y + .035, .425, .003)
        books(-w2 + .3, .62, .475, 4, "z")
        run = mat("runner2", "#38545a", "#28404a", 6, .6, grime=.2, pattern=weave("#a58d58", "#1d2c33", .6))
        box(run, -.6, -l2, 0, .6, l2, .014, 0, skip="dfb")


def office():
    wall = RAW if V == 0 else mat("offwall", "#b7b095", "#98907a", 1.3, .8, grime=.6, spots=.4 if V == 1 else .1)
    low = RAW if V == 0 else mat("offlow", "#5a4a35", "#41331f", 2.4, .7, (6, 6, .8), grime=.5, pattern=tiles(.42, 1.0, "#1d150d", .015, "wall", shade=.2))
    fl = mat("board1", "#7a5a3a", "#543a22", 2.6, .8, (7, .6, 7), pattern=tiles(.14, 4.2, "#1c130b", .05, "xy", shade=.32), grime=.45)
    grid = mat("tin", "#bdb7a4", "#9d9681", 2, .6, grime=.6, spots=.5, pattern=tiles(.6 if False else .7, .7, "#5b5546", .025, "xy", shade=.1)) if V else RAW
    quad(fl, [(-w2, -l2, 0), (w2, -l2, 0), (w2, l2, 0), (-w2, l2, 0)])
    quad(grid, [(-w2, -l2, H), (-w2, l2, H), (w2, l2, H), (w2, -l2, H)])
    dw, dh = .95, 2.08
    for z0, z1, m in ((0, 1.0, low), (1.0, H, wall)):
        quad(m, [(-w2, -l2, z0), (-w2, l2, z0), (-w2, l2, z1), (-w2, -l2, z1)])
        quad(m, [(w2, -l2, z0), (w2, -l2, z1), (w2, -dw / 2 - .05, z1), (w2, -dw / 2 - .05, z0)])
        quad(m, [(w2, dw / 2 + .05, z0), (w2, dw / 2 + .05, z1), (w2, l2, z1), (w2, l2, z0)])
    quad(wall, [(w2, -dw / 2 - .05, dh + .5), (w2, -dw / 2 - .05, H), (w2, dw / 2 + .05, H), (w2, dw / 2 + .05, dh + .5)])
    door(w2, 0, dw, dh, DARKWOOD if V else LATH, (.29, .43, 1.42), DARKWOOD if V else LATH, bare=V == 0)
    for s in (-1, 1):
        for y in (-l2, l2 - .15):
            a, b = sorted((s * w2, s * (w2 - .14)))
            box(wall, a, y, 0, b, y + .15, H - .26, 0, skip="ud" + ("r" if s > 0 else "l") + ("f" if y < 0 else "b"))
    for y in (-l2, l2 - .15): box(wall, -w2, y, H - .26, w2, y + .15, H, 0, skip="ulr" + ("f" if y < 0 else "b"))
    if V:
        cab = mat("cabinet", "#4d5a4c", "#384338", 3, .5, grime=.6)
        for i in range(5):
            y = -1.62 + i * .5
            box(cab, -w2, y, 0, -w2 + .55, y + .48, 1.36, .01, skip="ld")
            for k in range(4):
                box(cab, -w2 + .55, y + .03, .06 + k * .325, -w2 + .565, y + .45, .36 + k * .325, .006, skip="l")
                box(BRASS, -w2 + .565, y + .17, .20 + k * .325, -w2 + .585, y + .31, .225 + k * .325, .004); box(PAPER, -w2 + .565, y + .19, .27 + k * .325, -w2 + .57, y + .29, .31 + k * .325, 0)
    if V:  # a desk on each side of the way
        for sx, y in ((-1, .3),) + (((1, -1.25),) if V == 2 else ()):
            cx = sx * 1.35 if sx < 0 else 1.75
            box(OAK, cx - .42, y - .72, .72, cx + .42, y + .72, .765, .01)
            for yy in (y - .68, y + .28): box(OAK, cx - .36, yy, 0, cx + .36, yy + .40, .72, .008)
            box(PAPER, cx - .1, y - .3, .765, cx + .14, y + .02, .772, 0, .12); box(PAPER, cx - .28, y - .5, .765, cx - .06, y - .22, .785, 0, -.08)
            chair(cx + (.72 if sx < 0 else -.72), y, math.pi if sx < 0 else 0)
            if V == 2:
                books(cx + .2, y + .3, .765, 6); lathe(BRASS, [(0, 0), (.09, 0), (.09, .02), (.014, .035), (.014, .30), (0, .30)], cx - .25, y + .42, .765, 18)
                lathe(mat("shade", "#2f6a4c", "#1e4a34", 4, .4, grime=.2), [(.125, .283), (.13, .28), (.05, .40), (.014, .41)], cx - .25, y + .42, .765, 20)
    if V == 2:
        plant(w2 - .42, 1.45, 1.1); frame_pic(-w2, 1.35, 1.95, .8, .55, 1, 0); frame_pic(-w2, -1.0, 2.0, .5, .62, 1, 3)
        run = mat("runner3", "#5d4a2c", "#43341d", 6, .6, grime=.2, pattern=weave("#8f3b2c", "#241b10", .55)); box(run, -.55, -l2, 0, .55, l2, .014, 0, skip="dfb")
    if V == 0:
        box(LATH, -w2 + .3, -1.2, 0, -w2 + 1.4, -.5, .7, .01, .1)
        for i in range(5): box(LATH, -w2 + .05 + i * .07, .8, 0, -w2 + .09 + i * .07, .95, 2.4 - i * .1, .004)


{"hall": hall, "station": station, "office": office, "library": library}[A.kind]()

# one mesh, one unwrap
dg = bpy.context.evaluated_depsgraph_get()
bm = bmesh.new(); mats = []
for o in PARTS:
    ev = o.evaluated_get(dg); me = ev.to_mesh(); me.transform(o.matrix_world); m = o.data.materials[0]
    if m not in mats: mats.append(m)
    n0 = len(bm.faces); sm = [p.use_smooth for p in me.polygons]; bm.from_mesh(me); bm.faces.ensure_lookup_table()
    for f in bm.faces[n0:]: f.material_index = mats.index(m)
    ev.to_mesh_clear()
for o in PARTS: bpy.data.objects.remove(o)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
me = bpy.data.meshes.new("bay"); bm.to_mesh(me); bm.free()
for m in mats: me.materials.append(m)
bay = bpy.data.objects.new("bay", me); S.collection.objects.link(bay)
bpy.context.view_layer.objects.active = bay; bay.select_set(True)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.005, area_weight=0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode="OBJECT")
print("tris", len(me.polygons), "materials", len(mats))

# the same bay again on either side, every second one mirrored, as on the page
for k in range(-4, 5):
    if k:
        c = bpy.data.objects.new("n%d" % k, me); S.collection.objects.link(c); c.matrix_world = Matrix.Translation((0, k * L, 0)) @ Matrix.Diagonal((-1 if k % 2 else 1, 1, 1, 1))
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[1].default_value = 0
ld = bpy.data.lights.new("lamp", "POINT"); ld.shadow_soft_size = .13 if A.kind != "station" else .2; lamp = bpy.data.objects.new("lamp", ld); S.collection.objects.link(lamp)
ld.energy = {"hall": 60, "station": 150, "office": 95, "library": 90}[A.kind]

if A.look:  # a quick picture instead of a bake
    lamps = [lamp]
    for k in (-2, -1, 1, 2, 3, 4):
        o = bpy.data.objects.new("l", ld); S.collection.objects.link(o); o.location = (LAMP[0], k * L, LAMP[2]); lamps.append(o)
    lamp.location = LAMP
    cd = bpy.data.cameras.new("c"); cd.angle = math.radians(72); cam = bpy.data.objects.new("c", cd); S.collection.objects.link(cam); S.camera = cam
    cam.location = (-.15 if A.kind == "hall" else -.4, -L * 1.25, 1.58); cam.rotation_euler = (math.radians(89), 0, math.radians(-6))
    S.render.resolution_x, S.render.resolution_y = 800, 450; S.view_settings.view_transform = "AgX"; S.render.filepath = f"{A.out}/look_{A.kind}{V}.png"
    t = time.time(); bpy.ops.render.render(write_still=True); print("look", round(time.time() - t, 1)); sys.exit()


def bake(size, samples, kind, **kw):
    img = bpy.data.images.new("b", size, size, float_buffer=kind != "color", alpha=True)
    for m in mats:
        nt = m.node_tree; n = nt.nodes.get("BAKE") or nt.nodes.new("ShaderNodeTexImage"); n.name = "BAKE"; n.image = img; nt.nodes.active = n
    S.cycles.samples = samples
    if kind == "ao": bpy.ops.object.bake(type="AO", margin=6, use_clear=True)
    else: bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"} if kind == "color" else {"DIRECT", "INDIRECT"}, margin=6 if kind == "color" else 3, use_clear=True)
    px = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(px); bpy.data.images.remove(img)
    return px.reshape(size, size, 4)[..., :3]


t0 = time.time()
if A.recolour:  # only the colours again; the light stays
    old = dict(np.load(f"{A.out}/{A.kind}{V}.npz")); old["col"] = bake(A.size, 4, "color").astype(np.float16); np.savez_compressed(f"{A.out}/{A.kind}{V}.npz", **old); sys.exit()
col = bake(A.size, 4, "color"); print("colour", round(time.time() - t0, 1), flush=True)
w.light_settings.distance = .30; ao = bake(1024, 24, "ao"); print("corners", round(time.time() - t0, 1), flush=True)
LM = {}
for k in (0, 1, -1, 2, -2):
    t = time.time(); lamp.location = (LAMP[0] * (-1 if k % 2 else 1), k * L, LAMP[2]); LM[k] = bake(A.light * (2 if k == 0 and V else 1), (28 if V else A.samples) if k == 0 else A.samples if abs(k) == 1 else A.samples // 2, "light"); print("lamp", k, round(time.time() - t, 1), flush=True)
ld.energy = 0; bg.inputs[1].default_value = 0
# a soft light from the way itself, for shape in the dark: one long dim lamp along the middle of the ceiling
al = bpy.data.lights.new("amb", "AREA"); al.shape = "RECTANGLE"; al.size = W * .8; al.size_y = L * 9; al.energy = 200; ab = bpy.data.objects.new("amb", al); S.collection.objects.link(ab); ab.location = (0, 0, H - .32)
LM["amb"] = bake(A.light, A.samples, "light")
np.savez_compressed(f"{A.out}/{A.kind}{V}.npz", col=col.astype(np.float16), ao=ao[..., 0].astype(np.float16), **{("l%d" % k if k != "amb" else "amb"): v.astype(np.float16) for k, v in LM.items()})
# geometry: position, normal, uv
me.calc_loop_triangles(); uv = me.uv_layers.active.data; buf = []; idx = []; seen = {}
for t in me.loop_triangles:
    n = t.normal
    for li in t.loops:
        v = me.vertices[me.loops[li].vertex_index].co; u = uv[li].uv; cn = me.loops[li].normal
        key = (round(v.x, 4), round(v.y, 4), round(v.z, 4), round(cn.x, 2), round(cn.y, 2), round(cn.z, 2), round(u.x, 5), round(u.y, 5))
        if key not in seen: seen[key] = len(seen); buf.append((v.x, v.y, v.z, cn.x, cn.y, cn.z, u.x, u.y))
        idx.append(seen[key])
json.dump({"kind": A.kind, "variant": V, "dim": DIM, "lamp": LAMP, "glass": GLASSES, "verts": len(buf), "idx": len(idx)}, open(f"{A.out}/{A.kind}{V}.json", "w"))
np.array(buf, np.float32).tofile(f"{A.out}/{A.kind}{V}.vtx"); np.array(idx, np.uint32).tofile(f"{A.out}/{A.kind}{V}.idx")
print("all", round(time.time() - t0, 1), "verts", len(buf))
